#!/bin/bash
# Compares this project's pg_upgrade with the one of a PostgreSQL 19.0 installation.
#
#   tests/native/pg_upgrade.sh REFERENCE_BINDIR LOUP_BINDIR
#
# Every case runs both programs on copies of the same two clusters, which are of the reference installation, and
# compares what they print, the lists that they write, their exit code and, after an upgrade, the files that the new
# cluster got. LOUP_BINDIR must hold pg_upgrade. Not as root. The state of old versions is imitated by wrappers of
# pg_ctl and pg_controldata in the binary directory that is given for the old cluster.
set -u
ref=$1
mine=$2/pg_upgrade
work=$(mktemp -d "${TMPDIR:-/tmp}/pg_upgrade.XXXXXX")
trap 'rm -rf "$work"' EXIT
export LC_ALL=C TZ=UTC PGCLIENTENCODING=UTF8
unset PGHOST PGPORT PGUSER PGDATABASE PGOPTIONS PGDATA
total=0
differ=0
port=$((40000 + $$ % 9000))

mkdir "$work/s"
"$ref/initdb" -D "$work/old0" -N -U postgres -A trust --wal-segsize=1 > /dev/null || exit 1
"$ref/initdb" -D "$work/new0" -N -U postgres -A trust --wal-segsize=1 > /dev/null || exit 1

# sql DIR DATABASE SQL...: runs statements in a cluster that is not running.
sql() {
    local dir=$1 db=$2
    shift 2
    "$ref/pg_ctl" -w -D "$dir" -l "$work/sql.log" \
        -o "-p $port -k $work/s -c listen_addresses='' -c max_prepared_transactions=5 -c wal_level=logical" start > /dev/null
    local commands=()
    for q in "$@"; do commands+=(-c "$q"); done
    "$ref/psql" -X -q -v ON_ERROR_STOP=1 -h "$work/s" -p $port -U postgres -d "$db" "${commands[@]}" > /dev/null || {
        "$ref/pg_ctl" -w -D "$dir" stop > /dev/null
        exit 1
    }
    "$ref/pg_ctl" -w -D "$dir" stop > /dev/null
}

sql "$work/old0" postgres "CREATE DATABASE d1" "CREATE DATABASE \"d \$'2\"" "CREATE ROLE r1" \
    "CREATE TABLE t (a int PRIMARY KEY, b text)" \
    "INSERT INTO t SELECT i, repeat(md5(i::text), 200) FROM generate_series(1, 300) i" \
    "CREATE MATERIALIZED VIEW m AS SELECT a FROM t" "CREATE SEQUENCE s" "SELECT nextval('s')" \
    "VACUUM ANALYZE t"
cp -a "$work/new0" "$work/empty0"

# What differs between any two runs
plain() {
    sed -E -e "s#$work#WORK#g" -e 's#[0-9]{8}T[0-9]{6}\.[0-9]{3}#STAMP#g' -e 's/WORK\/(ref|loup)\//WORK\/RUN\//g' \
        -e "s#$ref#BIN#g" -e "s#${mine%/*}#BIN#g" \
        -e 's/^20[0-9-]+ [0-9:.]+ GMT \[[0-9]+\]/TIME/' -e 's/run on .*/run on DATE/' | sed -E 's/^.*\r//; s/ +$//'
}

files() {
    (cd "$1" && find . -type f \( -path './pg_multixact/*' -o -path './pg_xact/*' -o -path './base/*' \) \
        ! -name 'pg_internal.init' ! -name '*_fsm' -size +0 | sed -E 's#^(.*)$#\1#' | sort)
}

# run WHO PROGRAM ARGS...: one of the two, in its own directory with its own clusters.
run() {
    local who=$1 prog=$2 dir=$work/$1
    shift 2
    rm -rf "$dir"
    mkdir "$dir"
    cp -a "$old" "$dir/old"
    cp -a "$new" "$dir/new"
    cp -a "$bin" "$dir/bin"
    (
        cd "$dir" && eval "$prepare"
        export PGPORTOLD=$port PGPORTNEW=$((port + 1))
        eval "set -- $args"
        exec "$prog" "$@"
    ) > "$dir/out" 2> "$dir/err" < /dev/null
    echo "rc $?" >> "$dir/out"
    for f in "$dir"/new/pg_upgrade_output.d/*/*.txt "$dir"/new/pg_upgrade_output.d/*/log/pg_upgrade_internal.log \
        "$dir"/*.sql "$dir"/*.sh; do
        [ -f "$f" ] && { echo "== $f"; cat "$f"; } >> "$dir/out"
    done
    if [ -n "$compare_files" ]; then
        files "$dir/new" >> "$dir/out"
        (cd "$dir/new" && cksum pg_multixact/*/* pg_xact/*) >> "$dir/out"
        "$ref/pg_controldata" "$dir/new" | grep -v 'last modified\|system identifier\|Time of\|heckpoint.*location\|REDO' \
            >> "$dir/out"
    fi
    plain < "$dir/out" > "$work/$who.out"
    plain < "$dir/err" > "$work/$who.err"
}

both='-b "$PWD/bin" -B "'$ref'" -d "$PWD/old" -D "$PWD/new" -s "'$work'/s" -N -U postgres'
# The settings of a case
reset() {
    old=$work/old0
    new=$work/new0
    bin=$work/bin0
    prepare=:
    compare_files=
}

try() {
    total=$((total + 1))
    args=$2
    run ref "$ref/pg_upgrade"
    run loup "$mine"
    if ! cmp -s "$work/ref.out" "$work/loup.out" || ! cmp -s "$work/ref.err" "$work/loup.err"; then
        differ=$((differ + 1))
        echo "=== $1"
        diff "$work/ref.out" "$work/loup.out" | head -40
        diff "$work/ref.err" "$work/loup.err" | head -20
    fi
    [ -n "${KEEP:-}" ] && { mkdir -p "$KEEP"; cp "$work/ref.out" "$KEEP/$total.ref"; cp "$work/loup.out" "$KEEP/$total.loup"; }
}

mkdir "$work/bin0"
for f in "$ref"/*; do ln -s "$f" "$work/bin0/"; done

# ---------------------------------------------------------------- Options and directories
reset
try help --help
try version -V
for a in -x --nosuch '--jobs' '-p 0' '-P x' '--set-char-signedness=maybe' '--sync-method=x' 'a b' '-v' '' '-b /x' \
    '-b /x -d /y' '-b /x -d /y -D /z' '-b /x -d "$PWD/old" -D "$PWD/new"' "-b $ref -B $ref -d /nosuch -D \$PWD/new" \
    "-b $ref -B $ref -d \$PWD/old -D \$PWD/bin" "-b $ref -B \$PWD -d \$PWD/old -D \$PWD/new" \
    "-b $ref -B $ref -d \$PWD/bin -D \$PWD/new"; do
    try "options $a" "$a"
done
prepare='rm -r old/pg_twophase'
try 'no pg_twophase' "$both"
prepare='rm bin/pg_ctl'
try 'no pg_ctl' "$both"
prepare='rm bin/pg_controldata; mkdir bin/pg_controldata'
try 'a directory for a program' "$both"
prepare='rm bin/pg_resetwal; echo x > bin/pg_resetwal'
try 'a program that is none' "$both"
prepare='chmod +x bin; rm bin/pg_resetwal; printf "#!/bin/sh\nexit 1\n" > bin/pg_resetwal; chmod +x bin/pg_resetwal'
try 'a program that fails' "$both"
prepare='mkdir n; for f in '$ref'/*; do ln -s $f n/; done; rm n/psql; printf "#!/bin/sh\necho psql 18\n" > n/psql; chmod +x n/psql'
try 'a program of another version' "${both/\"$ref\"/\"\$PWD/n\"}"
prepare='echo 18 > old/PG_VERSION'
try 'data and programs differ' "$both"
prepare='export PGHOST=example.com'
try 'PGHOST' "$both"
prepare='mkdir conf; mv old/*.conf conf/; echo "data_directory = '"'\$PWD/old'"'" >> conf/postgresql.conf'
try 'configuration directory' "${both/\/old\"/\/conf\"} -c"
prepare='rm old/global/pg_control'
try 'no control file' "$both -c"

# ---------------------------------------------------------------- Whole upgrades
reset
compare_files=1
try 'check' "$both -c"
try 'check verbosely' "$both -c -v"
try 'copy' "$both"
for o in --link --copy-file-range --swap --clone '-j 3' '-j 3 --swap' '--no-statistics' '--retain' \
    '--set-char-signedness=unsigned'; do
    try "upgrade $o" "$both $o"
done
try 'verbose upgrade' "$both -v"
prepare='chmod 750 new; chmod g+rx new/*; '
try 'group access' "$both"
prepare='mv new old/new'
try 'new inside old' "${both/PWD\/new/PWD\/old\/new}"
prepare='mkdir old/ts; '$ref'/pg_ctl -w -D old -l l -o "-p '$port' -k '$work'/s" start >/dev/null
    '$ref'/psql -qX -h '$work'/s -p '$port' -U postgres -c "CREATE TABLESPACE ts LOCATION '"'\$PWD/old/ts'"'" postgres
    '$ref'/pg_ctl -w -D old stop > /dev/null'
try 'a tablespace inside, of the same version' "$both"

# ---------------------------------------------------------------- What a cluster must not have
cp -a "$work/old0" "$work/old1"
sql "$work/old1" postgres "ALTER DATABASE d1 ALLOW_CONNECTIONS false"
old=$work/old1
prepare=:
compare_files=
try 'closed database' "$both -c"
cp -a "$work/old0" "$work/old2"
cp "$ref/../lib/plpgsql.so" "$work/gone.so"
sql "$work/old2" d1 "CREATE TABLE tr (a regclass, b regprocedure[], c int)" \
    "CREATE TYPE ct AS (x regoper)" "CREATE DOMAIN dm AS ct" \
    "CREATE TABLE td (a dm[])"
cp -a "$work/old0" "$work/old7"
sql "$work/old7" d1 "CREATE OPERATOR CLASS gist_inet_ops FOR TYPE inet USING gist AS OPERATOR 3 &&,
        FUNCTION 1 inet_gist_consistent(internal, inet, int2, oid, internal), FUNCTION 2 inet_gist_union(internal, internal),
        FUNCTION 3 inet_gist_compress(internal), FUNCTION 5 inet_gist_penalty(internal, internal, internal),
        FUNCTION 6 inet_gist_picksplit(internal, internal), FUNCTION 7 inet_gist_same(inet, inet, internal)" \
    "CREATE TABLE ti (a inet)" "CREATE INDEX ON ti USING gist (a gist_inet_ops)" \
    "UPDATE pg_opclass SET opcdefault = true WHERE opcname = 'gist_inet_ops'" \
    "CREATE FUNCTION f() RETURNS language_handler LANGUAGE c AS '$work/gone', 'plpgsql_call_handler'"
rm "$work/gone.so"
old=$work/old2
try 'types' "$both -c"
old=$work/old7
try 'missing library' "$both -c"
cp -a "$work/old0" "$work/old3"
sql "$work/old3" d1 "SET allow_system_table_mods = on" "CREATE TABLE pa (a int NOT NULL)" \
    "CREATE TABLE ch () INHERITS (pa)" \
    "UPDATE pg_attribute SET attnotnull = false WHERE attrelid = 'ch'::regclass AND attname = 'a'" \
    "DELETE FROM pg_constraint WHERE conrelid = 'ch'::regclass"
old=$work/old3
fake() {
    # The old server says that it is version $1: its data and programs, not what it answers
    prepare='echo '$1' > old/PG_VERSION; rm bin/pg_ctl; cat > bin/pg_ctl <<EOF
#!/bin/bash
[ "\$1" = --version ] && { echo "pg_ctl (PostgreSQL) '$1.1'"; exit; }
[[ "\$*" = *" start"* ]] && echo 19 > $PWD/old/PG_VERSION
'$ref'/pg_ctl "\$@"
rc=\$?
[[ "\$*" = *" stop"* ]] && echo '$1' > $PWD/old/PG_VERSION
exit \$rc
EOF
rm bin/pg_resetwal; cat > bin/pg_resetwal <<EOF
#!/bin/bash
[[ "\$*" = *-n* ]] && echo 19 > $PWD/old/PG_VERSION
'$ref'/pg_resetwal "\$@" | sed "s/^Catalog version number: .*/Catalog version number: '${2:-202610061}'/"
rc=\${PIPESTATUS[0]}
[[ "\$*" = *-n* ]] && echo '$1' > $PWD/old/PG_VERSION
exit \$rc
EOF
chmod +x bin/pg_ctl bin/pg_resetwal'
}
fake 14
try 'not-null of children, 14' "$both -c"
old=$work/old7
try 'gist_inet_ops, 14' "$both -c"
fake 13
try 'gist_inet_ops, 13' "$both -c"
fake 11
try '11' "$both -c"
cp -a "$work/old0" "$work/old4"
sql "$work/old4" d1 "CREATE CONVERSION cv FOR 'LATIN1' TO 'UTF8' FROM iso8859_1_to_utf8"
old=$work/old4
fake 13
try 'conversions, 13' "$both -c"
sql "$work/old4" d1 "DROP CONVERSION cv"
# The query names functions that version 14 has with other types, so it fails, but with the same text in both
try 'polymorphics, 13' "$both -c"
fake 17
cp -a "$work/old0" "$work/old5"
sql "$work/old5" d1 "SET allow_system_table_mods = on" "CREATE ROLE r2" \
    "UPDATE pg_authid SET rolname = E'r\n2' WHERE rolname = 'r2'"
old=$work/old5
try 'names, 17' "$both -c"
cp -a "$work/old0" "$work/old6"
sql "$work/old6" d1 "SELECT pg_create_logical_replication_slot('sl', 'pgoutput')" "CREATE TABLE x(a int)" \
    "INSERT INTO x VALUES (1)"
old=$work/old6
prepare='echo "wal_level = logical" >> old/postgresql.conf'
try 'slot behind' "$both -c"

# ---------------------------------------------------------------- Multixacts of version 18
# The old cluster's counters say what multi.py wrote; pg_ctl puts its files into place when the server is down.
cat > "$work/multi.py" <<'EOF'
import os, random, struct, sys
out, first, count, offset, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
random.seed(seed)
offs, mem = {}, {}
m = first
def member(o, xid, st):
    pg = o // 1636
    page = mem.setdefault(pg, bytearray(8192))
    at = o % 1636 // 4 * 20
    page[at + o % 4] = st
    struct.pack_into('<I', page, at + 4 + 4 * (o % 4), xid)
def put(m, o):
    page = offs.setdefault(m // 2048, bytearray(8192))
    struct.pack_into('<I', page, m % 2048 * 4, o)
for i in range(count):
    if random.random() < 0.03 and i:
        put(m, 0)
    else:
        put(m, offset)
        n = random.randint(1, 7)
        upd = random.randrange(n) if random.random() < .5 else -1
        for k in range(n):
            if offset == 0:
                member(0, 0, 0)
                offset = 1
            member(offset, random.randint(3, 700), random.choice((4, 5)) if k == upd else random.randint(0, 3))
            offset = (offset + 1) & 0xffffffff
        if offset == 0:
            offset = 1
    m = (m + 1) & 0xffffffff or 1
put(m, 0)
for name, pages in (('offsets', offs), ('members', mem)):
    os.makedirs(f'{out}/{name}')
    for pg, data in pages.items():
        with open(f'{out}/{name}/%04X' % (pg // 32), 'ab') as f:
            pass
        with open(f'{out}/{name}/%04X' % (pg // 32), 'r+b') as f:
            f.seek(pg % 32 * 8192)
            f.write(data)
print(m, offset)
EOF
multixacts() {
    rm -rf "$work/mx" "$work/oldm"
    cp -a "$work/old0" "$work/oldm"
    read -r nm no < <(python3 -I "$work/multi.py" "$work/mx" "$1" "$2" "$3" "$4")
    "$ref/pg_resetwal" -f -m "$nm,$1" -O "$no" "$work/oldm" > /dev/null || exit 1
    # The server that pg_upgrade starts needs a page of its own format
    python3 -I - "$work/oldm" "$nm" "$no" <<'EOF'
import sys
d, m, o = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
for name, pg, w in (('offsets', m // 1024, 4), ('members', o // 1636, 15)):
    open(f'{d}/pg_multixact/{name}/%0{w}X' % (pg // 32), 'wb').write(bytes(8192 * 32))
EOF
    old=$work/oldm
    compare_files=1
    fake 14 "${5:-202506291}"
    prepare="$prepare"'
sed -i "/^exit/d" bin/pg_ctl
echo "if [[ \"\$*\" = *stop* ]]; then rm -r $PWD/old/pg_multixact; cp -a '$work'/mx $PWD/old/pg_multixact; fi; exit \$rc" >> bin/pg_ctl'
}
multixacts 1 5000 1 1
try 'multixacts from 1' "$both"
multixacts 70000 3000 100000 2
try 'an oldest multixact newer than the databases' "$both"
multixacts 4294966000 3000 4294960000 3
try 'multixacts at the wraparound' "$both"
multixacts 1 0 1 4
try 'no multixacts' "$both"
# Before 9.6 a visibility map had one bit for a page
multixacts 1 0 1 5 201512090
try 'visibility maps' "$both"

echo "$total cases, $differ differ"
[ $differ = 0 ]
