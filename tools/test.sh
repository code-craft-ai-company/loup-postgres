#!/usr/bin/env bash
# Unit tests.  tools/test.sh           all files, 4 at a time
#              tools/test.sh --quick   skip the large reference-derived files (generated_*, roundtrip_*, bki)
#              tools/test.sh <file|dir>...   just those (the full and --quick runs also run tools/lint/error_locations.py --check, import_cycles.py, multiline_strings.py and uninitialised_vars.py)
# JOBS=<n> overrides the parallelism (each run takes ~100-300 MB).
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/env.sh
ulimit -c 0
jobs="${JOBS:-4}"
# Whole-suite runs also check error LOCATIONs against upstream (no finding beyond tools/lint/error_locations.baseline).
if [ $# -eq 0 ] || [ "${1:-}" = "--quick" ]; then
    python3 -I tools/lint/error_locations.py --check || { echo "error_locations lint failed (see above)" >&2; exit 1; }
    python3 -I tools/lint/import_cycles.py || { echo "import cycle under source/ (see above)" >&2; exit 1; }
    python3 -I tools/lint/multiline_strings.py || { echo "string literal over several lines (see above)" >&2; exit 1; }
    python3 -I tools/lint/uninitialised_vars.py || { echo "variable without a value: leaks natively (see above)" >&2; exit 1; }
    python3 -I tools/lint/slice_enumerate.py || { echo "enumerate() of an untyped slice: no native build (see above)" >&2; exit 1; }
    python3 -I tools/lint/loaned_vars.py || { echo "a node variable that keeps what it was given (see above)" >&2; exit 1; }
    python3 -I tools/lint/default_arg_names.py || { echo "default arguments of a function whose name is taken twice: no native build (see above)" >&2; exit 1; }
    python3 -I tools/lint/finalizers.py || { echo "a method named finalize is the class's finalizer (see above)" >&2; exit 1; }
    python3 -I tools/lint/slot_lanes.py || { echo "a row lane used as a whole: replaced values are never freed (see above)" >&2; exit 1; }
    python3 -I tools/lint/edata_fields.py || { echo "an error's string field handed on through its struct: thrown errors are never freed (see above)" >&2; exit 1; }
    python3 -I tools/lint/double_imports.py || { echo "a name imported twice (see above; --fix takes them out)" >&2; exit 1; }
fi
if [ "${1:-}" = "--quick" ]; then
    mapfile -t files < <(find tests/unit -name '*_test.lpscr' ! -name 'generated_*' ! -name 'roundtrip_*' ! -name 'bki_test.lpscr' | sort)
    exec loup test --strict --jobs "$jobs" "${files[@]}"
fi
exec loup test --strict --jobs "$jobs" "${@:-tests/unit}"
