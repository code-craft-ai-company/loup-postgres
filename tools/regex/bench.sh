#!/usr/bin/env bash
# Benchmark of the regex engine (roadmap E09.6) against a reference PostgreSQL 19.0 server: each case runs
# `subject ~ pattern` (case "like": `subject LIKE pattern`) REPS times (through the 32-entry compiled-regex
# cache, as the SQL operators do), natively in
# tools/regex/check (built by tools/regex/check.sh; it times its own loop on the monotonic clock) and on the
# reference server (psql \timing of one statement over generate_series). The reference queries make the subject
# depend on the row (`case when g > 0 then t end`, t from an `offset 0` subquery): with constant arguments the
# planner folds `subject ~ pattern` and the reference would evaluate it once, not REPS times. Each side runs
# RUNS times (default 3) and the fastest run is reported (the machine is shared).
#
#   tools/regex/bench.sh PORT        the reference server's port (user postgres, host 127.0.0.1)
#   NOBUILD=1 tools/regex/bench.sh PORT
#   RUNS=5 CASES="literal replace" NOBUILD=1 tools/regex/bench.sh PORT
set -euo pipefail
cd "$(dirname "$0")/../.."
port="${1:?usage: tools/regex/bench.sh PORT}"
. tools/env.sh
psql_bin="${PSQL:-third_party/pg-ref/bin/psql}"
if [ -z "${NOBUILD:-}" ]; then
    tools/regex/check.sh --bench=literal,0 > /dev/null
fi
check="$LOUP_PG_SCRATCH/regex-check/check"
runs="${RUNS:-3}"

run_loup() {
    "$check" "--bench=$1,$2" | sed -n 's/.* in \([0-9]*\) us$/\1/p' | awk '{ printf "%.1f\n", $1 / 1000 }'
}
run_ref() {
    "$psql_bin" -h 127.0.0.1 -p "$port" -U postgres -X -q -At -c '\timing on' -c "$1" | sed -n 's/^Time: \([0-9.]*\) ms.*/\1/p'
}
fastest() {
    local best="" t k
    for ((k = 0; k < runs; k++)); do
        t=$("$@")
        if [ -z "$best" ] || [ "$(echo "$t < $best" | bc -l)" = 1 ]; then best=$t; fi
    done
    echo "$best"
}

from="generate_series(1, REPS) g, (select repeat('the quick brown fox jumps over the lazy dog ', 1000) t offset 0) s"
text="(case when g > 0 then t end)"
declare -A sql=(
    [literal]="select count(*) from $from where $text ~ 'lazy cat'"
    [class]="select count(*) from $from where $text ~ '[a-z]+@[a-z]+\\.com'"
    [backref]="select count(*) from $from where $text ~ '(\\w+) fox \\1'"
    [alt]="select count(*) from generate_series(1, REPS) g where (case when g > 0 then repeat('ab', 1000) end) ~ '^(a|b)*c\$'"
    [icase]="select count(*) from $from where $text ~ '(?i)DOG \$'"
    [compile]="select count(*) from generate_series(0, REPS - 1) g where 'someone@example.com' ~ ('^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}\$' || g)"
    [replace]="select sum(length(regexp_replace($text, 'o', '0', 'g'))) from $from"
    [like]="select count(*) from $from where $text like '%lazy cat%'"
)
declare -A reps=([literal]=200 [class]=200 [backref]=20 [alt]=200 [icase]=200 [compile]=2000 [replace]=20
    [like]=200)

printf "%-10s %6s %12s %12s %8s\n" case reps "loup ms" "ref ms" ratio
for c in ${CASES:-literal class backref alt icase compile replace like}; do
    n=${reps[$c]}
    t=$(fastest run_loup "$c" "$n")
    r=$(fastest run_ref "${sql[$c]//REPS/$n}")
    printf "%-10s %6d %12.1f %12.1f %8.1f\n" "$c" "$n" "$t" "$r" "$(echo "$t / $r" | bc -l)"
done
