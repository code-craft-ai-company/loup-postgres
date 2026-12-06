#!/usr/bin/env bash
# Benchmark of the regex engine (roadmap E09.6) against a reference PostgreSQL 19.0 server: each case runs
# `subject ~ pattern` REPS times (through the 32-entry compiled-regex cache, as the SQL operators do), natively in
# tools/regex/check (built by tools/regex/check.sh; the Loup runtime has no clock, so the process is timed and the
# start-up, a 0-round run, subtracted) and on the reference server (psql \timing of one statement over
# generate_series).
#
#   tools/regex/bench.sh PORT        the reference server's port (user postgres, host 127.0.0.1)
#   NOBUILD=1 tools/regex/bench.sh PORT
set -euo pipefail
cd "$(dirname "$0")/../.."
port="${1:?usage: tools/regex/bench.sh PORT}"
. tools/env.sh
psql_bin="${PSQL:-third_party/pg-ref/bin/psql}"
if [ -z "${NOBUILD:-}" ]; then
    tools/regex/check.sh --bench=literal,0 > /dev/null
fi
check="$LOUP_PG_SCRATCH/regex-check/check"

ms() { echo $(( ($2 - $1) / 1000000 )); }
run_loup() {
    local s e
    s=$(date +%s%N)
    "$check" "--bench=$1,$2" > /dev/null
    e=$(date +%s%N)
    echo $(( (e - s) / 1000000 ))
}
run_ref() {
    "$psql_bin" -h 127.0.0.1 -p "$port" -U postgres -X -q -At -c '\timing on' -c "$1" | sed -n 's/^Time: \([0-9.]*\) ms.*/\1/p'
}

text="repeat('the quick brown fox jumps over the lazy dog ', 1000)"
declare -A sql=(
    [literal]="select count(*) from generate_series(1, REPS) g where $text ~ 'lazy cat'"
    [class]="select count(*) from generate_series(1, REPS) g where $text ~ '[a-z]+@[a-z]+\\.com'"
    [backref]="select count(*) from generate_series(1, REPS) g where $text ~ '(\\w+) fox \\1'"
    [alt]="select count(*) from generate_series(1, REPS) g where repeat('ab', 1000) ~ '^(a|b)*c\$'"
    [icase]="select count(*) from generate_series(1, REPS) g where $text ~ '(?i)DOG \$'"
    [compile]="select count(*) from generate_series(0, REPS - 1) g where 'someone@example.com' ~ ('^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}\$' || g)"
    [replace]="select sum(length(regexp_replace($text, 'o', '0', 'g'))) from generate_series(1, REPS) g"
)
declare -A reps=([literal]=200 [class]=200 [backref]=20 [alt]=200 [icase]=200 [compile]=2000 [replace]=20)

base=$(run_loup literal 0)
printf "%-10s %6s %12s %12s %8s\n" case reps "loup ms" "ref ms" ratio
for c in literal class backref alt icase compile replace; do
    n=${reps[$c]}
    t=$(run_loup "$c" "$n")
    t=$(( t - base ))
    r=$(run_ref "${sql[$c]//REPS/$n}")
    printf "%-10s %6d %12d %12.1f %8.1f\n" "$c" "$n" "$t" "$r" "$(echo "$t / $r" | bc -l)"
done
