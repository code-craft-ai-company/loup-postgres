#!/bin/bash
# Compares oid2name and vacuumlo with upstream's: the same calls against the same (upstream) server, output and exit
# code, and the large objects that vacuumlo leaves. contrib_tools.sh PSQL UPSTREAM_DIR LOUP_DIR PORT, where the two
# directories hold the programs; the server's superuser is postgres. Creates and drops the database "lo t" and the
# role lou. Upstream's oid2name may crash on -t with -o and -f (it reserves too little memory): "mix" differs then.
psql="$1 -X -q"; declare -A dir=([u]=$(realpath "$2") [l]=$(realpath "$3"))
export PGHOST=127.0.0.1 PGPORT=$4 PGUSER=postgres
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
$psql -d postgres -c 'drop database if exists "lo t"' -c 'create database "lo t"' 2>/dev/null
fill() {
    $psql -d "lo t" >/dev/null 2>&1 <<Q
drop table if exists "T b", "it's" cascade; create extension if not exists lo;
select lo_unlink(oid) from pg_largeobject_metadata;
create table "T b"(a int, "O x" oid, l lo); create table "it's"(naïve oid);
insert into "T b" select i, lo_create(100000+i), lo_create(200000+i) from generate_series(1,20) i;
insert into "it's" values (lo_create(300000)); select lo_create(400000+i) from generate_series(1,25) i;
$1
Q
}
# one LABEL SETUP_SQL TOOL ARGS...: without SETUP_SQL the objects stay as they are
one() {
    local label=$1 q=$2 t=$3; shift 3; n=$((n+1))
    for s in u l; do
        [ -n "$q" ] && fill "$q"
        { "${dir[$s]}/$t" "$@" </dev/null; echo "rc $?"; } 2>&1 | sed "s|${dir[$s]}/||g" >"$w/$s"
        [ -n "$q" ] && $psql -At -d "lo t" -c "select count(*), min(oid), max(oid) from pg_largeobject_metadata" >>"$w/$s"
    done
    diff "$w/u" "$w/l" >"$w/d" || { bad=$((bad+1)); echo "== $label"; head -8 "$w/d"; }
}
n=0; bad=0; fill "select 1;"
for t in oid2name vacuumlo; do for o in --help '-?' --version -V --bogus -Q "a b" "-q --help"; do one "$t $o" "" $t $o; done; done
o=oid2name
one plain "" $o; one q "" $o -q; one s "" $o -s; one sq "" $o -s -q; one d "" $o -d "lo t"; one di "" $o -d "lo t" -i -q
one dS "" $o -d "lo t" -S; one dSx "" $o -d "lo t" -S -i -x; one x "" $o -d "lo t" -x
one t "" $o -d "lo t" -t "it's"; one t2 "" $o -d "lo t" -t 'pg_cl%' -t "T b" -x; one oid "" $o -o 1259 -o 1249; one f "" $o -f 2619 -q
one mix "" $o -d "lo t" -t pg_class -o 1249 -f 2619; one badoid "" $o -o abc; one nodb "" $o -d nope; one H "" $o -H 127.0.0.1 -p 1
one port "" $o --port=55092 --username=postgres --dbname=postgres --indexes --quiet; one role "" $o -U nobody_x
v=vacuumlo
one none "" $v; one n "select 1;" $v -n "lo t"; one v "select 1;" $v -v "lo t"; one quiet "select 1;" $v "lo t"
one l5 "select 1;" $v -v -l 5 "lo t"; one l0 "select 1;" $v -v -l 0 "lo t"; one neg "" $v -l -3 "lo t"; one badp "" $v -p 0 x; one badp2 "" $v -p abc x
one two "select 1;" $v -v nope "lo t"; one refused "select 1;" $v -p 1 "lo t" postgres
one own "create role lou login; grant select on \"T b\", \"it's\" to lou;" $v -v -U lou "lo t"
one own2 "select 1;" $v -v -l 3 -U lou "lo t"; one noread "revoke all on \"it's\" from lou;" $v -U lou "lo t"
$psql -d postgres -c 'drop database "lo t"' -c "drop role lou"
echo "$n cases, $bad differ"
