#!/bin/bash
# Compares the Loup pg_regress, pg_isolation_regress and isolationtester with the C ones: what they print, their exit
# codes and the files that they leave. Their tests run against upstream's server, which this starts in a scratch
# directory. Not as root. Usage: tests/native/pg_regress.sh REFERENCE_BINDIR LOUP_BINDIR [UPSTREAM_SRC]
# KEEP=dir keeps the outputs. SPECS=... names the isolation tests (default: all of upstream's schedule).
ref=$1 loup=$2
[ -x "$ref/pg_regress" ] && [ -x "$loup/pg_regress" ] || { sed -n '2,6s/^# //p' "$0"; exit 2; }
src=${3:-$(dirname "$ref")/../postgresql-19.0/src}
tmp=$(mktemp -d /var/tmp/pgt/pg_regress.XXXXXX) || exit 2
out=${KEEP:-$tmp/out}
mkdir -p "$out"
port=${PORT:-55321}
trap '"$ref/pg_ctl" -D "$tmp/data" -m immediate stop > /dev/null 2>&1; rm -rf "$tmp"' EXIT
export PGUSER=postgres LC_ALL=C TMPDIR=$tmp
unset PGHOST PGPORT PGDATABASE PGOPTIONS
"$ref/initdb" -D "$tmp/data" -U postgres -A trust -N > /dev/null || exit 2
printf "max_prepared_transactions = 10\nport = $port\nunix_socket_directories = ''\n" >> "$tmp/data/postgresql.conf"
"$ref/pg_ctl" -D "$tmp/data" -l "$tmp/log" -w start > /dev/null || exit 2

cases=0 bad=0
# Differences of times, process IDs, directories of sockets and builds
norm() {
    sed -E -e "s#$tmp/work/(ref|loup)#WORK#g" -e "s#$ref#BIN#g; s#$loup#BIN#g" -e 's/ +[0-9]+ ms$/ N ms/' \
        -e 's/with PID [0-9]+/with PID N/' -e 's#pg_regress-[A-Za-z0-9]{6}#pg_regress-X#g' \
        -e 's/[0-9]{4}-[0-9]+-[0-9]+ [0-9:]+[.][0-9]+ [+-][0-9]+/TIME/' "$1"
}

# compare NAME PROGRAM ARGS...: runs both, in directories of the same content; {} in ARGS is that directory
compare() {
    local name=$1 program=$2 who dir code
    shift 2
    cases=$((cases + 1))
    for who in ref loup; do
        dir=$tmp/work/$who
        rm -rf "$tmp/work" && mkdir -p "$dir"
        cp -R "$tmp/input/." "$dir"
        [ -z "$prepare" ] || (cd "$dir" && eval "$prepare")
        (cd "$dir" && env $settings "${!who}/$program" "${@//\{\}/$dir}" < "${stdin:-/dev/null}" > "$tmp/o" 2> "$tmp/e")
        code=$?
        {
            echo "exit $code"
            echo "--- stdout"; norm "$tmp/o"
            echo "--- stderr"; norm "$tmp/e"
            for f in $(cd "$dir" && find . -type f -not -path './data*' -not -name postmaster.log -not -name initdb.log |
                sort); do
                echo "--- $f"; norm "$dir/$f"
            done
            echo "--- left"; (cd "$dir" && find . -type d -not -path './*/data/*' | sort)
            ls -A "$tmp" | grep -v '^\(o\|e\)$' | sed 's/\.[A-Za-z0-9]*$//' | sort
        } > "$out/$cases.$who" 2>&1
        # (the names of a group come in the order in which the tests end)
        [ -z "$sorted" ] || perl -i -pe 's/^(# parallel group .*:  )(.*)/$1 . join(" ", sort split(" ", $2))/e' \
            "$out/$cases.$who"
    done
    if cmp -s "$out/$cases.ref" "$out/$cases.loup"; then echo "same    $cases $name"; else
        echo "DIFFERS $cases $name"; bad=$((bad + 1)); diff "$out/$cases.ref" "$out/$cases.loup" | head -${LINES_SHOWN:-15}
    fi
}

# ---- a small suite
in=$tmp/input
mkdir -p "$in/sql" "$in/expected" "$in/specs" "$tmp/work"
echo "SELECT 1 AS one;" > "$in/sql/good.sql"
printf 'SELECT 1 AS one;\n one \n-----\n   1\n(1 row)\n\n' > "$in/expected/good.out"
echo "SELECT 2 AS two;" > "$in/sql/other.sql"
printf 'SELECT 2 AS two;\n two \n-----\n   3\n(1 row)\n\n' > "$in/expected/other.out"
printf 'SELECT 2 AS two;\n two \n-----\n   2\n(1 row)\n\n' > "$in/expected/other_1.out"
echo "SELECT 3 AS three;" > "$in/sql/wrong.sql"
printf 'SELECT 3 AS three;\n three \n-------\n     4\n(1 row)\n\nmore\nlines\n' > "$in/expected/wrong.out"
printf 'SELECT 3 AS three;\n three \n-------\n     4\n(1 row)\n\n' > "$in/expected/wrong_7.out"
echo "SELECT generate_series(1, 200);" > "$in/sql/long.sql"
echo "nothing" > "$in/expected/long.out"
printf '\\! kill -9 $PPID\n' > "$in/sql/killed.sql"
echo > "$in/expected/killed.out"
printf 'SELECT 1/0;\n\\q\n' > "$in/sql/quit.sql"
printf '\\set ON_ERROR_STOP 1\nSELECT 1/0;\n' > "$in/sql/stop.sql"
printf 'SELECT 1/0;\nERROR:  division by zero\n\\q\n' > "$in/expected/quit.out"
printf '\\set ON_ERROR_STOP 1\nSELECT 1/0;\nERROR:  division by zero\n' > "$in/expected/stop.out"
cat > "$in/sql/env.sql" <<'Q'
\echo :HIDE_TABLEAM :HIDE_TOAST_COMPRESSION
\getenv a PG_ABS_BUILDDIR
\getenv b PG_DLSUFFIX
\getenv c PGCLIENTENCODING
\getenv d PGTZ
\getenv e LC_MESSAGES
\echo :a :b :c :d :e
SHOW TimeZone; SHOW DateStyle; SHOW intervalstyle; SHOW application_name; SHOW client_encoding;
SELECT rolname, rolcanlogin FROM pg_roles WHERE rolname LIKE 'regress\_%' ORDER BY 1;
SELECT datname, datcollate, datlocprovider, pg_encoding_to_char(encoding), datacl FROM pg_database
  WHERE datname LIKE '%regression%' ORDER BY 1;
SELECT setdatabase::regclass IS NULL, setconfig FROM pg_db_role_setting;
SELECT extname FROM pg_extension ORDER BY 1;
Q
echo > "$in/expected/env.out"
printf '# a comment\n\ntest: good\ntest: good other   good\ntest:  other\t \n' > "$in/schedule"
printf 'test: good wrong killed quit stop\ntest: long\ntest: wrong\n' > "$in/bad_schedule"
printf 'test: good\ntests: x\n' > "$in/syntax1"
printf 'test: \n' > "$in/syntax2"
{ printf 'test:'; for i in $(seq 101); do printf ' good'; done; echo; } > "$in/many"
r="--bindir=$ref --host=127.0.0.1 --port=$port --user=postgres --inputdir={} --outputdir={}"
prepare= settings= stdin= sorted=
compare help pg_regress --help
compare 'help, isolation' pg_isolation_regress -h
compare version pg_regress -V
compare 'wrong option' pg_regress --nonsense
compare 'missing argument' pg_regress --port
compare 'config-auth' pg_regress --config-auth=x
compare 'no database' pg_regress $r --dbname= good
compare good pg_regress $r good
compare 'relative directories' pg_regress --bindir=$ref --host=127.0.0.1 --port=$port good other
compare 'no such input' pg_regress $r nosuch
compare 'wrong result' pg_regress $r wrong good
compare 'long differences' pg_regress $r long wrong
compare 'killed and failing psql' pg_regress $r killed stop quit
compare environment pg_regress $r env
compare 'options for environment' pg_regress $r --encoding=LATIN1 --no-locale --create-role=regress_a,regress_b \
    --create-role=regress_c --load-extension=plpgsql --dbname=regression_1,regression_2 env
compare 'use existing' pg_regress $r --use-existing --dbname=regression_2 good env
compare 'missing database' pg_regress $r --use-existing --dbname=nosuch good
compare 'roles again' pg_regress $r --create-role=regress_a env
compare 'output directory made' pg_regress $r --outputdir={}/new good wrong
compare 'output directory not made' pg_regress $r --outputdir={}/new/one good
compare 'expected directory' pg_regress $r --expecteddir={}/exp good wrong
prepare='mkdir -p exp/expected; echo > exp/expected/good.out'
compare 'expected directory with a file' pg_regress $r --expecteddir={}/exp good wrong
prepare=
settings='PG_REGRESS_DIFF_OPTS=-u' ; compare 'options for diff' pg_regress $r wrong
settings=
compare 'launcher' pg_regress $r --launcher='env PGAPPNAME=launched' env
compare 'no such program' pg_regress $r --bindir=/nosuch good
compare 'no such program for tests' pg_regress $r --use-existing --bindir=/nosuch good
compare 'no server' pg_regress --bindir=$ref --host=127.0.0.1 --port=1 --inputdir={} --outputdir={} good
sorted=1
compare schedule pg_regress $r --schedule={}/schedule --schedule={}/schedule other
compare 'parallel failures' pg_regress $r --schedule={}/bad_schedule
compare 'limited connections' pg_regress $r --max-connections=2 --schedule={}/schedule
sorted=
compare 'one connection' pg_regress $r --max-connections=1 --schedule={}/schedule
compare 'too many concurrent tests' pg_regress $r --max-concurrent-tests=2 --schedule={}/schedule
compare 'too many tests' pg_regress $r --schedule={}/many
compare 'schedule syntax 1' pg_regress $r --schedule={}/syntax1
compare 'schedule syntax 2' pg_regress $r --schedule={}/syntax2
compare 'no schedule' pg_regress $r --schedule={}/nosuch
prepare='printf "good:out:.*-linux-gnu=wrong.out\nother:out:sparc.*=x.out\nother:out:x86_64-.*=good.out  \n" > resultmap'
compare resultmap pg_regress $r good other
prepare='echo "good:out" > resultmap'
compare 'bad resultmap' pg_regress $r good
prepare='mkdir data'
settings="PATH=$ref:$PATH"
compare 'temporary instance' pg_regress --bindir=$ref --temp-instance={}/data --inputdir={} --outputdir={} good env
prepare='printf "work_mem = 5MB\n" > more'
compare 'temporary instance that stays' pg_regress --bindir=$ref --temp-instance=data --port=$((port + 1)) \
    --temp-config=more --no-locale --encoding=UTF8 --create-role=regress_a --dbname=contrib_regression env
compare 'port in use' pg_regress --bindir=$ref --temp-instance={}/data --host=127.0.0.1 --port=$port good
prepare='printf "nonsense = 5MB\n" > more'
compare 'server that does not start' pg_regress --bindir=$ref --temp-instance={}/data --temp-config={}/more good
compare 'no extra configuration' pg_regress --bindir=$ref --temp-instance={}/data --temp-config={}/nosuch good
settings="PG_TEST_INITDB_EXTRA_OPTS=--nonsense"
compare 'initdb fails' pg_regress --bindir=$ref --temp-instance={}/data good
prepare= settings="INITDB_TEMPLATE=$tmp/nosuch"
compare 'no template' pg_regress --bindir=$ref --temp-instance={}/data good
settings=

# ---- isolationtester
i="host=127.0.0.1 port=$port dbname=postgres"
spec() { stdin=$tmp/spec; printf "$2" > "$stdin"; compare "$1" isolationtester "$i"; stdin=; }
compare 'tester version' isolationtester -V
compare 'tester option' isolationtester -x
stdin=/dev/null compare 'no specification' isolationtester
one='session a step a1 { SELECT 1; }'
spec 'no permutation' 'session a step a1 { SELECT 1; } step a2 { SELECT 2; }\nsession "b""c" step b1 {SELECT 3}\n'
spec 'setup and teardown' 'setup { CREATE TABLE it (a int); } setup { SELECT 5 AS five; }\nteardown { DROP TABLE it; }
session s setup { SELECT 6; } step s1 { \n INSERT INTO it VALUES (1), (-12);\nTABLE it;  } teardown { SELECT 7; }'
spec 'failing setup' "setup { SELECT 1/0; } $one"
spec 'failing session setup' 'session a setup { SELECT 1/0; } step a1 { SELECT 1; }'
spec 'failing teardown' 'teardown { SELECT 1/0; } session a step a1 { SELECT 1; } teardown { SELECT 2/0; }'
spec 'duplicate step' "$one session b step a1 { SELECT 1; }"
spec 'undefined step' "$one permutation a1 b1"
spec 'unused step' "$one session b step b1 { SELECT 1; } step b2 {} permutation a1 # comment\n b1"
spec 'undefined blocker' "$one session b step b1 { SELECT 1; } permutation a1 (b1)"
spec 'blocker in its own session' "session a step a1 { SELECT 1; } step a2 {} permutation a1 (a2) a2"
spec 'blockers' "$one step a2 {SELECT 2;} session b step b1 { SELECT 3; } step b2 {SELECT 4;}
permutation a1(*) b1 a2 b2 permutation a1 (b1, *) b1 permutation a1 (b2) b1 b2"
spec 'notices' "session a step a1 { SELECT 1; } session b step b1 { DO \$\$ BEGIN RAISE NOTICE 'x'; END \$\$; }
step b2 { DO \$\$ BEGIN RAISE WARNING 'y %%', 3; END \$\$; } permutation a1 (b1 notices 1) b1 permutation a1 (b1 notices 2, *) b1 b2"
spec 'notify' 'session a step a1 { LISTEN x; LISTEN y; } step a2 { SELECT 1; } step a3 { NOTIFY x; }
session b step b1 { NOTIFY x, $$some text$$; } step b2 { NOTIFY y; } permutation a1 b1 a2 b2 a3'
spec 'values' "session a step a1 { SELECT 1 AS n, 'x' AS t, NULL AS z, -1.5e3::float8 AS f, 'E1' AS e, '' AS nothing,
'1-' AS m, 'äö' AS u, 12345 AS \"äöüß\"; } step a2 { SELECT; } step a3 { SELECT 1 WHERE false; } step a4 {}
step a5 { SHOW work_mem; } step a6 { SELECT 1 AS a; SELECT 2 AS b; } step a7 { SELECT nosuch; }"
spec 'lock wait' "setup { CREATE TABLE it (a int); INSERT INTO it VALUES (1); } teardown { DROP TABLE it; }
session a step a1 { BEGIN; UPDATE it SET a = 2; } step a2 { COMMIT; }
session b step b1 { UPDATE it SET a = a + 10; } step b2 { TABLE it; }
permutation a1 b1 a2 b2 permutation b1 b2 a1 a2"
settings='PG_TEST_TIMEOUT_DEFAULT=1'
spec 'deadlock of steps' "setup { CREATE TABLE it2 (a int); INSERT INTO it2 VALUES (1); }
session a step a1 { BEGIN; UPDATE it2 SET a = 2; } teardown { ROLLBACK; } session b step b1 { UPDATE it2 SET a = a + 10; }
teardown { DROP TABLE it2; } permutation a1 b1"
spec 'canceled step' "session a step a1 { SELECT pg_sleep(60); } step a2 { SELECT 1; }"
settings=
for text in 'session' 'session a' 'permutation a' "$one x" "$one session" 'setup { a' 'setup {\n\n a } }' "$one permutation" \
    '\n\n%%' 'session "a' 'session "a\n"' 'session a step b { } step' "$one permutation a1 (" "$one permutation a1 (a1 notices)" \
    "$one permutation a1 (a1 notices x)" "$one permutation a1 (a1,)" "$one permutation a1 ()" 'setup x' "teardown {} teardown {}" \
    "$one setup {}" 'session step step a1 {}' '\xc3\xa4' 'session 12'; do
    spec "syntax: $text" "$text"
done
compare 'no server' isolationtester 'host=127.0.0.1 port=1' < /dev/null
stdin=$tmp/spec; printf "$one" > "$stdin"
compare 'no server for sessions' isolationtester 'host=127.0.0.1 port=1'
stdin=
# ---- upstream's isolation tests, one at a time
rm -rf "$in"; mkdir -p "$in"; cp -R "$src/test/isolation/specs" "$src/test/isolation/expected" "$in"
q="--bindir=$ref --host=127.0.0.1 --port=$port --user=postgres --inputdir={} --outputdir={}"
[ -n "$SPECS" ] || SPECS=$(sed -n 's/^test: //p' "$src/test/isolation/isolation_schedule" | tr '\n' ' ')
for t in $SPECS; do
    cases=$((cases + 1))
    dir=$tmp/work/loup; rm -rf "$tmp/work"; mkdir -p "$dir"; cp -R "$in/." "$dir"
    if "$loup/pg_isolation_regress" ${q//\{\}/$dir} "$t" > "$tmp/o" 2>&1; then echo "same    $cases isolation $t"; else
        echo "DIFFERS $cases isolation $t"; bad=$((bad + 1)); head -${LINES_SHOWN:-15} "$tmp/o"; fi
done
echo "$cases cases, $bad differ"
[ "$bad" = 0 ]
