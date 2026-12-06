#!/usr/bin/env bash
# Native run of the regex / LIKE corpora (roadmap E09.6): builds tools/regex/check on the libOS lane in a scratch
# copy (outside the repository, and always from scratch: `loup build` caches miss edits to modules imported through
# LOUPPATH, status/loup-asks/build-cache-external-imports.md) and runs it on the data files.
#
#   tools/regex/check.sh                        upstream's test_regex cases and the fmgr corpora (tests/unit/regex/data),
#                                               and the aggregate corpus (tests/unit/adt/data/aggregates.txt)
#   tools/regex/check.sh --show=30 <files>      just those files, up to 30 mismatches shown per file
#   tools/regex/check.sh --bench=literal,1000   one benchmark (tools/regex/bench.sh runs them all)
#   NOBUILD=1 tools/regex/check.sh ...          reuse the last build
set -euo pipefail
cd "$(dirname "$0")/../.."
. tools/env.sh
ulimit -c 0
repo="$(pwd)"
work="$LOUP_PG_SCRATCH/regex-check"
if [ -z "${NOBUILD:-}" ]; then
    rm -rf "$work"
    mkdir -p "$work"
    cp tools/regex/check/check.lppkg tools/regex/check/main.loup "$work/"
    (cd "$work" && LOUPPATH="$repo/source" loup build --runtime libos -o check)
fi
files=()
opts=()
for a in "$@"; do
    case "$a" in
        --*) opts+=("$a") ;;
        *) files+=("$a") ;;
    esac
done
if [ ${#files[@]} -eq 0 ] && [[ "${opts[*]:-}" != *--bench* ]]; then
    files=(tests/unit/regex/data/*.txt tests/unit/adt/data/aggregates.txt)
fi
exec "$work/check" "${opts[@]}" "${files[@]}"
