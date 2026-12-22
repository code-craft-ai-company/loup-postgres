#!/bin/bash
# The tools and the server on a data directory of our own server: page checksums, small WAL segments, pg_waldump, a reset
# of the WAL, databases that come and go. It cannot run as root.
# Usage: tests/native/own_cluster.sh DIR_WITH_postgres_initdb_AND_THE_TOOLS PSQL [PORT]
bin=$(cd "$1" && pwd); psql=$2; port=${3:-55096}
work=$(mktemp -d); trap 'stop fast; rm -rf "$work"' EXIT
pid=; bad=0
P() { "$psql" -X -h 127.0.0.1 -p "$port" -U postgres -d "${db:-postgres}" -At "$@" 2>&1; }
start() {
    "$bin/postgres" -D "$work/d" -p "$port" "$@" > "$work/log" 2>&1 & pid=$!
    for _ in $(seq 100); do P -c 'select 1' > /dev/null && return; kill -0 "$pid" 2>/dev/null || break; sleep 0.3; done
    echo "the server did not start:"; cat "$work/log"; exit 1
}
stop() { # fast | immediate
    [ -n "$pid" ] || return
    if [ "$1" = fast ]; then kill -INT "$pid"; else kill -QUIT "$pid"; fi
    wait "$pid" 2>/dev/null; pid=
}
is() { # NAME GOT WANTED-PATTERN
    if [[ "$2" == $3 ]]; then echo "ok   $1"; else echo "FAIL $1"; echo "$2" | head -20; bad=1; fi
}
new() { rm -rf "$work/d"; "$bin/initdb" -A trust -U postgres -N -D "$work/d" "$@" > "$work/initdb.log" 2>&1 || cat "$work/initdb.log"; }

new --wal-segsize=1
is "checksums after initdb" "$("$bin/pg_checksums" "$work/d")" "*Bad checksums:  0*"
start
is "wal_segment_size" "$(P -c 'show wal_segment_size')" "1MB"
is "min and max_wal_size" "$(P -c 'show min_wal_size' -c 'show max_wal_size')" $'5MB\n64MB'
is "data_checksums" "$(P -c 'show data_checksums')" "on"
P -c "create table t as select g a, repeat('x', 500) b from generate_series(1, 5000) g" -c "create index on t (a)" \
    -c "create database x" -c "create table big as select g, md5(g::text) m from generate_series(1, 60000) g" > /dev/null
db=x P -c "create table inx as select 1 a" > /dev/null
file=$(P -c "select pg_relation_filepath('t')"); node=$(P -c "select oid from pg_database where datname = 'x'")
stop immediate; start
is "crash recovery" "$(P -c 'select count(*), sum(a) from t' -c 'select count(*) from big')" $'5000|12502500\n60000'
is "the new database after a crash" "$(db=x P -c 'select * from inx')" "1"
P -c "checkpoint" > /dev/null
is "the database's directory" "$(cat "$work/d/base/$node/PG_VERSION")" "19"
P -c "drop database x" -c "checkpoint" > /dev/null
is "a dropped database's directory" "$(ls -d "$work/d/base/$node" 2>&1)" "*No such file*"
P -c "select pg_create_restore_point('mark')" -c "select pg_switch_wal()" > /dev/null
stop fast
is "checksums after a shutdown" "$("$bin/pg_checksums" "$work/d")" "*Bad checksums:  0*"
seg=$(ls "$work/d/pg_wal" | grep '^0' | head -1)
dump=$("$bin/pg_waldump" -p "$work/d" -s "0/$(printf %X $((16#${seg:16} * 1048576 + 0)))" 2>&1)
is "pg_waldump" "$dump" "*RESTORE_POINT mark*CHECKPOINT_SHUTDOWN*"

# a damaged page
cp "$work/d/$file" "$work/whole"
printf zz | dd of="$work/d/$file" bs=1 seek=5000 conv=notrunc 2> /dev/null
is "pg_checksums finds it" "$("$bin/pg_checksums" "$work/d" 2>&1)" "*verification failed in file*$file\", block 0: *Bad checksums:  1*"
start
out=$(P -v VERBOSITY=verbose <<Q
select count(*) from t;
set ignore_checksum_failure = on;
select count(*) from t;
Q
)
is "reading it" "$out" "ERROR:  XX001: invalid page in block 0 of relation \"$file\"
LOCATION:  buffer_readv_report, bufmgr.c:8919
SET
WARNING:  XX001: ignoring checksum failure in block 0 of relation \"$file\"
LOCATION:  buffer_readv_report, bufmgr.c:8919
5000"
is "the log" "$(cat "$work/log")" "*page verification failed, calculated checksum *invalid page in block 0*"
stop immediate
printf '\377\377' | dd of="$work/d/$file" bs=1 seek=18 conv=notrunc 2> /dev/null
printf '\377\377\377\377' | dd of="$work/d/$file" bs=1 seek=12 conv=notrunc 2> /dev/null
start
is "zero_damaged_pages" "$(P -c 'set zero_damaged_pages = on' -c 'select count(*) < 5000 from t')" \
    $'SET\nWARNING:  invalid page in block 0 *; zeroing out page\nt'
stop immediate
cp "$work/whole" "$work/d/$file"

start; stop fast
is "disable checksums" "$("$bin/pg_checksums" -d "$work/d" 2>&1)" "*Checksums disabled in cluster"
start
is "data_checksums off" "$(P -c 'show data_checksums' -c 'update t set a = a where a < 100' -c 'checkpoint')" "off*"
stop fast
is "enable checksums" "$("$bin/pg_checksums" -e "$work/d" 2>&1)" "*Checksums enabled in cluster"
is "check them" "$("$bin/pg_checksums" "$work/d")" "*Bad checksums:  0*"

is "pg_resetwal" "$("$bin/pg_resetwal" -x 100000 -o 50000 --wal-segsize=2 "$work/d" 2>&1)" "Write-ahead log reset"
printf 'min_wal_size = 5MB\n' >> "$work/d/postgresql.conf"
start
is "after the reset" "$(P -c 'select count(*) from t' -c 'show wal_segment_size' -c "select pg_current_xact_id()::text::int >= 100000")" \
    $'5000\n2MB\nt'
P -c "create table after_reset (a int)" -c "insert into after_reset values (1)" > /dev/null
is "OIDs after the reset" "$(P -c "select 'after_reset'::regclass::oid >= 50000")" "t"
stop immediate; start
is "a crash after the reset" "$(P -c 'select * from after_reset')" "1"
stop fast
is "a new epoch" "$("$bin/pg_resetwal" -e 1 "$work/d" 2>&1)" "Write-ahead log reset"
start
is "rows from before it" "$(P -c 'select count(*) from t' -c "select pg_current_xact_id()::text::int8 >> 32" -c 'insert into after_reset values (2)' -c 'select count(*) from after_reset')" \
    $'5000\n1\nINSERT 0 1\n2'
stop fast

new --no-data-checksums
start
is "no checksums" "$(P -c 'show data_checksums')" "off"
stop fast
is "pg_checksums without them" "$("$bin/pg_checksums" "$work/d" 2>&1)" "*data checksums are not enabled in cluster"
[ $bad = 0 ] && echo "all ok"
exit $bad
