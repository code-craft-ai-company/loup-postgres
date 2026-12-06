#!/usr/bin/env bash
# Build unit test files as native programs and run them: tools/native_test.sh <tests/unit/.../x_test.lpscr>...
#
# `loup test` runs tests under the interpreter, where core.math is the host libm; the server runs natively
# (`loup build --runtime libos`, tools/build.sh), where some library code differs (the float math functions
# did: status/loup-asks/libos-core-math-accuracy.md). This script rewrites each test file into a program
# (tools/native_test_main.py: failures are printed and counted, not fatal), builds it on the server's lane
# in build/native-tests/<name>/ and runs it. Exit status 1 if any check failed or a build failed.
# One build at a time (each takes about a minute and up to ~2 GB for the big generated tests).
set -uo pipefail
cd "$(dirname "$0")/.."
. tools/env.sh
ulimit -c 0
if [ $# -eq 0 ]; then
    echo "usage: tools/native_test.sh <test file>..." >&2
    exit 2
fi
status=0
for t in "$@"; do
    name=$(basename "$t" .lpscr)
    dir="build/native-tests/$name"
    mkdir -p "$dir"
    if ! python3 -I tools/native_test_main.py "$t" "$dir/main.loup"; then
        status=1
        continue
    fi
    pkg=$(echo "$name" | tr '_' '-')
    cat > "$dir/package.lppkg" <<EOF
name = "native-$pkg"
version = "0.1.0"
loup = "1.20.0"
authors = []

[build]
entry = "main.loup"
delivery = "native"
profile = "release"
strict_deps = false
separate = false

[dependencies]

[permissions]
grant = []
EOF
    # The build cache misses edits to modules imported through LOUPPATH (status/loup-asks/
    # build-cache-external-imports.md): always rebuild.
    rm -f "$dir/prog" "$dir/prog.loupbuild.fp"
    if ! (cd "$dir" && loup build --runtime libos -o prog 2>&1 | grep -v W_ANY_IN_AOT_MODE; exit "${PIPESTATUS[0]}") \
        > "$dir/build.log"; then
        echo "$t: native build failed (see $dir/build.log)"
        tail -5 "$dir/build.log"
        status=1
        continue
    fi
    "$dir/prog" > "$dir/out.txt"
    rc=$?
    grep '^FAIL ' "$dir/out.txt" | head -20
    echo "$t: $(tail -1 "$dir/out.txt")"
    [ $rc -eq 0 ] || status=1
done
exit $status
