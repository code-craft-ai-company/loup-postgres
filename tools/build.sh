#!/usr/bin/env bash
# Build the server binary into build/postgres with the pinned toolchain.
# Route: the self-hosted `loup build --runtime libos` (loup-llvm + the Loup libOS + loup-llbe, a static
# executable, no clang or libc). Stage0's `loup-bootstrap build` cannot lower net.tcp, and the C-companion
# route of `loup build` cannot lower runtime.entropy() (Loup 1.36.0).
# `tools/build.sh --separate` builds in units and compiles only the changed ones again: for a quick look at a change.
# That server is half as fast (status/loup-asks/separate-builds-half-as-fast.md): never measure speed with it.
set -euo pipefail
cd "$(dirname "$0")/.."
. tools/env.sh
ulimit -c 0
mkdir -p build
set +o pipefail
loup build --runtime libos -o build/postgres "$@" 2>&1 | grep -v "W_ANY_IN_AOT_MODE"
status=${PIPESTATUS[0]}
set -o pipefail
# the server's cache of initdb's catalog (source/bin/initdb/initdb_cache.loup) belongs to the previous binary
[ "$status" = 0 ] && rm -f build/postgres.initdb-cache
# the message catalogs belong to the share directory that the server of a checkout uses (specs/nls.md)
for share in third_party/pg-ref/share ../../../third_party/pg-ref/share; do
    [ -d "$share/timezone" ] || continue
    [ -e "$share/locale/places-19.mo" ] || python3 -I tools/nls/build_mo.py
    break
done
# initdb is part of the server binary; pg_ctl and scripts expect a program of that name beside it
if [ "$status" = 0 ]; then
    printf '%s\n' '#!/bin/sh' 'exec "$(dirname "$(readlink -f "$0")")/postgres" --initdb "$@"' > build/initdb
    chmod +x build/initdb
fi
exit "$status"
