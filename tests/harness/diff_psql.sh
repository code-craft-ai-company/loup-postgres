#!/usr/bin/env bash
# Run each line of a case file as one psql -c command (VERBOSITY=verbose) against a private reference 19.0
# cluster and the Loup server, and diff the outputs. Exit 0 when identical.
# Lines between "@begin" and "@end" form one script fed to psql on stdin (psql -f -): for meta-commands mixed
# with SQL (\bind, \parse, pipelines) and for several commands in one session.
# A line with several statements whose later ones raise NOTICE/INFO is not deterministic: psql (15+) fetches the
# next result before printing the current one, so a notice can come out before the previous command's tag
# depending on server timing. Put such cases in an @begin/@end block (one statement at a time).
#   tests/harness/diff_psql.sh tests/compat/wire/syntax-errors.cases
set -euo pipefail
cd "$(dirname "$0")/../.."
. tools/env.sh
cases="${1:?case file}"
R=third_party/pg-ref/bin
work="${DIFF_PSQL_WORK:-$LOUP_PG_SCRATCH/diff_psql}"; mkdir -p "$work"
data="$work/ref-data"; refport="${DIFF_PSQL_REFPORT:-55091}"; loupport="${DIFF_PSQL_LOUPPORT:-54337}"
# The Loup server starts empty every run, so the reference must too: initdb a template once and start each run
# on a fresh copy of it (a kept cluster carried one corpus's tables into the next, wave 13b).
template="$work/ref-template"
if [ ! -f "$template/PG_VERSION" ]; then
    rm -rf "$template"
    "$R/initdb" -D "$template" --no-locale -E UTF8 -A trust >/dev/null
    printf "listen_addresses='127.0.0.1'\nport=%s\nunix_socket_directories=''\n" "$refport" >> "$template/postgresql.conf"
fi
"$R/pg_ctl" -D "$data" -w stop >/dev/null 2>&1 || true
rm -rf "$data"; cp -a "$template" "$data"
# the trap first: a Loup server that fails to start must not leave the reference cluster running
trap 'tests/harness/loup_server.sh stop "$loupport" >/dev/null 2>&1; "$R/pg_ctl" -D "$data" -w stop >/dev/null 2>&1 || true' EXIT
"$R/pg_ctl" -D "$data" -o "-p $refport" -l "$work/ref.log" -w start >/dev/null
tests/harness/loup_server.sh start "$loupport" >/dev/null
run() {
    local block="" inblock=0
    while IFS= read -r q || [ -n "$q" ]; do
        if [ "$inblock" = 1 ]; then
            if [ "$q" = "@end" ]; then
                inblock=0
                printf '%s' "$block" | "$R/psql" -X -h 127.0.0.1 -p "$1" -d postgres -v VERBOSITY=verbose -f - 2>&1 || true
                block=""
            else
                echo "-- $q"
                block+="$q"$'\n'
            fi
            continue
        fi
        case "$q" in ''|'#'*) continue ;; '@begin') inblock=1; continue ;; esac
        echo "-- $q"
        "$R/psql" -X -h 127.0.0.1 -p "$1" -d postgres -v VERBOSITY=verbose -c "$q" 2>&1 || true
    done < "$cases"
}
run "$refport" > "$work/ref.out"
run "$loupport" > "$work/loup.out"
if diff -u "$work/ref.out" "$work/loup.out"; then echo "diff_psql: identical ($(grep -c '^-- ' "$work/ref.out") cases)"; else exit 1; fi
