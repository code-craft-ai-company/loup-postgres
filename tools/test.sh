#!/usr/bin/env bash
# Unit tests.  tools/test.sh           all files, 4 at a time
#              tools/test.sh --quick   skip the large reference-derived files (generated_*, roundtrip_*, bki)
#              tools/test.sh <file|dir>...   just those
# JOBS=<n> overrides the parallelism (each run takes ~100-300 MB).
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/env.sh
ulimit -c 0
jobs="${JOBS:-4}"
if [ "${1:-}" = "--quick" ]; then
    mapfile -t files < <(find tests/unit -name '*_test.lpscr' ! -name 'generated_*' ! -name 'roundtrip_*' ! -name 'bki_test.lpscr' | sort)
    exec loup test --strict --jobs "$jobs" "${files[@]}"
fi
exec loup test --strict --jobs "$jobs" "${@:-tests/unit}"
