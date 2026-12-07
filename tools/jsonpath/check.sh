#!/usr/bin/env bash
# Native run of the jsonpath / SQL/JSON differential corpora (tests/harness/tools/diff_jsonpath.py): starts the built
# server (LOUP_POSTGRES_BIN, default build/postgres from tools/build.sh) on a private port, runs every statement of
# tests/unit/jsonpath/data/<suite>/expected.txt through it and compares with the reference's responses, then stops
# the server.
#
#   tools/jsonpath/check.sh                      the jsonpath suite, summary
#   tools/jsonpath/check.sh --suite=sqljson      the SQL/JSON query functions and JSON_TABLE
#   tools/jsonpath/check.sh --show=30            and the first 30 differences
#   PORT=54412 tools/jsonpath/check.sh           another port (default 54401)
set -euo pipefail
cd "$(dirname "$0")/../.."
. tools/env.sh
ulimit -c 0
port="${PORT:-54401}"
show=0
suite=jsonpath
for a in "$@"; do
    case "$a" in
        --show=*) show="${a#--show=}" ;;
        --suite=*) suite="${a#--suite=}" ;;
        *) echo "usage: $0 [--suite=jsonpath|sqljson] [--show=N]" >&2; exit 2 ;;
    esac
done
tests/harness/loup_server.sh start "$port" > /dev/null
trap 'tests/harness/loup_server.sh stop "$port" > /dev/null' EXIT
python3 -I tests/harness/tools/diff_jsonpath.py check --suite "$suite" --port "$port" --show "$show"
