#!/bin/bash
# Builds the command-line tools that are programs of their own (source/bin/*/main.lphc) into build/, each in seconds.
# TOOL may also name a test program (source/test/modules/*/main.lphc). Usage: tools/build_tools.sh [TOOL...]. (initdb is the server binary: tools/build.sh.)
cd "$(dirname "$0")/.." || exit 1
root=$PWD
. tools/env.sh
unset LOUPPATH
mkdir -p build
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
[ $# -gt 0 ] || set -- $(for d in source/bin/*/main.lphc; do basename "$(dirname "$d")"; done) \
    oid2name vacuumlo pg_regress pg_isolation_regress isolationtester
bad=0
for tool in "$@"; do
    p="$work/$tool"
    mkdir -p "$p/source"
    for d in backend bin common fe_utils interfaces port test timezone contrib; do ln -s "$root/source/$d" "$p/source/$d"; done
    case $tool in
        pg_regress) main=source/test/regress/pg_regress_main.lphc ;;
        pg_isolation_regress) main=source/test/isolation/isolation_main.lphc ;;
        isolationtester) main=source/test/isolation/isolationtester.lphc ;;
        simd_check) main=tools/simd/simd_check.lphc ;;
        test_json_parser_perf) main=source/test/modules/test_json_parser/perf.lphc ;;
        # (upstream links the _shlib one with libpq's copy of the parser)
        test_json_parser_*) main=source/test/modules/test_json_parser/incremental.lphc ;;
        *) main="source/bin/$tool/main.lphc" ;;
    esac
    [ -f "$main" ] || main="source/contrib/$tool/main.lphc"
    [ -f "$main" ] || main="source/test/modules/$tool/main.lphc"
    # modules are found from the entry file's directory
    cp "$main" "$p/source/main.lphc"
    cat > "$p/$tool.lppkg" <<M
name = "${tool//_/-}"
version = "19.0.0"
loup = "1.20.0"

[build]
entry = "source/main.lphc"
delivery = "native"
profile = "release"
strict_deps = false
separate = false

[permissions]
grant = ["fs", "net", "proc", "entropy"]
M
    if (cd "$p" && loup build --runtime libos -o "$root/build/$tool" > build.log 2>&1); then
        echo "build/$tool"
    else
        grep -v warning "$p/build.log" | tail -15
        bad=1
    fi
done
exit $bad
