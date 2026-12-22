#!/bin/bash
# The same runs of upstream's pg_archivecleanup and ours: output, exit status and what is left must agree.
# Usage: tests/native/pg_archivecleanup.sh REFERENCE_BIN_DIR [OUR_BIN_DIR]
ref=$1; ours=${2:-$(dirname "$0")/../../build}
ours=$(cd "$ours" && pwd); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
run() { # BIN: every case, in a directory of its own
    cd "$work" || exit 1
    export PATH="$1:$SAVED"
    n=0
    while IFS= read -r args; do
        rm -rf a; mkdir a; mkdir a/000000010000003700000001.d
        for f in 00000001000000370000000C.gz 00000001000000370000000D 00000002000000370000000C 00000001000000370000000D.backup \
            00000001000000370000000D.00000028.backup 00000001000000370000000E 00000001000000370000000F.partial \
            00000001000000370000000B.partial 00000001.history unrelated_file; do echo x > "a/$f"; done
        echo "== $args"
        eval "pg_archivecleanup $args" > o 2> e; r=$?
        sort o; [ -s o ] && echo "--"; sort e; echo "exit $r"; ls a
    done <<'C'

a
notexist foo
notexist 00000001000000370000000E
a foo bar baz
a foo
--help
-?
-V
--version
--help x
-V x
a --help
a -z
--nope a
--d a b
--dr a 00000001000000370000000E
--de a 00000001000000370000000E
--clean=1 a b
-x
--strip-extension
-n -d a 00000001000000370000000E
a 00000001000000370000000E -nd
-x.gz a 00000001000000370000000E
-x .gz a 00000001000000370000000E.partial
--strip-extension=.gz a 00000001000000370000000E.00000020.backup
--strip .gz a 00000001000000370000000E.gz
-b a 00000001000000370000000E
-b a 00000009000000370000000F
a 00000001000000370000000e
a 00000001000000370000000E.backup
a 00000001000000370000000E.x.backup
a 00000001000000370000000E.1x.backup
-- a 00000001000000370000000E
-- -n a
unrelated a
-bnx a
C
}
SAVED=$PATH
(run "$ref") > "$work/ref.txt"; (run "$ours") > "$work/our.txt"
diff "$work/ref.txt" "$work/our.txt" && echo "pg_archivecleanup: ok ($(grep -c '^==' "$work/ref.txt") cases)"
