#!/bin/bash
# Connecting with upstream's libpq (through psql) and ours: options, hosts, passwords, authentication and their errors
# must agree. Usage: tests/native/libpq_connect.sh REFERENCE_BIN_DIR [OUR_BIN_DIR] [PORT]
# (built by tools/build_tools.sh libpq_connect; run it as a user that may start the reference server)
ref=$1; here=$(cd "$(dirname "$0")" && pwd); ours=$(cd "${2:-$here/../../build}" && pwd); port=${3:-55099}
work=$(mktemp -d)
trap '"$ref/pg_ctl" -D "$work/data" -m immediate stop > /dev/null 2>&1; rm -rf "$work"' EXIT
unset PGHOST PGPORT PGUSER PGDATABASE PGPASSWORD PGPASSFILE PGSERVICE
# the reference may have been built with SSL and GSSAPI, ours is not
export PGSSLMODE=disable PGGSSENCMODE=disable
"$ref/initdb" -N -A trust -U postgres -D "$work/data" > "$work/log" 2>&1 || { cat "$work/log"; exit 1; }
hba=$(cat "$work/data/pg_hba.conf")
{
    echo "host all scramu 127.0.0.1/32 scram-sha-256"
    echo "host all md5u 127.0.0.1/32 md5"
    echo "host all pwu 127.0.0.1/32 password"
    echo "host all rej 127.0.0.1/32 reject"
    echo "$hba"
} > "$work/data/pg_hba.conf"
"$ref/pg_ctl" -D "$work/data" -w -l "$work/log" -o "-p $port -k $work" start > /dev/null || { cat "$work/log"; exit 1; }
"$ref/psql" -h 127.0.0.1 -p "$port" -U postgres -d postgres -Xq 2> /dev/null <<C
create role scramu login password 'sé cret';
set password_encryption = md5;
create role md5u login password 'm5';
create role pwu login password 'plain';
create role rej login;
C
mkdir "$work/pass"
echo "127.0.0.1:$port:*:scramu:wrong" > "$work/pass/pass"
printf '127.0.0.1:%s:*:md5u:m5\n*:*:*:scramu:sé cret\n' "$port" > "$work/pass/good"
cp "$work/pass/good" "$work/pass/open"
chmod 600 "$work/pass/pass" "$work/pass/good"; chmod 644 "$work/pass/open"
same=0; bad=0
while IFS= read -r line; do
    c=${line//PORT/$port}; c=${c//PASSDIR/$work/pass}
    # psql tells an application name, which makes it try twice when a setting is unknown
    a=$(timeout 30 "$ref/psql" -w "$c" -XAtc '\echo :HOST|:PORT' 2>&1 < /dev/null)
    b=$(PGAPPNAME=psql timeout 30 "$ours/libpq_connect" "$c" 2>&1 < /dev/null)
    if [ "$a" = "$b" ]; then same=$((same + 1)); else
        bad=$((bad + 1)); printf 'DIFFERENT: %s\n< %s\n> %s\n' "$line" "$a" "$b"
    fi
done < "$here/libpq_connect/cases"
echo "$same identical, $bad different"
[ $bad -eq 0 ]
