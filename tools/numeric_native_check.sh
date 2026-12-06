#!/usr/bin/env bash
# Build and run the native numeric/money check: every case of the differential corpus that
# tests/harness/tools/diff_types.py --numeric takes from the reference server (tests/native/numeric/main.loup,
# ~27,700 cases), including those too slow for the interpreted unit tests (numeric_big.sql's
# numeric(1000,800) arithmetic, sqrt, ln, log and power; exp/ln/log/power at high precision). The
# interpreted generated_numeric_*_test.lpscr files hold a sample of the same corpus.
#
#   tools/numeric_native_check.sh        # build into build/numeric_native_check/ (~1 min), run (seconds)
#
# Exit status 0 when every case matches; the failing cases are printed otherwise.
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/env.sh
ulimit -c 0
out=build/numeric_native_check
mkdir -p "$out"
cp tests/native/numeric/main.loup tests/native/numeric/numeric_native_check.lppkg "$out/"
# the build fingerprint does not cover the modules imported through LOUPPATH: always rebuild
rm -f "$out/numeric_native_check.loupbuild.fp"
(
    cd "$out"
    set +o pipefail
    loup build --runtime libos -o numeric_native_check 2>&1 | grep -v "W_ANY_IN_AOT_MODE"
    status=${PIPESTATUS[0]}
    set -o pipefail
    exit "$status"
)
time "$out/numeric_native_check"
