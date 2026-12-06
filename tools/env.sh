# Source this file: `. tools/env.sh`
# Puts the project's pinned Loup toolchain (Loup Lite 1.36.0, installed in ~/.loup with
# --no-modify-path so it never shadows another `loup` on this machine) first on PATH.
LOUP_PG_LOUP_VERSION="1.36.0"
LOUP_HOME="${LOUP_HOME:-$HOME/.loup}"
export PATH="$LOUP_HOME/bin:$PATH"
if ! loup --version 2>/dev/null | grep -q "^loup ${LOUP_PG_LOUP_VERSION} "; then
    echo "tools/env.sh: expected Loup ${LOUP_PG_LOUP_VERSION} in ${LOUP_HOME}; install with:" >&2
    echo "  sh loup-install.sh --version ${LOUP_PG_LOUP_VERSION} --no-modify-path   (from code-craft-ai-company/loup-releases)" >&2
fi
# Modules import each other by their path under source/ (e.g. `from common.pg_version import (...)`).
_LOUP_PG_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)"
export LOUPPATH="${_LOUP_PG_ROOT}/source${LOUPPATH:+:${LOUPPATH}}"
# Working space lives on /mnt/data, never on /tmp (a RAM-backed tmpfs on this machine): scratch files go in
# $LOUP_PG_SCRATCH/<task>/, and TMPDIR points there so compilers and tools keep their temporaries off tmpfs.
export LOUP_PG_SCRATCH="${LOUP_PG_SCRATCH:-/mnt/data/myron/scratch/loup-postgresql}"
mkdir -p "$LOUP_PG_SCRATCH/tmp"
export TMPDIR="$LOUP_PG_SCRATCH/tmp"
# One native build at a time across all agents and the lead (user decision 2026-12-06): tools/bin/loup wraps
# `loup build` in flock on $LOUP_PG_SCRATCH/native-build.lock. Scripts that call the real binary directly must use
# `flock "$LOUP_PG_SCRATCH/native-build.lock" <build command>` themselves.
export PATH="${_LOUP_PG_ROOT}/tools/bin:$PATH"
