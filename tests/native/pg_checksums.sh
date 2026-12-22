#!/bin/bash
# The same runs of upstream's pg_checksums and ours on copies of a stopped upstream cluster, some of them damaged: output,
# exit status and the files afterwards must agree. initdb cannot run as root.
# Usage: tests/native/pg_checksums.sh REFERENCE_BIN_DIR [OUR_BIN_DIR]
ref=$1; ours=${2:-$(dirname "$0")/../../build}
ours=$(cd "$ours" && pwd); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
for k in on off; do
    flag=--data-checksums; [ $k = off ] && flag=--no-data-checksums
    "$ref/initdb" $flag -N -A trust -U postgres -D "$work/$k" > "$work/initdb.log" 2>&1 ||
        { cat "$work/initdb.log"; exit 1; }
done
mkdir "$work/t"; mkdir "$work/t/PG_19_202610061"; ln -s "$work/t" "$work/on/pg_tblspc/16999"
cp "$work/on/base/5/1259" "$work/t/PG_19_202610061/16998"
run() { # BIN
    cd "$work" || exit 1
    export PATH="$1:$SAVED"
    while IFS='|' read -r from prepare args; do
        rm -rf d; cp -r "$from" d
        eval "$prepare"
        echo "== $from|$prepare|$args"
        eval "pg_checksums $args" > o 2> e; r=$?
        # (directories are read in the file system's order)
        grep -v '^pg_checksums: .*in file' o
        echo "--"; grep 'in file' e | sort; grep -v 'in file' e; echo "exit $r"
        python3 -I - <<'P'
import hashlib, os
h = hashlib.md5()
for d, ds, fs in sorted(os.walk('d')):
    for f in sorted(fs):
        b = bytearray(open(d + '/' + f, 'rb').read())
        if f == 'pg_control' and len(b) > 312: b[24:32] = bytes(8); b[308:312] = bytes(4)
        h.update((d + f).encode() + bytes(b))
print(h.hexdigest())
P
    done <<'C'
on||--help
on||--version
on||d
on||-c -D d
on||--check --pgdata=d -v
on||-P d
on||-f 1259 d
on||-v -f 1259 d
on||-f 1 d
on||-f x d
on||-f -1 d
on||-f 99999999999 d
on||-f 1259 -e d
on||-d -f 1259 d
on||-e d
on||-d d
on||-d -N d
on||-d -v d
on||--sync-method=syncfs -d d
on||--sync-method=foo -d d
on||d d2
on||nowhere
on||
on||-Z
on||--filenode
off||d
off||-d d
off||-e d
off||-e -N -v d
off||-e -P -N d
on|dd if=/dev/zero of=d/base/5/1259 bs=1 seek=9000 count=100 conv=notrunc 2>/dev/null|d
on|dd if=/dev/zero of=d/base/5/1259 bs=1 seek=9000 count=100 conv=notrunc 2>/dev/null|-f 1259 d
on|dd if=/dev/zero of=d/base/5/1249 bs=8192 seek=3 count=1 conv=notrunc 2>/dev/null|d
on|cp d/base/5/1259 d/base/5/99990.1|-f 99990 d
off|cp d/base/5/1259 d/base/5/99990.1|-N -e d
on|cp d/base/5/1259 d/base/5/99990.x|d
on|echo foo > d/base/5/99991|-f 99991 d
on|touch d/base/5/99992 d/base/5/99993_fsm d/base/5/pgsql_tmp1 d/global/pg_internal.init.12 d/base/5/.DS_Store; echo x > d/base/5/pgsql_tmp2|d
on|echo foo > d/global/foo|-c d
on|rm d/PG_VERSION|d
on|echo 18 > d/PG_VERSION|d
on|echo foo > d/PG_VERSION|d
on|rm d/global/pg_control|d
on|truncate -s 100 d/global/pg_control|d
on|printf 0123456789 | dd of=d/global/pg_control bs=1 seek=50 conv=notrunc 2>/dev/null|d
on|rm -r d/pg_tblspc/16999; mkdir d/pg_tblspc/16997|d
on|rm -r d/base|d
C
}
SAVED=$PATH
run "$ref" > "$work/ref.out" 2>&1
export PATH=$SAVED
run "$ours" > "$work/our.out" 2>&1
export PATH=$SAVED
if diff "$work/ref.out" "$work/our.out"; then echo "identical: $(grep -c '^== ' "$work/ref.out") runs"; else exit 1; fi
