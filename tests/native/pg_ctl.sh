#!/bin/bash
# pg_ctl.sh REFERENCE_BINDIR LOUP_BINDIR : compares messages and exit codes of the two pg_ctl. Not as root; both
# directories need the same postgres and initdb beside pg_ctl.
ref=$1; mine=$2; w=$(mktemp -d); n=0; bad=0
trap 'rm -rf "$w"' EXIT
unset PGDATA; export LC_ALL=C PG_TEST_PORT=${PG_TEST_PORT:-55199}
one() {
    n=$((n + 1))
    for k in r m; do
        d=$ref; [ $k = m ] && d=$mine
        (cd "$w/$k" && eval "\"$d/pg_ctl\" $1" > ../$k.out 2>&1 < /dev/null; echo "rc $?" >> ../$k.out)
        sed -i "s#$d/##g;s#PID: [0-9]*#PID: N#;s#^20[0-9-]* .*LOG: #LOG: #;s/^waiting\(.*\)\.\.\.\.*/waiting\1.../" "$w/$k.out"
    done
    if ! cmp -s "$w/r.out" "$w/m.out"; then bad=$((bad + 1)); echo "== pg_ctl $1"; diff "$w/r.out" "$w/m.out"; fi
}
mkdir "$w/r" "$w/m"
for c in '' foo 'start stop' kill 'kill INT' 'kill FOO 1' 'kill HUP 999999' 'kill INT 1' start '-m x stop' '-S a start' \
    '--foo' '-D' '-D none start' '-D none status' '-D none stop' '--log' '-Z' 'status -D .' '-e a -N b -U c -P d'; do
    one "$c"
done
for c in 'init -s -D d -o "-A trust"' 'initdb -D d' 'stop -D d' 'restart -D d' 'reload -D d' 'promote -D d' 'logrotate -D d' 'status -D d' \
    'start -D d -l log -o "-p $PG_TEST_PORT -k ." -o "-c listen_addresses="' 'status -D d' 'status -D ./d//' 'promote -D d' \
    'reload -D d' 'logrotate -D d' 'reload -s -D d' 'restart -D d -l log' 'status -D d' 'stop -m smart -D d' 'status -D d' \
    'start -D d -s -l log -o "-p $PG_TEST_PORT -k . --nonsense=1"' 'start -D d -l log -c -W -o "-p $PG_TEST_PORT -k . -c listen_addresses="' 'stop -W -m i -D d'; do
    one "$c"; sleep 0.3
done
for k in r m; do : > "$w/$k/d/postmaster.pid"; done; one 'stop -D d'
for k in r m; do echo abc > "$w/$k/d/postmaster.pid"; done; one 'stop -D d'
for k in r m; do echo -999999 > "$w/$k/d/postmaster.pid"; done; one 'stop -D d'; one 'reload -D d'; one 'status -D d'; one 'promote -D d'
for k in r m; do rm "$w/$k/d/postmaster.pid"; mkdir "$w/$k/conf"; cp "$w/$k/d/postgresql.conf" "$w/$k/conf/"
    echo "data_directory = '../d/'" >> "$w/$k/conf/postgresql.conf"; done
one 'status -D conf'; one 'stop -D conf'
for k in r m; do printf 'a\nb\n' > "$w/$k/d/postmaster.opts"; done; one 'restart -D d'
for k in r m; do rm "$w/$k/d/postmaster.opts"; done; one 'restart -D d'
for k in r m; do dd if=/dev/zero of="$w/$k/d/global/pg_control" bs=8192 count=1 2> /dev/null; done
one 'start -D d -l log -o "-p $PG_TEST_PORT -k ."'
echo "$n cases, $bad differ"
