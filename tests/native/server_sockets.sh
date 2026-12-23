#!/bin/bash
# Where the server listens, whom it lets in and how many: the log, the lock files and what clients see, for upstream's
# server and ours. It cannot run as root.
# Usage: tests/native/server_sockets.sh REFERENCE_BINDIR DIR_WITH_postgres_AND_initdb [PORT]
ref=$(cd "$1" && pwd); ours=$(cd "$2" && pwd); port=${3:-55097}
work=$(mktemp -d); pid=
trap '[ -n "$pid" ] && kill -QUIT $pid 2>/dev/null; [ -n "$KEEP" ] && echo "kept: $work" || rm -rf "$work"' EXIT
me=$(id -un)
unset PGHOST PGPORT PGDATABASE; export PGUSER=postgres
Q() { "$ref/psql" -X -At -w -p "$port" -d postgres "$@" 2>&1; }
REPL() { "$ref/psql" -X -At -w -d "host=$1 port=$port dbname=postgres replication=1" -c "IDENTIFY_SYSTEM" 2>&1 | sed 's/|.*/|.../; s/^[0-9]*|/N|/'; }
clean() { # what differs between two runs
    sed -E -e "s#$work/$side#WORK#g" -e "s#postgres \(PostgreSQL\) 19.*##" -e 's/PID [0-9]+/PID N/g' \
        -e 's/^[0-9-]+ [0-9:.]+ [A-Z]+ \[[0-9]+\] //' -e 's/at [0-9-]+ [0-9:]+ [A-Z]+/at TIME/' \
        -e 's/starting PostgreSQL.*/starting PostgreSQL/' -e 's/port [0-9]{5}/port P/g' -e 's/:[0-9]{5}\b/:P/g' -e 's/port=[0-9]+/port=P/g' -e 's/[0-9.]+ ms/N ms/g' \
        | grep -vE 'checkpoint (starting|complete)|not properly shut down|redo (starts|done|is not)|invalid (record|resource|magic)|recovery in progress'
}
up() { # OPTIONS: starts the server; waits until it accepts or ends
    "$bin/postgres" -D "$data" -p "$port" "$@" > "$work/$side/log" 2>&1 & pid=$!
    for _ in $(seq 150); do
        grep -q "ready to accept" "$work/$side/log" && return
        kill -0 $pid 2>/dev/null || { wait $pid; echo "exit code $?"; pid=; return; }
        sleep 0.1
    done
    echo "still not ready"
}
down() { # SIGNAL
    [ -n "$pid" ] || return
    kill -"${1:-INT}" $pid; wait $pid; echo "exit code $?"; pid=
}
report() { echo "--- log"; clean < "$work/$side/log"; echo "--- files"; (cd "$sock" && ls -A) | sed "s/$port/P/"; [ -e "$data/postmaster.pid" ] && echo "pid file is left"; }
hba() { printf '%s\n' "$@" > "$data/pg_hba.conf"; }

run() {
    echo "== defaults"
    up -k "$sock"
    (cd "$sock" && stat -c '%n %a %F' .s.* | sed "s/$port/P/")
    sed -e "1s/.*/PID/" -e "3s/.*/TIME/" -e "s/^$port\$/P/" "$sock/.s.PGSQL.$port.lock" | clean
    sed -e "1s/.*/PID/" -e "3s/.*/TIME/" -e "s/^$port\$/P/" -e '7s/.*/SHMEM/' "$data/postmaster.pid" | clean | sed 's/ *$//'
    for h in "$sock" 127.0.0.1; do
        Q -h "$h" -c "select inet_client_addr(), inet_client_port() is null, inet_server_addr(), inet_server_port()" | sed "s/$port/P/"
        Q -h "$h" -c "select client_addr, client_port = -1, client_hostname from pg_stat_activity where pid = pg_backend_pid()"
    done
    down INT; report
    echo "== two directories, one of them missing; mode"
    up -c listen_addresses= -c "unix_socket_directories=$sock,/nosuch/dir" -c unix_socket_permissions=0700; report; down
    echo "== a directory relative to the data directory"
    mkdir -p "$data/rel"
    up -c listen_addresses= -k rel; Q -h "$data/rel" -c "select 1"; down QUIT; report
    echo "== directories with blanks and quotes"
    mkdir -p "$sock/a b"
    up -c listen_addresses= -c "unix_socket_directories= $sock , \"$sock/a b/\""; Q -h "$sock/a b" -c "select 2"; down TERM; report
    rmdir "$sock/a b"
    echo "== an abstract socket"
    up -c listen_addresses= -k "@loup-$port"; Q -h "@loup-$port" -c "select 3"; down; report
    echo "== a path that is too long"
    up -c listen_addresses= -k "/tmp/$(printf 'x%.0s' $(seq 100))"; report; down
    echo "== bad lists"
    up -c listen_addresses=a,, -k "$sock"; report; down
    up -c listen_addresses= -k '"x'; report; down
    echo "== no sockets at all"
    up -c listen_addresses= -k ''; report; down
    echo "== several addresses, one of no interface, a name"
    up -c listen_addresses=127.0.0.1,127.0.0.2,192.0.2.77 -k ''; sed -n 6p "$data/postmaster.pid"; Q -h 127.0.0.2 -c "select inet_server_addr()"; report; down
    up -c listen_addresses=192.0.2.77 -k "$sock"; report; down
    up -c listen_addresses=localhost -k ''; sed -n 6p "$data/postmaster.pid"; report; down
    echo "== the port is taken"
    up -k "$sock"; first=$pid
    mv "$work/$side/log" "$work/$side/log1"
    keep=$data; data=$data2
    up -k "$sock"; report
    up -c listen_addresses= -k "$sock"; report
    data=$keep; pid=$first; mv "$work/$side/log1" "$work/$side/log"
    "$bin/postgres" -D "$data" -p "$port" -k "$sock" 2>&1 | clean
    down; report
    echo "== lock files that are left"
    echo garbage > "$sock/.s.PGSQL.$port.lock"; up -k "$sock"; report; down; rm -f "$sock"/.s.*
    : > "$sock/.s.PGSQL.$port.lock"; up -k "$sock"; report; down; rm -f "$sock"/.s.*
    echo 999999999 > "$sock/.s.PGSQL.$port.lock"; up -k "$sock"; report; down
    echo garbage > "$data/postmaster.pid"; up -k "$sock"; report; down; rm -f "$data/postmaster.pid"
    : > "$data/postmaster.pid"; up -k "$sock"; report; down; rm -f "$data/postmaster.pid"
    echo "== socket groups"
    up -c listen_addresses= -k "$sock" -c unix_socket_group=nosuchgroup; report; down
    up -c listen_addresses= -k "$sock" -c "unix_socket_group=$(id -g)"; report; down
    echo "== peer authentication"
    hba "local all all peer" "host all all all trust"
    up -k "$sock" -c log_connections=all
    Q -h 127.0.0.1 -c "create role \"$me\" login" -c "create role other login"
    Q -h "$sock" -U "$me" -c "select current_user = '$me', system_user = 'peer:$me'"
    Q -h "$sock" -U other -c "select 1"
    down; report | sed "s/$me/ME/g"
    hba "local all all peer map=m" "host all all samehost trust"
    printf 'm %s other\n' "$me" > "$data/pg_ident.conf"
    up -k "$sock"
    Q -h "$sock" -U other -c "select current_user"
    Q -h "$sock" -U postgres -c "select 1"
    Q -h 127.0.0.1 -U postgres -c "select 1"
    down; report | sed "s/$me/ME/g"
    hba "host all all samenet trust"
    up -k "$sock"
    Q -h "$sock" -U postgres -c "select 1"
    Q -h 127.0.0.1 -U postgres -c "select 1"
    REPL "$sock"; REPL 127.0.0.1
    down; report
    echo "== limits"
    hba "local all all trust" "host all all all trust"
    up -k "$sock" -c max_connections=6 -c superuser_reserved_connections=2 -c reserved_connections=1
    U="-h $sock -U postgres"
    Q $U -c "create role plain login" -c "create role one login connection limit 1" -c "create role res login in role pg_use_reserved_connections" \
        -c "create database lim connection limit 1"
    hold() { "$ref/psql" -X -At -h "$sock" -p "$port" -U "$1" -d "${2:-postgres}" -c "select pg_sleep(60)" > /dev/null 2>&1 & held="$held $!"; sleep 0.4; }
    let_go() { [ -n "$held" ] && kill $held 2>/dev/null; wait $held 2>/dev/null; held=; sleep 0.5; }
    held=
    hold one; Q -h "$sock" -U one -c "select 'one'"
    let_go
    hold plain lim; Q -h "$sock" -U plain -d lim -c "select 'lim'"; Q $U -d lim -c "select 'super in lim'"
    let_go
    hold plain; hold plain; hold plain; Q -h "$sock" -U plain -c "select 'plain'"; Q -h "$sock" -U res -c "select 'res'"
    hold res; Q -h "$sock" -U res -c "select 'res'"; Q $U -c "select 'super'"
    hold postgres; Q $U -c "select 'super'"
    hold postgres; Q $U -c "select 'super'"
    REPL "$sock"
    let_go
    Q -h "$sock" -U plain -c "select 'free again'"
    # the backends that hold the slots end in any order, some while they write
    down; report | grep -vE 'could not send data|connection to client lost' | sort
}

for side in ref ours; do
    bin=${!side}; mkdir -p "$work/$side/s"; sock=$work/$side/s; data=$work/$side/d; data2=$work/$side/d2
    for d in "$data" "$data2"; do
        "$bin/initdb" -A trust -U postgres -N -D "$d" > "$work/$side/initdb.log" 2>&1 || { cat "$work/$side/initdb.log"; exit 1; }
    done
    run > "$work/$side.raw" 2>&1; clean < "$work/$side.raw" > "$work/$side.out"
done
if diff "$work/ref.out" "$work/ours.out"; then echo "no difference"; else exit 1; fi
