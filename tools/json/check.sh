#!/usr/bin/env bash
# Native run of the json / jsonb differential corpus (tests/harness/tools/diff_json.py): starts the built server
# (build/postgres, from tools/build.sh) on a private port, runs every statement of tests/unit/json/data/expected.txt
# through it and compares with the reference's responses, then stops the server.
#
#   tools/json/check.sh                  summary
#   tools/json/check.sh --show=30        and the first 30 differences
#   PORT=54392 tools/json/check.sh       another port (default 54391)
set -euo pipefail
cd "$(dirname "$0")/../.."
. tools/env.sh
ulimit -c 0
port="${PORT:-54391}"
show=0
for a in "$@"; do
    case "$a" in
        --show=*) show="${a#--show=}" ;;
        *) echo "usage: $0 [--show=N]" >&2; exit 2 ;;
    esac
done
tests/harness/loup_server.sh start "$port" > /dev/null
trap 'tests/harness/loup_server.sh stop "$port" > /dev/null' EXIT
python3 -I tests/harness/tools/diff_json.py check --port "$port" --show "$show"
