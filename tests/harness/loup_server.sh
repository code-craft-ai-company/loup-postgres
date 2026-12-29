#!/usr/bin/env bash
# Start or stop a private Loup server for testing; it is tracked by its pid file only (never pgrep/pkill).
#   tests/harness/loup_server.sh start [PORT] [extra postgres args...]   (default port 54333)
#   tests/harness/loup_server.sh stop  [PORT]
# LOUP_SERVER_START_SECS: how long start waits for "ready to accept connections" (default 300).
# LOUP_POSTGRES_BIN overrides the binary (default build/postgres).
set -euo pipefail
cd "$(dirname "$0")/../.."
# LOUPPATH lets the server find the share directory (time zone files) from a checkout: port/sharedir.loup
. tools/env.sh
cmd="${1:?start|stop}"; port="${2:-54333}"
dir="tests/harness/tmp_check"; mkdir -p "$dir"
pidfile="$dir/loup-$port.pid"; log="$dir/loup-$port.log"
case "$cmd" in
  start)
    shift; shift || true
    [ -f "$pidfile" ] && kill -0 "$(cat "$pidfile")" 2>/dev/null && { echo "already running (pid $(cat "$pidfile"))"; exit 0; }
    bin="${LOUP_POSTGRES_BIN:-./build/postgres}"
    # The server keys its initdb cache by <binary>.loupbuild.fp (written by `loup build`, not by --no-cache builds
    # or plain copies). Without it the server reads and hashes the whole executable, and runtime.fs().read builds
    # the bytes as a list of 8-byte ints: every server would keep ~1.5 GB of heap. So write one from the binary's
    # sha256 when it is missing, or when the binary is newer than one written here.
    fp="$bin.loupbuild.fp"
    if [ -w "$(dirname "$bin")" ] && { [ ! -f "$fp" ] || { grep -q '^harness-sha256:' "$fp" && [ "$bin" -nt "$fp" ]; }; }; then
        echo "harness-sha256:$(sha256sum "$bin" | cut -d' ' -f1)" > "$fp"
    fi
    rm -f "$log"  # an earlier server's "ready to accept connections" is not this one's
    "$bin" -p "$port" -c TimeZone=America/Los_Angeles "$@" > "$log" 2>&1 &
    echo $! > "$pidfile"
    # Without the initdb cache next to the binary the first start bootstraps the catalog: ~25 s idle, 50+ s under load.
    for _ in $(seq 1 $(( ${LOUP_SERVER_START_SECS:-300} * 10 ))); do grep -q "ready to accept connections" "$log" 2>/dev/null && { echo "started pid $(cat "$pidfile") on 127.0.0.1:$port (log $log)"; exit 0; }; kill -0 "$(cat "$pidfile")" 2>/dev/null || break; sleep 0.1; done
    echo "server did not become ready; log:" >&2; cat "$log" >&2; exit 1 ;;
  stop)
    [ -f "$pidfile" ] || { echo "not running"; exit 0; }
    pid="$(cat "$pidfile")"
    # wait for the end: the next server on this port needs the socket and its lock file
    kill "$pid" 2>/dev/null || true
    for _ in $(seq 1 300); do kill -0 "$pid" 2>/dev/null || break; sleep 0.1; done
    kill -9 "$pid" 2>/dev/null || true
    rm -f "$pidfile"; echo "stopped" ;;
  *) echo "usage: $0 start|stop [PORT]" >&2; exit 2 ;;
esac
