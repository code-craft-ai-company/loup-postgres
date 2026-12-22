#!/bin/bash
# Upstream's pg_dump, pg_dumpall and pg_restore and ours, with the same options against the same server: output,
# messages, exit status, archives and restored databases must agree.
# Usage: tests/native/pg_dump.sh REFERENCE_BIN_DIR [OUR_BIN_DIR] [PART...]
#   PART: dump formats restore restoredb dumpall (all of them without one). The server is an upstream one that PGHOST,
#   PGPORT and PGUSER (a superuser) name; its database "regression" is the one that the regression tests leave.
#   The part restoredb creates and drops the databases pgdump_r and pgdump_l. WORK=DIR keeps the outputs there.
ref=$(cd "$1" && pwd) || exit 1; ours=$(cd "${2:-$(dirname "$0")/../../build}" && pwd) || exit 1; shift; shift
parts=" ${*:-dump formats restore restoredb dumpall} "
if [ -n "$WORK" ]; then mkdir -p "$WORK"; work=$WORK; else work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; fi
cd "$work" || exit 1
export PATH="$ref:$PATH" LC_ALL=C
cases=0; bad=0; K=--restrict-key=abc

# The programs name themselves by their path; the times in verbose output differ
clean() { sed -i "s,$ref/,,g; s,$ours/,,g; s/^\(-- \(Started\|Completed\) on\) .*/\1/" "$@"; }

# CASE PROGRAM ARGUMENT...: both programs with the same arguments
one() {
    local n=$1 p=$2 a b; shift 2; cases=$((cases + 1))
    timeout 600 "$ref/$p" "$@" > "$n.r" 2> "$n.re"; a=$?
    timeout 600 "$ours/$p" "$@" > "$n.l" 2> "$n.le"; b=$?
    clean "$n.r" "$n.re" "$n.l" "$n.le"
    verdict "$n" "$a" "$b" "$n.r" "$n.l" "$n.re" "$n.le"
}

# CASE STATUS STATUS FILE FILE...: tells which of the pairs differ
verdict() {
    local n=$1 d=""; [ "$2" = "$3" ] || d=" exit $2/$3"; shift 3
    while [ $# -gt 0 ]; do cmp -s "$1" "$2" || [ ! -e "$1" -a ! -e "$2" ] || d="$d $1/$2"; shift 2; done
    [ -z "$d" ] || { bad=$((bad + 1)); echo "$n differs:$d"; }
}

# CASE ARGUMENT...: archives of both, read back by the reference's pg_restore
archive() {
    local n=$1 a b k; shift; cases=$((cases + 1)); rm -rf "$n.R" "$n.L"
    "$ref/pg_dump" "$@" -f "$n.R" 2> "$n.re"; a=$?
    "$ours/pg_dump" "$@" -f "$n.L" 2> "$n.le"; b=$?
    clean "$n.re" "$n.le"; sed -i 's,\.L,.R,g' "$n.le"
    for k in R L; do
        "$ref/pg_restore" $K -C --statistics --section=pre-data --section=data --section=post-data -f "$n.$k.sql" \
            "$n.$k" 2> "$n.$k.err"
        "$ref/pg_restore" -l "$n.$k" 2>&1 | grep -v 'Archive created' > "$n.$k.toc"
        [ -d "$n.$k" ] && ls "$n.$k" >> "$n.$k.toc"
    done
    verdict "$n" $a $b "$n.re" "$n.le" "$n.R.sql" "$n.L.sql" "$n.R.toc" "$n.L.toc"
}

# CASE ARGUMENT...: restores with both into an empty database and dumps the two
restored() {
    local n=$1 a b k; shift; cases=$((cases + 1))
    for k in r l; do
        PGOPTIONS="-c client_min_messages=error" "$ref/psql" -Xqd postgres -c "drop database if exists pgdump_$k" \
            -c "create database pgdump_$k template template0"
    done
    "$ref/pg_restore" -d pgdump_r "$@" > /dev/null 2> "$n.re"; a=$?
    "$ours/pg_restore" -d pgdump_l "$@" > /dev/null 2> "$n.le"; b=$?
    clean "$n.re" "$n.le"; sed -i 's/pgdump_l/pgdump_r/g' "$n.le"
    for k in r l; do "$ref/pg_dump" $K -f "$n.$k.sql" pgdump_$k; done
    # jobs finish in any order
    case " $* " in *" -j"*) for k in "$n.re" "$n.le"; do sort -o "$k" "$k"; done ;; esac
    verdict "$n" $a $b "$n.re" "$n.le" "$n.r.sql" "$n.l.sql"
}

# The archives that the parts restore and restoredb read
archives() {
    [ -e a.fc ] || "$ref/pg_dump" -Fc -f a.fc regression
    [ -e a.ft ] || "$ref/pg_dump" -Ft $K -f a.ft regression
    [ -e a.fd ] || "$ref/pg_dump" -Fd -f a.fd regression
    [ -e a0.fc ] || "$ref/pg_dump" -Fc -Z0 --statistics -f a0.fc regression
}

if [[ $parts == *" dump "* ]]; then
    one d_help pg_dump --help
    one d_ver pg_dump -V
    one d_s pg_dump $K -s regression
    one d_a pg_dump $K -a regression
    one d_full pg_dump $K regression
    one d_stat pg_dump $K --statistics-only regression
    one d_clean pg_dump $K -c --if-exists -C -s regression
    one d_ins pg_dump $K --inserts -t onek -t 'part*' regression
    one d_cins pg_dump $K --column-inserts --rows-per-insert=7 --on-conflict-do-nothing -t onek -t arrtest regression
    one d_bu pg_dump $K --binary-upgrade -s regression
    one d_bu2 pg_dump $K --binary-upgrade --statistics --sequence-data -C regression
    one d_ver2 pg_dump $K -v -t onek regression
    one d_n pg_dump $K -n public -N temp -x -O regression
    one d_T pg_dump $K -T 'onek*' -s --no-comments --no-policies --no-publications --no-subscriptions --no-security-labels --no-tablespaces --no-table-access-method --no-toast-compression regression
    one d_q pg_dump $K --quote-all-identifiers -s regression
    one d_dd pg_dump $K --disable-dollar-quoting --disable-triggers -a -t 'a*' -S joe regression
    one d_lvp pg_dump $K --load-via-partition-root --no-unlogged-table-data -a regression
    one d_sec1 pg_dump $K --section=pre-data regression
    one d_sec2 pg_dump $K --section=post-data --section=data --no-data regression
    one d_bad1 pg_dump -s -a regression
    one d_bad2 pg_dump -Fx regression
    one d_bad3 pg_dump --if-exists regression
    one d_bad4 pg_dump -t nonesuch regression
    one d_bad5 pg_dump nonesuchdb
    one d_bad6 pg_dump a b
    one d_bad7 pg_dump --foo
    one d_bad8 pg_dump -j 2 regression
    one d_bad9 pg_dump -t a.b.c.d regression
    one d_bad10 pg_dump -Z foo regression
    one d_bad11 pg_dump -Z gzip:77 regression
    one d_bad12 pg_dump -Z lz4 regression
    one d_bad13 pg_dump -t 'nonesuch.x' --strict-names -n public regression
    one d_bad14 pg_dump -Fc $K regression
    one d_bad15 pg_dump -n nope regression
    one d_bad16 pg_dump -e nope regression
    printf 'include table onek*\nexclude table_data onek2\nexclude table onek_x\n' > f1
    one d_f1 pg_dump $K --filter=f1 regression
    printf 'include index x\n' > f2
    one d_f2 pg_dump $K --filter=f2 regression
    one d_role pg_dump $K --role=postgres -t onek regression
    one d_role2 pg_dump $K --role=nonesuch -t onek regression
    one d_enc pg_dump $K -E LATIN1 -t onek regression
    one d_enc2 pg_dump $K -E XX -t onek regression
    one d_pg pg_dump $K postgres
    one d_t1 pg_dump $K -C template1
    one d_ext pg_dump $K -e plpgsql regression
    one d_ext2 pg_dump $K --exclude-extension=plpgsql -s regression
    one d_tc pg_dump $K --table-and-children=parted regression
    one d_ser pg_dump $K --serializable-deferrable -t onek regression
    one d_efd pg_dump $K --extra-float-digits=0 -t 'float*' regression
fi

if [[ $parts == *" formats "* ]]; then
    archive fc -Fc regression
    archive fc0 -Fc -Z0 --statistics regression
    archive fc9 -Fc -Z gzip:9 -v regression
    archive ft -Ft $K regression
    archive fts -Ft --statistics $K regression
    cmp <(tar xOf fts.R restore.sql) <(tar xOf fts.L restore.sql) || bad=$((bad + 1))
    archive ftz -Ft -Z1 regression
    archive fd -Fd regression
    archive fd0 -Fd -Z none regression
    archive fdi -Fd --inserts -t onek regression
    archive fj -Fd -j3 regression
    # A compressed script: only its text must agree
    cases=$((cases + 1))
    for b in "$ref" "$ours"; do "$b/pg_dump" -Z6 $K regression | gzip -dc | cksum; done | uniq | wc -l | grep -qx 1 ||
        { bad=$((bad + 1)); echo "compressed script differs"; }
fi

if [[ $parts == *" restore "* ]]; then
    archives
    printf 'onek\ninclude table onek\n' > f1
    printf '# c\ninclude table onek\n  exclude   schema  "a""b"\n\ninclude function  foo ( int , text )\n' > f2
    printf 'include database x\n' > f3
    printf 'include table "a\nb" # c\ninclude tables x\n' > f4
    one r_help pg_restore --help
    one r_ver pg_restore -V
    one r_lfc pg_restore -l a.fc
    one r_ltar pg_restore -l a.ft
    one r_ldir pg_restore -l a.fd
    one r_lv pg_restore -l -v a.fc
    one r_sfc pg_restore $K -f - a.fc
    one r_star pg_restore $K -f - a.ft
    one r_sdir pg_restore $K -f - a.fd
    one r_s0 pg_restore $K -f - a0.fc
    one r_clean pg_restore $K -c --if-exists -C -f - a.fc
    one r_bad pg_restore -f - -s -a a.fc
    one r_bad2 pg_restore --foo
    one r_bad3 pg_restore a.fc
    one r_bad4 pg_restore -f - /nope
    one r_t pg_restore $K -t onek -f - a.fc
    one r_sec pg_restore $K --section=pre-data -O -x -f - a.fc
    one r_f1 pg_restore --filter=f1 -f - a.fc
    one r_f2 pg_restore --filter=f2 $K -f - a.fc
    one r_f3 pg_restore --filter=f3 -f - a.fc
    one r_f4 pg_restore --filter=f4 -f - a.fc
    one r_f5 pg_restore --filter=nope -f - a.fc
    one r_sect pg_restore --section=foo -f - a.fc
    one r_j pg_restore -j x -f - a.fc
    one r_verb pg_restore -v $K -f - a.fc
    one r_i1 pg_restore $K -I onek_unique1 -T foo -P "f1(integer)" -f - a.fc
    one r_strict pg_restore --strict-names -t nonesuch -f - a.fc
    one r_da pg_restore $K -a --disable-triggers -S joe -f - a.ft
    one r_st pg_restore --statistics-only $K -f - a0.fc
    one r_args pg_restore -f - a b
    one r_n pg_restore $K -n public -N temp --no-comments --no-policies --no-publications --no-subscriptions --no-security-labels --no-tablespaces --no-table-access-method --use-set-session-authorization -f - a.fc
    one r_role pg_restore --role=x $K --transaction-size=10 -s -f - a.fc
    one r_badk pg_restore --restrict-key='a b' -f - a.fc
    grep -av '^;' r_lfc.r | shuf --random-source=<(yes) | head -300 > toc.l
    one r_L pg_restore $K -L toc.l -f - a.fc
fi

if [[ $parts == *" restoredb "* ]]; then
    archives
    restored db_fc a.fc
    restored db_ft a.ft
    restored db_fd a.fd
    restored db_v -v a.fc
    restored db_s -s a.fc
    restored db_one -1 a.fc
    restored db_e -e a.fc
    restored db_tx --transaction-size=50 a.fc
    restored db_x -O -x --no-comments a.fc
    restored db_cl -c --if-exists a.fc
    restored db_st --statistics a0.fc
    restored db_jd -j3 a.fd
    restored db_jc -j3 a.fc
    restored db_jcl -j2 -c --if-exists a.fd
    "$ref/psql" -Xqd postgres -c "drop database pgdump_r" -c "drop database pgdump_l"
    # -C: the database "pgdump x", made again from its archive
    "$ref/psql" -Xqd postgres -c 'create database "pgdump x"' -c 'alter database "pgdump x" set work_mem = 99'
    "$ref/psql" -Xqd "pgdump x" -c 'create table t as select generate_series(1, 9) g'
    "$ref/pg_dump" -Fc -f x.fc "pgdump x"
    for how in "" -j2 -v; do
        cases=$((cases + 1))
        for k in r l; do
            [ $k = r ] && b=$ref || b=$ours
            "$ref/psql" -Xqd postgres -c 'drop database "pgdump x"'
            "$b/pg_restore" $how -C -d postgres x.fc 2> x.$k.err; echo $? >> x.$k.err; clean x.$k.err
            "$ref/pg_dump" $K -C -f x.$k.sql "pgdump x"
        done
        verdict "restore -C $how" 0 0 x.r.err x.l.err x.r.sql x.l.sql
    done
    "$ref/psql" -Xqd postgres -c 'drop database "pgdump x"'
fi

if [[ $parts == *" dumpall "* ]]; then
    one a_help pg_dumpall --help
    one a_ver pg_dumpall -V
    one a_g pg_dumpall $K -g
    one a_r pg_dumpall $K -r
    one a_t pg_dumpall $K -t
    one a_s pg_dumpall $K -s
    one a_full pg_dumpall $K
    one a_c pg_dumpall $K -c --if-exists -s
    one a_bu pg_dumpall $K --binary-upgrade -s
    one a_x pg_dumpall $K -s -x --no-comments --no-role-passwords --exclude-database='reg*'
    one a_v pg_dumpall $K -v -g
    one a_b1 pg_dumpall -g -r
    one a_b2 pg_dumpall -c -a
    one a_b3 pg_dumpall --if-exists
    one a_b4 pg_dumpall x
    one a_b5 pg_dumpall --exclude-database=x -g
    one a_b6 pg_dumpall --exclude-database=a.b
    one a_b7 pg_dumpall -l nope
    one a_b8 pg_dumpall --restrict-key='a b'
    one a_b9 pg_dumpall -r -t
    one a_b10 pg_dumpall --role=nobody
    printf 'exclude database regression\n' > f1
    printf 'include database x\n' > f2
    printf 'exclude table x\n' > f3
    one a_f1 pg_dumpall $K --filter=f1
    one a_f2 pg_dumpall --filter=f2
    one a_f3 pg_dumpall --filter=f3
fi
echo "pg_dump: $cases cases, $bad differ"
[ $bad = 0 ]
