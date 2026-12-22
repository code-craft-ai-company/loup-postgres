#!/bin/bash
# The runs of pg_waldump that do not depend on the WAL's format, with upstream's program and ours: output and exit status
# must agree. (What our WAL's records look like is checked on a data directory of our server: tests/native/own_cluster.sh.)
# Usage: tests/native/pg_waldump.sh REFERENCE_BIN_DIR [OUR_BIN_DIR]
ref=$1; ours=${2:-$(dirname "$0")/../../build}
ours=$(cd "$ours" && pwd); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
unset PGDATA
mkdir "$work/none" "$work/full" "$work/wal"; touch "$work/full/x" "$work/wal/000000010000000000000002" "$work/a.tar"
"$ref/initdb" -N -A trust -U postgres -D "$work/data" > "$work/initdb.log" 2>&1 || { cat "$work/initdb.log"; exit 1; }
seg=$(ls "$work/data/pg_wal" | grep '^0' | head -1)
run() { # BIN
    cd "$work" || exit 1
    export PATH="$1:$SAVED"
    while IFS= read -r args; do
        echo "== $args"
        eval "pg_waldump $args" 2>&1; echo "exit $?"
    done <<C

--help
-?
--version
-q -V
-q -?
foo
foo bar
foo bar baz
--foo
-n
-r list
--rmgr=LIST
-r foo
-r custom128 -r custom12
-r custom300
--block bad
-B 4294967295 -R 1/2/3
-B 3
--fork bad
--fork=main -n bad
--limit bad
-R bad
-R 1/2
-R 0/1/2
-R 1/0/0
--rmgr bad
--start bad
-s 1/
-s 1
-e /1
--end bad
-t bad
-t 0
-t -1
-t 4294967296
-t 0x
-t '1 x'
-x bad
-z -q
--stats=foo
--stats=
-p nowhere
-p none
-p none foo
-p full/x
-p none --save-fullpage=full
--save-fullpage=full/x -p none
-p data
-p data/pg_wal
-p data nofile
none/foo
nowhere/foo
-p a.tar
-p a.tar -s 0/1
-p a.tar foo
-p a.tar -s 0/1 -f
-p b.tar -s 0/1
-p data -s 0/1 $seg
-p data -s FF/1 $seg
-p data -e FF/1 $seg
-p data $seg nofile
C
}
SAVED=$PATH
run "$ref" > "$work/ref.out" 2>&1
export PATH=$SAVED
run "$ours" > "$work/our.out" 2>&1
export PATH=$SAVED
if diff "$work/ref.out" "$work/our.out"; then echo "identical: $(grep -c '^== ' "$work/ref.out") runs"; else exit 1; fi
