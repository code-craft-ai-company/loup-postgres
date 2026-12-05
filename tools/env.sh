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
