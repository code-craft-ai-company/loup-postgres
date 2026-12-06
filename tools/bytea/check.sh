#!/usr/bin/env bash
# Native run of the bytea / bit / uuid / reg* differential corpus (tests/harness/tools/diff_bytea.py): builds
# tools/bytea/check on the libOS lane in a scratch copy (outside the repository, so no build output lands here, and
# always from scratch: `loup build` caches miss edits to modules imported through LOUPPATH,
# status/loup-asks/build-cache-external-imports.md) and runs it on the data files.
#
#   tools/bytea/check.sh                       every tests/unit/adt/data/bytea_*.txt
#   tools/bytea/check.sh --show=30 <files>     just those files, up to 30 mismatches shown per file
#   NOBUILD=1 tools/bytea/check.sh ...         reuse the last build
set -euo pipefail
cd "$(dirname "$0")/../.."
. tools/env.sh
ulimit -c 0
repo="$(pwd)"
work="$LOUP_PG_SCRATCH/bytea-check"
if [ -z "${NOBUILD:-}" ]; then
    rm -rf "$work"
    mkdir -p "$work"
    cp tools/bytea/check/check.lppkg tools/bytea/check/main.loup "$work/"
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
if [ ${#files[@]} -eq 0 ]; then
    files=(tests/unit/adt/data/bytea_*.txt)
fi
exec "$work/check" "${opts[@]}" "${files[@]}"
