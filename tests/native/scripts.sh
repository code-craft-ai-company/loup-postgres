#!/bin/bash
# Compares createdb, dropdb, createuser, dropuser, clusterdb, vacuumdb, reindexdb and pg_isready with upstream's:
# output, messages and exit code of the same calls against one upstream server.
# Usage: tests/native/scripts.sh UPSTREAM_BINDIR BINDIR (PGHOST, PGPORT and PGUSER name the server; its databases
# scr1 and scr2 are dropped)
ref=$1; mine=$2; n=0; bad=0
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
sql() { "$ref/psql" -X -q -v ON_ERROR_STOP=1 "$@"; }
q() { sql -d postgres -Atc "$1"; }
clean() {
    q 'drop database if exists scr1' 2>/dev/null; q 'drop database if exists scr2' 2>/dev/null
    q 'drop database if exists "x ""y"' 2>/dev/null
    for r in scr_a scr_b scr_c '"scr ""d"'; do q "drop role if exists $r" 2>/dev/null; done
}
setup() {
    clean
    q 'create database scr1' && q 'create role scr_a' && q 'create role scr_b'
    sql -d scr1 <<'S'
create schema "s ""1"; create table t1(a int primary key, b text); insert into t1 select g, g from generate_series(1,2000) g;
create index t1_b on t1(b); create table "s ""1"."T 2"(a int primary key); create table p(a int) partition by list(a);
create table p1 partition of p for values in (1); insert into p values (1); cluster t1 using t1_pkey;
create materialized view mv as select * from t1; create index mv_i on mv(a); create view v as select 1 as x;
create statistics st on a, b from t1; create table child() inherits (t1);
S
}
one() { # DIR NAME ARGS...: runs a program, its answers in $w/out
    local d=$1 p=$2; shift 2
    (PATH=$d:$PATH; printf '%b' "$INPUT" | timeout 60 "$d/$p" "$@" 2> "$w/e" | head -c 100000 > "$w/o"; echo "rc ${PIPESTATUS[1]}" >> "$w/o")
    { cat "$w/o"; echo ---; cat "$w/e"; [ -z "$STATE" ] || q "$STATE"; } > "$w/$( [ "$d" = "$ref" ] && echo r || echo m)"
}
c() { # PROGRAM ARGS...: one comparison, each with a fresh start when $FRESH is set
    n=$((n + 1))
    [ -z "$FRESH" ] || setup; one "$ref" "$@"
    [ -z "$FRESH" ] || setup; one "$mine" "$@"
    sed -i "s#^$ref/##;s#^$mine/##;s/OID [0-9]*/OID N/;s/[0-9.]* s\b/T s/g;s/usage: [0-9]* hits, [0-9]* reads, [0-9]* dirt/usage: N dirt/" "$w/r" "$w/m"
    # Tables of the same size come in the order that the server happens to find them in
    if [ "$1" = vacuumdb ] && cmp -s <(sort "$w/r") <(sort "$w/m"); then return; fi
    if ! cmp -s "$w/r" "$w/m"; then bad=$((bad + 1)); echo "== $*"; diff "$w/r" "$w/m" | head -${LINES_MAX:-20}; fi
}
for p in createdb dropdb createuser dropuser clusterdb vacuumdb reindexdb pg_isready; do
    for a in --help '-?' --version -V --nonsense -Y; do c $p $a; done
    c $p a b c d; c $p -h
done
# --- pg_isready
c pg_isready; c pg_isready -q; c pg_isready -p 1; c pg_isready -d 'host=127.0.0.1 port=1'; c pg_isready -d 'a=b'
c pg_isready -d "postgresql://127.0.0.1:$PGPORT/nosuch"; c pg_isready -h /nosuch -p 1; c pg_isready -d 'hostaddr=127.0.0.1'
c pg_isready -t x; c pg_isready -h 'no such host'
# --- the ones that change something
FRESH=1
STATE="select datname, pg_get_userbyid(datdba), pg_encoding_to_char(encoding), datcollate, datctype, datlocprovider,
 datlocale, shobj_description(oid, 'pg_database') from pg_database where datname like 'scr%' or datname like 'x%' order by 1"
c createdb -e scr2; c createdb -e 'x "y' "it's a \\ comment"; c createdb -e scr1; c createdb -e -E nosuch scr2
c createdb -e -E utf8 -T template0 -O scr_a scr2; c createdb -e -S file_copy scr2; c createdb -e -S nosuch scr2
c createdb -e -l C -T template0 scr2; c createdb -e --lc-collate=C --lc-ctype=C -T template0 -D pg_default scr2
c createdb -e --locale-provider=builtin --builtin-locale=C.UTF-8 -T template0 -E UTF8 scr2
c createdb -e --locale-provider=icu --icu-locale=en --icu-rules="'" -T template0 scr2; c createdb -e --locale='a'\''b' scr2
c createdb -e --maintenance-db=nosuch scr2; c createdb -e --maintenance-db=scr1 scr2; c createdb -e postgres
PGDATABASE=scr2 c createdb -e; c createdb -U nosuch scr2; c createdb -w -h /nosuch scr2; c createdb ''
c dropdb -e scr1; c dropdb -e nosuch; c dropdb -e --if-exists nosuch; c dropdb; c dropdb -f -e scr1; c dropdb -e --maintenance-db=postgres postgres
INPUT='maybe\ny\n' c dropdb -i -e scr1; INPUT='n\n' c dropdb -i -e scr1; c dropdb --maintenance-db=scr1 scr1
STATE="select rolname, rolsuper, rolinherit, rolcreaterole, rolcreatedb, rolcanlogin, rolreplication, rolbypassrls,
 rolconnlimit, rolvaliduntil, rolpassword is null, array(select m.rolname || a.admin_option from pg_auth_members a join
 pg_roles m on m.oid = a.member where a.roleid = r.oid order by 1) from pg_authid r where rolname like 'scr%' order by 1"
c createuser -e scr_c; c createuser -e 'scr "d'; c createuser -e scr_a; c createuser -e -s scr_c; c createuser -e -SDR scr_c
c createuser -e -d -r -I -L -c 5 -v 2030-01-01 scr_c; c createuser -e -c -1 scr_c; c createuser -c x scr_c; c createuser -c -2 a
c createuser -e -c 99999999999 scr_c; c createuser -e -i -l --replication --bypassrls -E scr_c
c createuser -e --no-replication --no-bypassrls -a scr_a -a scr_b -m scr_a -g scr_b --role scr_a scr_c
c createuser -e -m scr_a -a scr_b -g scr_a scr_c; PGUSER=$PGUSER c createuser -e
INPUT='scr_c\ny\n' c createuser --interactive -e; INPUT='x\nn\ny\nn\n' c createuser --interactive -e scr_c
INPUT='pw\npw\n' c createuser -P scr_c; INPUT='pw\npx\n' c createuser -P scr_c; c createuser -e -v "x'y" scr_c
c dropuser -e scr_a; c dropuser -e nosuch; c dropuser -e --if-exists nosuch; c dropuser; INPUT='scr_a\ny\n' c dropuser -i -e
INPUT='n\n' c dropuser -i scr_a
# --- maintenance
FRESH=; STATE=; setup
for p in clusterdb vacuumdb reindexdb; do
    c $p -e scr1; c $p -e -v -t t1 scr1; c $p -e -t t1 -t 's "1' scr1; c $p -e -t '"s ""1"."T 2"' -d scr1; c $p -t nosuch scr1
    c $p -a -d scr1; c $p -a scr1; c $p nosuch; c $p -e -a; c $p -q -a; c $p -a --maintenance-db=nosuch; c $p -q scr1
    c $p -d scr1 x; c $p -e -d "dbname=scr1 application_name=x"; PGDATABASE=scr1 c $p; c $p -t v scr1; c $p -t 99999999 scr1
    c $p -a -e -t pg_class; c $p -e -t 'pg_class' -t t1 -t mv -t 'p' scr1
done
v="c vacuumdb -e"
$v -z scr1; $v -Z scr1; $v -f scr1; $v -F scr1; $v --analyze-in-stages scr1; $v -a --analyze-in-stages -t pg_class
$v -Z -t 't1(a, b)' scr1; $v -z -t 't1(a)' -t 'mv(b)' scr1; $v -t 't1(a)' scr1; $v -Z -t 't1(nosuch)' scr1; $v -t 't1(a' scr1
$v -j 3 scr1; $v -j 0 scr1; $v -j x scr1; $v -P 2 scr1; $v -P -1 scr1; $v -P 2 -Z scr1; $v -P 2 -f scr1; $v -n public scr1
$v -n 's "1' scr1; $v -n '"s ""1"' scr1; $v -N public scr1; $v -n public -N x scr1; $v -n public -t t1 scr1; $v -N a -t t1 scr1
$v --min-xid-age 1 scr1; $v --min-xid-age 2000000000 scr1; $v --min-mxid-age 1 scr1; $v --min-mxid-age 0 scr1
$v --disable-page-skipping scr1; $v --skip-locked scr1; $v --skip-locked -Z scr1; $v --no-index-cleanup scr1
$v --force-index-cleanup scr1; $v --no-index-cleanup --force-index-cleanup scr1; $v --no-truncate scr1
$v --no-process-toast scr1; $v --no-process-main scr1; $v --buffer-usage-limit 512kB scr1
$v --buffer-usage-limit "1'x\\" scr1; $v --buffer-usage-limit 1MB -f scr1; $v --buffer-usage-limit 1MB -f -z scr1
$v --missing-stats-only scr1; $v --missing-stats-only -Z scr1; $v --missing-stats-only --analyze-in-stages scr1
$v --missing-stats-only --analyze-in-stages -a; $v --dry-run scr1; $v --dry-run -q -j 2 scr1; $v --dry-run --analyze-in-stages scr1
$v -q --analyze-in-stages -Z scr1
for o in -f -F --disable-page-skipping --no-index-cleanup --force-index-cleanup --no-truncate --no-process-main \
    --no-process-toast; do $v -Z $o scr1; done
r="c reindexdb -e"
$r -s scr1; $r -i t1_b scr1; $r -i t1_b -i mv_i -i t1_pkey scr1; $r -S public scr1; $r -S public -t t1 -i mv_i -s scr1
$r -S nosuch scr1; $r -i nosuch scr1; $r --concurrently -t t1 scr1; $r --concurrently scr1; $r --tablespace pg_default -v -t t1 scr1
$r --tablespace nosuch -t t1 scr1; $r -j 2 -s scr1; $r -j 2 --concurrently -i t1_b scr1; $r -j 2 scr1; $r -j 2 -S public scr1
$r -j 2 -i t1_b -i mv_i -i t1_pkey scr1; $r -j 2 -t t1 -t mv scr1; $r -j 2 -S nosuch scr1; $r -j 9 -i nosuch scr1; $r -j 0 scr1
$r -j 2 -a -t pg_class; $r -a -s
clean
echo "$n cases, $bad differ"
[ $bad = 0 ]
