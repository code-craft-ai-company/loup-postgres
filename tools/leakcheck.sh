#!/usr/bin/env bash
# Native memory leak check: per subsystem, build a native program (libOS lane, as tools/build.sh builds the
# server) that runs the same work PASSES times and prints its resident set size after each pass, then fail if
# RSS grew from pass 2 to the last pass by more than MAX_KB (pass 1 fills caches and the allocator's pools).
#
#   tools/leakcheck.sh                       every subsystem
#   tools/leakcheck.sh parse backend         just those
#   PASSES=8 MAX_KB=128 tools/leakcheck.sh   more passes / another threshold (defaults 5 and 64)
#   NOBUILD=1 tools/leakcheck.sh ...         reuse the last builds
#
# Subsystems (programs in tests/native/leakcheck/, or an existing checker made into a loop by
# tools/leakcheck/wrap.py):
#   parse     raw_parser + nodeToStringWithLocations over ~3,000 regress statements (tools/leakcheck/queries.py)
#   backend   catalog bootstrap, syscache/lsyscache/namespace lookups, fmgr calls (int4pl, texteq, text_lt,
#             lower, an unsupported collation's error) -- 20,000 of each per pass
#   numeric   tests/native/numeric/main.loup (tools/numeric_native_check.sh's ~27,700 cases)
#   datetime  tools/datetime/check/main.loup over tests/unit/adt/data/datetime_*.txt (tools/datetime/check.sh)
#   float     tests/unit/adt/generated_float_math_test.lpscr made native (tools/native_test.sh)
#
# One build at a time (each takes 1-3 minutes and up to ~1.5 GB). Builds go to $LOUP_PG_SCRATCH/leakcheck/.
# Exit status 1 if a subsystem grew past the threshold or failed to build or run.
set -uo pipefail
cd "$(dirname "$0")/.."
. tools/env.sh
ulimit -c 0
repo="$(pwd)"
work="${LEAKCHECK_WORK:-$LOUP_PG_SCRATCH/leakcheck}"   # LEAKCHECK_WORK: another build directory (agents running at once)
passes="${PASSES:-5}"
max_kb="${MAX_KB:-64}"
all=(parse backend numeric datetime float)
if [ $# -eq 0 ]; then set -- "${all[@]}"; fi

# prepare <name> <main.loup source>: the wrapped program and its manifest in $work/<name>/
prepare() {
    local dir="$work/$1"
    rm -rf "$dir"
    mkdir -p "$dir"
    python3 -I tools/leakcheck/wrap.py "$2" "$dir/main.loup" "$passes" || return 1
    cat > "$dir/leakcheck.lppkg" <<EOF
name = "leakcheck-$1"
version = "0.1.0"
loup = "1.36.0"
authors = []

[build]
entry = "main.loup"
delivery = "native"
profile = "release"
strict_deps = false
separate = false

[dependencies]

[permissions]
grant = ["fs"]
EOF
}

build() {
    local dir="$work/$1"
    (
        cd "$dir"
        set +o pipefail
        LOUPPATH="$repo/source" loup build --no-cache --runtime libos -o prog 2>&1 | grep -v "W_ANY_IN_AOT_MODE"
        exit "${PIPESTATUS[0]}"
    )
}

status=0
for s in "$@"; do
    dir="$work/$s"
    args=()
    case "$s" in
        parse)
            src=tests/native/leakcheck/parse/main.loup
            mkdir -p "$work"
            python3 -I tools/leakcheck/queries.py "$work/parse-queries.bin" 3000 >/dev/null
            args=("$work/parse-queries.bin") ;;
        backend)
            src=tests/native/leakcheck/backend/main.loup
            args=(20000) ;;
        numeric)
            src=tests/native/numeric/main.loup ;;
        datetime)
            src=tools/datetime/check/main.loup
            args=(tests/unit/adt/data/datetime_*.txt) ;;
        float)
            mkdir -p "$work"
            python3 -I tools/native_test_main.py tests/unit/adt/generated_float_math_test.lpscr "$work/float-main.loup" ||
                { status=1; continue; }
            src="$work/float-main.loup" ;;
        *)
            echo "leakcheck: unknown subsystem $s (one of: ${all[*]})" >&2
            status=1
            continue ;;
    esac
    if [ -z "${NOBUILD:-}" ] || [ ! -x "$dir/prog" ]; then
        echo "== $s: building"
        if ! prepare "$s" "$src" || ! build "$s"; then
            echo "== $s: BUILD FAILED"
            status=1
            continue
        fi
    fi
    out="$dir/run.out"
    "$dir/prog" "${args[@]}" > "$out" 2>&1
    rc=$?
    rss=($(sed -n 's/^leakcheck pass [0-9]* rss \([0-9]*\)$/\1/p' "$out"))
    if [ "${#rss[@]}" -ne "$passes" ]; then
        echo "== $s: RUN FAILED (exit status $rc, ${#rss[@]} of $passes passes; output in $out)"
        tail -5 "$out"
        status=1
        continue
    fi
    first=${rss[1]:-${rss[0]}}
    last=${rss[$((passes - 1))]}
    grow=$((last - first))
    per=$(( passes > 2 ? grow / (passes - 2) : grow ))
    verdict=ok
    if [ "$grow" -gt "$max_kb" ]; then verdict=LEAK; status=1; fi
    echo "== $s: $verdict  rss per pass (KB): ${rss[*]}  growth pass 2..$passes: $grow KB (~$per KB/pass, limit $max_kb)"
done
exit "$status"
