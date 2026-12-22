#!/bin/bash
# Runs unchanged upstream TAP tests against a Loup installation.
#   tests/harness/tap_tests.sh --bindir DIR --out DIR [--timeout SECONDS] TEST.pl...
# DIR holds the programs (postgres, initdb, pg_ctl, psql, ...), Loup's or a mix with upstream's; TEST.pl is a path below
# third_party/postgresql-19.0 (src/test/subscription/t/001_rep_changes.pl). As root, set LOUP_PG_TEST_USER to an
# unprivileged user: PostgreSQL's programs refuse to run as root. One line per test: "ok" or "FAIL" with prove's
# summary; the full output is in OUT/<name>.txt. The clusters listen on TCP only, as the Loup server does; with
# LOUP_PG_TAP_TCP set to the empty string they use Unix-domain sockets as upstream does.
set -u
here=$(cd "$(dirname "$0")" && pwd)
third=${LOUP_PG_THIRD_PARTY:-$here/../../third_party}
src=$third/postgresql-19.0
bin= out= limit=600
while [ $# -gt 0 ]; do
    case $1 in
        --bindir) bin=$2; shift 2 ;;
        --out) out=$2; shift 2 ;;
        --timeout) limit=$2; shift 2 ;;
        *) break ;;
    esac
done
[ -n "$bin" ] && [ -n "$out" ] && [ $# -gt 0 ] || { sed -n 2,8p "$0"; exit 2; }
as=()
if [ "$(id -u)" = 0 ]; then
    u=${LOUP_PG_TEST_USER:?set LOUP_PG_TEST_USER when running as root}
    as=(setpriv --reuid="$u" --regid="$u" --clear-groups)
fi
mkdir -p "$out"
status=0
for t in "$@"; do
    name=$(echo "$t" | sed 's/^src\///; s/^test\///; s/\/t\//-/; s/\//-/g; s/\.pl$//')
    dir=$out/$name
    rm -rf "$dir"
    mkdir -p "$dir"
    [ ${#as[@]} -gt 0 ] && chown "$u" "$dir"
    (cd "$dir" && timeout "$limit" "${as[@]}" env HOME="$dir" LANG=C PATH="$bin:$PATH" with_icu=no with_readline=no \
        enable_injection_points=no TESTDATADIR="$dir" TESTLOGDIR="$dir/log" PG_TEST_PORT_DIR="$dir/ports" \
        PG_REGRESS="$third/pg-ref-build/src/test/regress/pg_regress" top_builddir="$third/pg-ref-build" \
        REGRESS_SHLIB="$third/pg-ref-build/src/test/regress/regress.so" \
        PERL5LIB="$here/perl:$src/src/test/perl" \
        prove -v --exec "perl ${LOUP_PG_TAP_TCP--MLoupTcp} -I$src/$(dirname "$(dirname "$t")")" "$src/$t") > "$out/$name.txt" 2>&1
    rc=$?
    if [ $rc = 0 ]; then
        echo "ok   $name: $(grep -c '^ok ' "$out/$name.txt")"
    else
        status=1
        echo "FAIL $name: rc $rc, $(grep -c '^ok ' "$out/$name.txt") ok, $(grep -c '^not ok ' "$out/$name.txt") not ok"
    fi
done
exit $status
