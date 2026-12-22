#!/bin/bash
# Upstream's tests with our psql against the reference server: the regression suite, whose expected files psql writes,
# and psql's own TAP tests.
# Usage: tests/native/psql_suite.sh REFERENCE_BIN_DIR REFERENCE_BUILD_DIR WORK_DIR [PORT]
# (psql built by tools/build_tools.sh psql; WORK_DIR is emptied; run as a user that may start the reference server. The
# TAP tests need perl's IPC::Run and IO::Pty)
set -u
[ $# -ge 3 ] || { echo "usage: $0 REFERENCE_BIN_DIR REFERENCE_BUILD_DIR WORK_DIR [PORT]" >&2; exit 2; }
ref=$(cd "$1" && pwd); build=$(cd "$2" && pwd); work=$3; port=${4:-55098}
top=$(cd "$(dirname "$0")/../.." && pwd)
unset PGHOST PGPORT PGUSER PGDATABASE PGPASSWORD PGPASSFILE PGSERVICE
rm -rf "$work"; mkdir -p "$work/bin" "$work/out" "$work/tap" || exit 1
work=$(cd "$work" && pwd)
ln -s "$ref"/* "$work/bin/" && rm "$work/bin/psql" && cp "$top/build/psql" "$work/bin/psql"
"$ref/initdb" -N -A trust -U postgres --locale=C --encoding=UTF8 -D "$work/data" > "$work/log" 2>&1 ||
    { cat "$work/log"; exit 1; }
printf "port=%s\nlisten_addresses='127.0.0.1'\nunix_socket_directories=''\nfsync=off\nmax_prepared_transactions=10\n" \
    "$port" >> "$work/data/postgresql.conf"
"$ref/pg_ctl" -D "$work/data" -w -l "$work/log" start > /dev/null || { cat "$work/log"; exit 1; }
trap '"$ref/pg_ctl" -D "$work/data" -m immediate stop > /dev/null 2>&1' EXIT
in="$top/tests/upstream/src/test/regress"
( cd "$work/out" && PGTZ=America/Los_Angeles PGDATESTYLE="Postgres, MDY" \
    "$build/src/test/regress/pg_regress" --host 127.0.0.1 --port "$port" --user postgres --bindir "$work/bin" \
    --dlpath "$build/src/test/regress" --inputdir "$in" --outputdir "$work/out" --expecteddir "$in" \
    --max-connections 6 --schedule="$in/parallel_schedule" ) > "$work/regress.txt" 2>&1
a=$?
grep '^not ok\|^# .*tests' "$work/regress.txt"
( cd "$work/tap" && PATH="$work/bin:$PATH" PG_REGRESS="$build/src/test/regress/pg_regress" TESTDATADIR="$work/tap" \
    TESTLOGDIR="$work/tap/log" PG_TEST_PORT_DIR="$work/tap" with_readline=yes \
    prove -I "$top/third_party/postgresql-19.0/src/test/perl" "$top"/tests/upstream/src/bin/psql/t/*.pl )
b=$?
[ $a = 0 ] && [ $b = 0 ]
