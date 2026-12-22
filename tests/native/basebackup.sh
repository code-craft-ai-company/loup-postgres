#!/bin/bash
# Base backups of our server by upstream's pg_basebackup: plain, tar, compressed, throttled and on the server; a server
# started from one; a standby, a backup taken from it and its promotion; an incremental backup. It cannot run as root.
# Usage: tests/native/basebackup.sh DIR_WITH_postgres_AND_initdb UPSTREAM_BINDIR [PORT]
bin=$(cd "$1" && pwd); up=$2; port=${3:-55094}
work=$(mktemp -d); bad=0; declare -A pids
trap 'for n in "${!pids[@]}"; do kill -QUIT "${pids[$n]}" 2> /dev/null; done; wait; [ -n "$KEEP" ] || rm -rf "$work"' EXIT
P() { local at=$1; shift; "$up/psql" -X -h 127.0.0.1 -p $((port + at)) -U postgres -d "${db:-postgres}" -At "$@" 2>&1; }
B() { local at=$1; shift; timeout 300 "$up/pg_basebackup" -h 127.0.0.1 -p $((port + at)) -U postgres "$@" 2>&1; }
start() { # NAME PORT_OFFSET OPTIONS...
    local n=$1 at=$2; shift 2
    "$bin/postgres" -D "$work/$n" -p $((port + at)) "$@" >> "$work/$n.log" 2>&1 & pids[$n]=$!
    for _ in $(seq 200); do
        P "$at" -c 'select 1' > /dev/null && return
        kill -0 "${pids[$n]}" 2> /dev/null || break
        sleep 0.3
    done
    echo "FAIL the server $n did not start:"; tail -30 "$work/$n.log"; bad=1; return 1
}
stop() { kill "-${2:-INT}" "${pids[$1]}"; wait "${pids[$1]}" 2> /dev/null; unset "pids[$1]"; }
is() { # NAME GOT WANTED-PATTERN
    if [[ "$2" == $3 ]]; then echo "ok   $1"; else echo "FAIL $1"; echo "$2" | head -20; bad=1; fi
}
until_is() { # PORT_OFFSET SQL WANTED
    for _ in $(seq 200); do [ "$(P "$1" -c "$2")" = "$3" ] && return 0; sleep 0.2; done; return 1
}
sums="select count(*), sum(a), md5(string_agg(b, '' order by a)) from t"

"$bin/initdb" -A trust -U postgres -N -D "$work/a" > "$work/initdb.log" 2>&1 || cat "$work/initdb.log"
cat >> "$work/a/postgresql.conf" <<C
summarize_wal = on
wal_keep_size = 256MB
C
start a 0 || exit 1
P 0 -c "create table t as select g a, repeat('x', 300) || g b from generate_series(1, 20000) g" \
    -c "create unlogged table u as select 1 a" -c "create index on t (a)" > /dev/null

is "plain, streamed WAL" "$(B 0 -D "$work/plain" -c fast -X stream)" ""
is "pg_verifybackup" "$("$up/pg_verifybackup" -n "$work/plain" 2>&1)" "backup successfully verified"
is "the backup's label" "$(cat "$work/plain/backup_label")" "START WAL LOCATION: *BACKUP METHOD: streamed
BACKUP FROM: primary
START TIME: *
LABEL: pg_basebackup base backup
START TIMELINE: 1"
is "tar with fetched WAL" "$(B 0 -D "$work/tar" -c fast -Ft -X fetch)" ""
is "its files" "$(tar tf "$work/tar/base.tar" | grep -c '^pg_wal/0')" "[1-9]*"
is "client gzip" "$(B 0 -D "$work/gz" -c fast -Ft -z -X none 2>&1)" "NOTICE:  WAL archiving is not enabled*"
is "server gzip" "$(B 0 -D "$work/sgz" -c fast -Ft --compress server-gzip:5 -X fetch)" ""
is "its archive" "$(gzip -dc "$work/sgz/base.tar.gz" | tar tf - | grep -c PG_VERSION)" "[2-9]*"
is "server gzip, extracted" "$(B 0 -D "$work/sgzp" -c fast --compress server-gzip -X fetch)" ""
is "pg_verifybackup of it" "$("$up/pg_verifybackup" -n "$work/sgzp" 2>&1)" "backup successfully verified"
is "on the server" "$(B 0 --target "server:$work/onserver" -c fast -X fetch)" ""
is "what is there" "$(ls "$work/onserver")" $'backup_manifest\nbase.tar'
is "throttled" "$(B 0 -D "$work/slow" -c fast -r 100M -X none --no-manifest --checkpoint=fast)" "NOTICE:*"
is "no manifest" "$(ls "$work/slow/backup_manifest" 2>&1)" "*No such file*"
is "SHA256 manifest" "$(B 0 -D "$work/sha" -c fast --manifest-checksums SHA256 -X fetch)" ""
is "pg_verifybackup of it" "$("$up/pg_verifybackup" -n "$work/sha" 2>&1)" "backup successfully verified"
is "a wrong option" "$(P 0 -d "dbname=postgres replication=database" -c "BASE_BACKUP (label 'x', foo 1)")" \
    'ERROR:  unrecognized base backup option: "foo"'
wrong=$(B 0 -D "$work/none" -c fast -X fetch --manifest-checksums nope)
is "a wrong checksum" "$wrong" '*unrecognized checksum algorithm: "nope"*'

start plain 1
is "a server from the backup" "$(P 1 -c "$sums")" "$(P 0 -c "$sums")"
is "its unlogged table" "$(P 1 -c "select count(*) from u")" "0"
stop plain

# a standby
is "with a slot and -R" "$(B 0 -D "$work/b" -c fast -R -C -S sb)" ""
cat >> "$work/b/postgresql.conf" <<C
wal_receiver_status_interval = 1
C
start b 1
is "in recovery" "$(P 1 -c 'select pg_is_in_recovery()')" "t"
P 0 -c "insert into t select g, 'later' || g from generate_series(20001, 25000) g" > /dev/null
until_is 1 "select count(*) from t" 25000
is "the standby's rows" "$(P 1 -c "$sums")" "$(P 0 -c "$sums")"
is "pg_control_recovery" "$(P 1 -c "select min_recovery_end_lsn > '0/0', min_recovery_end_timeline, backup_start_lsn,
    end_of_backup_record_required from pg_control_recovery()")" "t|1|0/00000000|f"

# a backup from the standby, while the primary goes on
P 0 -c "update t set b = b || 'u' where a % 7 = 0" -c checkpoint > /dev/null
is "from the standby" "$(B 1 -D "$work/c" -c fast -X stream)" ""
is "its label" "$(cat "$work/c/backup_label")" "*BACKUP FROM: standby*"
is "pg_verifybackup of it" "$("$up/pg_verifybackup" -n "$work/c" 2>&1)" "backup successfully verified"
rm -f "$work/c/standby.signal"
sed -i "s/^primary_/#&/" "$work/c/postgresql.auto.conf"
touch "$work/c/recovery.signal"
echo "restore_command = 'false'" >> "$work/c/postgresql.auto.conf"
start c 2 && is "a server from it" "$(P 2 -c "$sums" -c 'select pg_is_in_recovery()')" "$(P 0 -c "$sums")"$'\nf'
is "its log" "$(cat "$work/c.log")" "*completed backup recovery with redo LSN*consistent recovery state reached at*"
[ -n "${pids[c]}" ] && stop c

# a standby of the standby, and the promotion of the first
is "cascading backup" "$(B 1 -D "$work/e" -c fast -R)" ""
start e 3
P 0 -c "insert into t values (0, 'zero')" > /dev/null
until_is 3 "select count(*) from t" 25001; is "the cascaded row" "$(P 3 -c 'select b from t where a = 0')" "zero"
stop a
is "promotion" "$(P 1 -c 'select pg_promote()' -c 'select pg_is_in_recovery()')" $'t\nf'
P 1 -c "insert into t values (-1, 'minus')" > /dev/null
until_is 3 "select count(*) from t" 25002
is "after the switch of timelines" "$(P 3 -c 'select b from t where a = -1' -c 'select pg_is_in_recovery()')" $'minus\nt'
stop e; stop b

# incremental
start a 0
is "full" "$(B 0 -D "$work/full" -c fast)" ""
P 0 -c "update t set b = 'changed' where a = 77" -c "create table n as select 5 five" > /dev/null
is "incremental" "$(B 0 -D "$work/inc" -c fast --incremental "$work/full/backup_manifest")" ""
is "its label" "$(cat "$work/inc/backup_label")" "*INCREMENTAL FROM LSN: 0/*INCREMENTAL FROM TLI: 1"
is "its files" "$(find "$work/inc" -name 'INCREMENTAL.*' | wc -l)" "[1-9]*"
is "is smaller" "$(($(du -sk "$work/full/base" | cut -f1) > $(du -sk "$work/inc/base" | cut -f1)))" "1"
is "pg_combinebackup" "$("$up/pg_combinebackup" "$work/full" "$work/inc" -o "$work/whole" 2>&1)" ""
start whole 4 && is "a server from the combination" "$(P 4 -c "$sums" -c 'select * from n')" "$(P 0 -c "$sums")"$'\n5'
exit $bad
