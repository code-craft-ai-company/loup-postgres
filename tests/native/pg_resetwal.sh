#!/bin/bash
# The same runs of upstream's pg_resetwal and ours on a stopped upstream cluster: output, exit status, pg_control and the
# files of pg_wal must agree. It cannot run as root.
# Usage: tests/native/pg_resetwal.sh REFERENCE_BIN_DIR [OUR_BIN_DIR]
ref=$1; ours=${2:-$(dirname "$0")/../../build}
ours=$(cd "$ours" && pwd); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
"$ref/initdb" -N -A trust -U postgres -D "$work/clean" > "$work/initdb.log" 2>&1 || { cat "$work/initdb.log"; exit 1; }
# the file our server's checkpoints have: magic, next XID, OID and tuple id, one MultiXact with two members, a word more
mkdir "$work/clean/pg_catalog"
python3 -I - "$work/clean" <<'P'
import struct, sys
d = sys.argv[1]
redo = struct.unpack_from('<Q', open(d + '/global/pg_control', 'rb').read(), 40)[0]
body = struct.pack('<10Q', 77, 700, 16384, 5, 1, 1, 2, 101, 102, 9)
c = 0xffffffff
for b in body:
    c ^= b
    for _ in range(8):
        c = (c >> 1) ^ 0x82f63b78 if c & 1 else c >> 1
open('%s/pg_catalog/state-%016X' % (d, redo), 'wb').write(body + struct.pack('<Q', c ^ 0xffffffff))
P
run() { # BIN: every case, on a fresh copy
    cd "$work" || exit 1
    export PATH="$1:$SAVED"
    while IFS= read -r line; do
        rm -rf d; cp -r clean d
        prepare=${line%%|*}; args=${line#*|}
        eval "$prepare"
        echo "== $line"
        eval "pg_resetwal $args" > o 2> e; r=$?
        cat o; [ -s o ] && echo "--"; cat e; echo "exit $r"
        ls d/pg_wal d/pg_wal/summaries d/pg_wal/archive_status
        # pg_control without its times, its CRC and, when it was guessed, the identifier
        python3 -I - "$prepare" <<'P'
import sys
b = bytearray(open('d/global/pg_control', 'rb').read())
for a, n in ((24, 8), (112, 8), (308, 4)): b[a:a + n] = bytes(n)
if 'pg_control' in sys.argv[1]: b[0:8] = bytes(8)
print(b[:312].hex())
P
    done <<'C'
|
|--help
|--version
|-n d
|d
|-D d -n
|--pgdata=d
|-f d
touch d/postmaster.pid|d
|foo
|d/PG_VERSION
|foo bar
|d bar
|-c foo d
|-c 10,bar d
|-c 1,10 d
|-c 10,1 d
|-c 10,20 -n d
|-c 0,20 -n d
|-c 10 d
|-e foo d
|-e -1 d
|-e 3 -n d
|-l foo d
|-l 00000001000000320000004B -n d
|-l 00000002000000320000004b d
|-l 00000001000000320000004BX -n d
|-m foo d
|-m 10,bar d
|-m 0,10 d
|-m 10,0 d
|-m 10,5 d
|-m 10,5 -n d
|-o foo d
|-o 0 d
|-o 0x20 -n d
|-o 100000 d
|-O foo d
|-O -1 d
|-O 0 d
|-O 77 -n d
|--wal-segsize foo d
|--wal-segsize 13 d
|--wal-segsize 0 d
|--wal-segsize 2000 d
|--wal-segsize '8 ' -n d
|--wal-segsize=1 d
|--wal-segsize=64 d
|-u foo d
|-u 1 d
|-u 1000 -n d
|-x foo d
|-x 1 d
|-x -1 d
|-x 10000000000 d
|-x 5000 d
|-e 1 -x 5000 -o 100000 -m 32768,1 -O 60000 -l 00000001000000320000004B --wal-segsize 1 d
|--char-signedness foo d
|--char-signedness UNSIGNED d
|--char-signedness signed -n d
|--nope d
|-q d
|-x
|--next-oid
|--multi 3,4 d
mkdir d/pg_wal/x; touch d/pg_wal/0000000100000000000000{07,08.partial} d/pg_wal/00000002.history d/pg_wal/summaries/0000000100000000014EA3D00000000001500028.summary d/pg_wal/archive_status/000000010000000000000007.done d/pg_wal/archive_status/00000002.history.done|d
rm d/global/pg_control|d
rm -r d/pg_wal/summaries|d
rm d/PG_VERSION|d
echo 18 > d/PG_VERSION|d
C
}
SAVED=$PATH
run "$ref" > "$work/ref.out" 2>&1
export PATH=$SAVED
run "$ours" > "$work/our.out" 2>&1
export PATH=$SAVED
if diff "$work/ref.out" "$work/our.out"; then echo "identical: $(grep -c '^== ' "$work/ref.out") runs"; else exit 1; fi
