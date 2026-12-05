#!/usr/bin/env bash
# Build the server binary into build/postgres with the pinned toolchain.
# Route: the self-hosted `loup build --runtime libos` (loup-llvm + the Loup libOS + loup-llbe, a static
# executable, no clang or libc). Stage0's `loup-bootstrap build` cannot lower net.tcp, and the C-companion
# route of `loup build` cannot lower runtime.entropy() (Loup 1.36.0).
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/env.sh
ulimit -c 0
mkdir -p build
loup build --runtime libos -o build/postgres "$@" 2>&1 | grep -v 'W_ANY_IN_AOT_MODE' || true
test -x build/postgres
