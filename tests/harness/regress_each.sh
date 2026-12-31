#!/usr/bin/env bash
# Run pg_regress tests one at a time, each as test_setup [+ setup tests] + <test> against a fresh Loup server,
# under a memory cap.
# Prints "<test> <diff lines|NA> <peak RSS MB> <seconds> <ok|OOM|DEAD|TIMEOUT>" per test and appends it to
# <outdir>/summary.txt. Does not touch tests/compat/ (the scoreboard JSON is run_regress.py's job).
#   tests/harness/regress_each.sh [--port P] [--mem-max 16G] [--timeout 900] [--out DIR] [--setup "t1 t2"] test...
# --setup runs more tests after test_setup, before each test: the earlier schedule groups whose objects the test
# expects (join and others need create_index's tenk1 / onek indexes and create_misc's tables). Without --setup, a
# test that reads objects of an earlier schedule group gets them from deps_of below (found from the "relation does not
# exist" errors of the 2026-12-13 scoreboard: geometry alone gave 5135 diff lines, with its setup 4).
# LOUP_POSTGRES_BIN overrides the binary (default build/postgres; copy it first if a build may replace it).
# The cap is a systemd user scope (MemoryMax, no swap): a runaway server is killed alone instead of the
# kernel's global OOM killer picking among builds and agents.
set -u
cd "$(dirname "$0")/../.."
. tools/env.sh
port=54392; mem=16G; tmo=900; out="$LOUP_PG_SCRATCH/regress-each"; setup=""
while [ $# -gt 0 ]; do
    case "$1" in
        --port) port="$2"; shift 2 ;;
        --mem-max) mem="$2"; shift 2 ;;
        --timeout) tmo="$2"; shift 2 ;;
        --out) out="$2"; shift 2 ;;
        --setup) setup="$2"; shift 2 ;;
        *) break ;;
    esac
done
[ $# -gt 0 ] || { echo "usage: $0 [--port P] [--mem-max 16G] [--timeout S] [--out DIR] [--setup \"t1 t2\"] test..." >&2; exit 2; }
R="$PWD/third_party/pg-ref"
IN="$PWD/tests/upstream/src/test/regress"
pidfile="tests/harness/tmp_check/loup-$port.pid"
mkdir -p "$out"
geo="point lseg line box path polygon circle"
deps_of() {
    case "$1" in
        geometry) echo "$geo" ;;
        horology) echo "date time timetz timestamp timestamptz interval" ;;
        create_index) echo "point" ;;
        memoize) echo "point create_index" ;;
        event_trigger|psql) echo "point create_misc create_index create_am" ;;
        amutils) echo "$geo geometry create_misc create_index create_index_spgist hash_index brin" ;;
        select|select_distinct_on|explain|btree_index|rowtypes|portals|subselect|inherit|updatable_views|misc|misc_functions|limit|window|plancache|union|select_distinct|planner_est) echo "point create_index" ;;
        join|alter_table|brin|brin_bloom|brin_multi|create_am) echo "point create_misc create_index" ;;
        select_parallel|with|incremental_sort|groupingsets|join_hash|write_parallel) echo "point create_misc create_index" ;;
        numeric_big) echo "numeric" ;;
        aggregates) echo "point create_index create_aggregate" ;;
        select_views) echo "create_view" ;;
        multirangetypes) echo "rangetypes" ;;
    esac
}
for t in "$@"; do
    s="$setup"; [ -n "$s" ] || s=$(deps_of "$t")
    o="$out/$t"; rm -rf "$o"; mkdir -p "$o"
    systemd-run --user --scope -q -p MemoryMax="$mem" -p MemorySwapMax=0 \
        tests/harness/loup_server.sh start "$port" > "$o/server-start.txt" 2>&1 || { echo "$t NA 0 0 NOSTART" | tee -a "$out/summary.txt"
             tests/harness/loup_server.sh stop "$port" > /dev/null; continue; }
    pid=$(cat "$pidfile")
    start=$(date +%s)
    ( cd "$o" && PGTZ=America/Los_Angeles PGDATESTYLE="Postgres, MDY" timeout "$tmo" "$R/bin/pg_regress" \
        --host 127.0.0.1 --port "$port" --bindir "$R/bin" --dlpath "$R/lib" --inputdir "$IN" --outputdir "$o" \
        --expecteddir "$IN" --max-connections 20 test_setup $s "$t" > "$o/pg_regress.stdout" 2>&1 )
    rc=$?
    secs=$(( $(date +%s) - start ))
    if kill -0 "$pid" 2>/dev/null; then
        hwm=$(awk '/VmHWM/{print int($2/1024)}' "/proc/$pid/status")
        verdict=ok; [ "$rc" -eq 124 ] && verdict=TIMEOUT
    else
        hwm="$mem"; verdict=DEAD
        journalctl --user -q --since "-$((secs + 30))s" 2>/dev/null | grep -q "oom" && verdict=OOM
        dmesg 2>/dev/null | tail -20 | grep -q "Killed process $pid" && verdict=OOM
    fi
    tests/harness/loup_server.sh stop "$port" > /dev/null
    n=NA
    # pg_regress accepts the closest of <t>.out, <t>_1.out, ... (platform variants): count against the best one
    if [ -f "$o/results/$t.out" ]; then
        for e in "$IN/expected/$t.out" "$IN/expected/${t}"_[0-9].out; do
            [ -f "$e" ] || continue
            m=$(diff "$e" "$o/results/$t.out" | wc -l)
            { [ "$n" = NA ] || [ "$m" -lt "$n" ]; } && n=$m
        done
    fi
    echo "$t $n $hwm $secs $verdict" | tee -a "$out/summary.txt"
done
