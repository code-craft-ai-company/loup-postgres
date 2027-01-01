# Tests

| Directory | Contents | How it runs |
| --- | --- | --- |
| `upstream/` | PostgreSQL 19.0 test suites, copied verbatim (`.sql`, `expected/`, `input/`, `output/`, `data/`, schedules, specs, TAP `t/`) | `harness/` |
| `harness/` | runs the upstream suites against the Loup server with upstream `pg_regress`, `psql`, `isolationtester` | shell |
| `unit/` | Loup unit tests for individual subsystems (`*_test.lpscr`, arg-less `func test_*()`) | `loup test --strict tests/unit` |
| `compat/` | dated pass/fail reports per suite, the compatibility scoreboard | written by `harness/` |

Rules:
- Never edit a file under `upstream/`. A failing upstream test is fixed in the server.
- `upstream/` is refreshed only by `tools/`, from the pinned release, all files at once.

## Running

```
tools/build-reference.sh                                   # once: reference 19.0 client tools + oracle server
python3 -I tests/harness/run_regress.py --target ref       # harness self-check: must be 243/243
python3 -I tests/harness/run_regress.py --target loup --host <socket dir or host> --port <port>
python3 -I tests/harness/run_regress.py --target ref --tests int4 boolean   # a subset (test_setup is prepended)
```

Verdicts land in `tests/compat/regress-<target>-latest.json` (plus a dated copy); diffs in `tests/harness/out/`.

## Differential unit tests

`tests/unit/adt/generated_*_test.lpscr` hold expected results (value, or SQLSTATE + message + upstream
file/line/routine) taken from a reference 19.0 server by `tests/harness/tools/diff_types.py`. Regenerate
after changing its corpus, against a private trust cluster (initdb -A trust, then pg_ctl stop):

```
python3 -I tests/harness/tools/diff_types.py --port 55020 --quiet --emit-loup tests/unit/adt
```

The character-string corpus (text, varchar, bpchar, name, "char" and the string functions, E09.4) lives in
`tests/harness/tools/diff_text.py` and runs with `--text`; it needs a `--no-locale -E UTF8` cluster (the
database default collation must be C, as in the regression database) and writes
`generated_text_*_test.lpscr`, which call the functions by prosrc through the function manager:

```
python3 -I tests/harness/tools/diff_types.py --port 55080 --text --quiet --emit-loup tests/unit/adt
```

The bytea / bit / bit varying / uuid corpus (E09.5, with encode / decode, md5 / sha2 / crc32 of bytea) and the OID
alias types regproc .. regdatabase (E09.14) live in `tests/harness/tools/diff_bytea.py` and run with `--bytea`. The
reg* cases use objects of the bootstrap catalog, so the cluster must be a fresh `initdb -U postgres --no-locale -E
UTF8` one. It writes the data files `data/bytea_{bytea,varbit,uuid,reg}.txt` and their runners
`generated_bytea_*_test.lpscr`; `tools/bytea/check.sh` runs the same data files natively
(`tools/bytea/check/main.loup`). The random and clock-based generators (gen_random_uuid, uuidv7) are checked by
property in `bytea_api_test.lpscr`.

```
python3 -I tests/harness/tools/diff_types.py --port 55180 --user postgres --bytea --quiet --emit-loup tests/unit/adt
tools/bytea/check.sh                        # native: build tools/bytea/check (libOS) and run the data files
```

### json and jsonb (E09.15): an SQL-level corpus through the native server

`tests/harness/tools/diff_json.py` runs statements, not single functions: the table-free statements of the
regression tests' json.sql, jsonb.sql and json_encoding.sql (jsonpath and SQL/JSON left out) plus the edge cases
of `tests/unit/json/data/extra.sql`, in one session, in order. `extract` writes `data/corpus.sql`, `capture`
records the reference's responses (rows, or the error with DETAIL, HINT, CONTEXT, file:line and routine) in
`data/expected.txt`, dropping the statements that need the regression tests' tables or types; `tools/json/check.sh`
starts `build/postgres` and compares. `tests/unit/json/jsonb_test.lpscr` checks the binary layout and the parts
the corpus cannot see, interpreted.

```
python3 -I tests/harness/tools/diff_json.py extract
python3 -I tests/harness/tools/diff_json.py capture --port 55230    # a fresh initdb -U postgres --no-locale -E UTF8
tools/json/check.sh --show=30                                       # native server (tools/build.sh first)
```

### numeric and money (E09.3): a sampled unit corpus plus a native check

`--numeric` takes about 27,700 cases from the reference server: numeric input with typmods, arithmetic,
comparison, rounding, the transcendental functions, casts, in_range and hashing on a value corpus plus the
constants of numeric.sql and numeric_big.sql (including numeric_big's num_data arithmetic, sqrt, ln, log and
power at numeric(1000,800)), and the money functions (`lc_monetary` C; the runner sets it). It writes:

- `tests/unit/adt/generated_numeric_{input,arith,func,misc}_test.lpscr` and `generated_money_test.lpscr`: a
  sample of the corpus (strides per family; the transcendental functions only on short arguments), about
  12,800 cases and 45 s of interpreted CPU. `tools/test.sh --quick` skips them.
- `tests/native/numeric/`: every case, as a native program (`main.loup`, `numeric_native_check.lppkg`).
  The cases with thousands of digits or slow exp/ln/power would take minutes each interpreted; natively the
  whole corpus runs in about 4 s.

```
python3 -I tests/harness/tools/diff_types.py --port 55100 --numeric --quiet --emit-loup tests/unit/adt \
    --emit-native tests/native/numeric
tools/numeric_native_check.sh      # builds build/numeric_native_check/ (~1 min), runs it; exit 1 on a mismatch
```

Run the native check after changing numeric.loup or cash.loup (the interpreted sample does not reach the big
cases, and the native lane's libm differs from the interpreter's). The case format is the same in both:
`prosrc|R|args|ok|value` or `prosrc|R|args|err|sqlstate|file|line|routine|message[|detail]`.

## Date/time corpus

The date/time types (E09.7) are checked against cases recorded from the reference server by
`tests/harness/tools/diff_datetime.py`: every case calls one built-in by prosrc under a (DateStyle, IntervalStyle,
TimeZone) triple, on arguments recorded as binary values (the types' send functions), with the expected result as
binary value, output text or error (SQLSTATE, upstream file/line/routine, message, detail, hint). The cases are data
files, `tests/unit/adt/data/datetime_<area>.txt` (an interpreted-sized subset of each area, run by
`tests/unit/adt/generated_datetime_<area>_test.lpscr`, which `tools/test.sh --quick` skips) and
`datetime_heavy_<area>.txt` (the rest, run only natively). Inputs include every date/time literal of the regression
tests' SQL (date, time, timetz, timestamp, timestamptz, interval, horology). Needs a `--no-locale -E UTF8` trust cluster;
takes under a minute:

```
python3 -I tests/harness/tools/diff_datetime.py --port 55120 --quiet --emit tests/unit/adt
python3 -I tests/harness/tools/diff_datetime.py --emit tests/unit/adt --runners-only   # rewrite the runners only
tools/datetime/check.sh                     # native: build tools/datetime/check (libOS) and run ALL data files
tools/datetime/check.sh --show=30 tests/unit/adt/data/datetime_heavy_trunc.txt
```

## Arrays

Arrays (E09.10) are checked plan by plan, with `tests/harness/tools/diff_execute.py`'s machinery: the corpus
`tests/harness/tools/diff_arrays_corpus.sql` keeps every array operation at run time (multi-row VALUES lists,
text-to-array casts, Vars) so the reference's planner does not fold it. It covers array_in / array_out over many
element types and every array_in error, the dimension functions, comparison, hashing, `@> <@ &&`, `||`, search,
array_fill, string_to_array / array_to_string, unnest, generate_subscripts, array_agg, trim / reverse / sort /
shuffle / sample, width_bucket, and the executor's ARRAY[...], `op ANY/ALL (array)`, subscripts and array
coercions. Against a `--no-locale -E UTF8` trust cluster:

```
python3 -I tests/harness/tools/diff_arrays.py all --port 55160 --user postgres --runner <execute_runner> --workdir <dir>
python3 -I tests/harness/tools/diff_arrays.py gen --cases <dir>/cases.txt   # tests/unit/executor/generated_array_*
```

`gen` writes the captured cases as unit tests (`runPlanCapture` over the bootstrap catalog against the
reference's client messages); `tests/unit/adt/array_test.lpscr` has hand-written cases for the helpers.

## Regular expressions, LIKE and aggregate support functions

The regex engine and its SQL functions, SIMILAR TO and LIKE / ILIKE (E09.6) have three corpora, all against a
`initdb -A trust -U postgres --no-locale -E UTF8` cluster (the default collation C is the only regex locale here):

- `tests/harness/tools/gen_test_regex.py` turns upstream's `src/test/modules/test_regex` (test_regex.sql,
  test_regex_utf8.sql and their expected outputs) into `tests/unit/regex/data/test_regex{,_utf8,_heavy}.txt`,
  run through the test_regex() port (`source/test/modules/test_regex/`) by
  `tests/unit/regex/generated_test_regex_test.lpscr`; the `_heavy` cases (seconds each when interpreted) run only
  natively. It needs no server; `--check` exits 1 when the files are out of date.
- `tests/harness/tools/diff_regex.py` calls each regexp.c / like.c built-in (by SQL signature) on literal
  arguments, including the table-free expressions of regress regex.sql and strings.sql, and records the output
  text, every row of a set-returning function, or the error (SQLSTATE, file, line, routine, message, DETAIL, HINT):
  `tests/unit/regex/data/regexp_<group>.txt`. `generated_regexp_test.lpscr` runs a sample of each group.
- `tests/harness/tools/diff_aggs.py` computes aggregates over literal rows (and, for the moving aggregates, over
  a window frame whose head has moved) and records the pg_aggregate functions with the result:
  `tests/unit/adt/data/aggregates.txt`, run whole by `tests/unit/adt/generated_aggregates_test.lpscr` as the Agg
  node does (strict first-input initialisation, inverse transitions with restart, the release of `internal`
  states, which the runner checks for leaks).

```
python3 -I tests/harness/tools/gen_test_regex.py
python3 -I tests/harness/tools/diff_regex.py --port 55210 --quiet
python3 -I tests/harness/tools/diff_aggs.py --port 55210 --quiet
tools/regex/check.sh                     # native: build tools/regex/check (libOS) and run ALL three corpora
tools/regex/bench.sh 55210               # native regex benchmarks against the same work on the reference server
```

## Function manager

Every generated test calls the functions through the function manager (E12.1): `fmgr_info` by the pg_proc OID
of the prosrc, a `FunctionCallInfo`, `FunctionCallInvoke` (source/backend/utils/fmgr/). The table that maps
pg_proc OIDs to Loup functions and `fmgroids.loup` are generated by `tools/fmgr/gen_fmgrtab.py` from the adt
modules' signatures and pg_proc.dat; after adding or changing an SQL-callable function, rerun it (`--check`
exits 1 when the table is out of date, `--report --missing` lists the prosrcs with no Loup function, and
`--verify-fmgroids` compares the constants with the reference build's fmgroids.h).
`tests/unit/fmgr/fmgr_test.lpscr` covers lookup, strictness metadata, collation, soft errors, type I/O round
trips and the set-returning protocol.

## Error locations

An error's `LOCATION: routine, file.c:line` must be upstream's: the line where the `ereport(` / `elog(` /
`ereturn(` / `errsave(` call starts (its `__LINE__`), not the line of `errmsg(`. `tools/lint/error_locations.py`
checks every error site in source/ that names an upstream file and a literal line (`makeError(..., "file.c", N,
"routine")`, `ErrorData(file = ..., line = ..., routine = ...)`, a module `const FILE`, and helpers that fix
the file and take the line, to any depth) against third_party/postgresql-19.0: the line must start such a
call inside that routine (macro uses, macro-defined functions and `#define`-renamed routines count). Line 0
marks a report with no upstream counterpart and is not checked.

```
python3 -I tools/lint/error_locations.py [PATH...]     # findings (exit 1 if any), with "[fix: N]" where known
python3 -I tools/lint/error_locations.py --areas       # findings and line-0 sites per area
python3 -I tools/lint/error_locations.py --check       # exit 1 on findings not in tools/lint/error_locations.baseline
                                                       # and on baseline entries that are fixed (then rewrite it:
                                                       # --write-baseline)
python3 -I tools/lint/error_locations.py --fix PATH    # rewrite the errmsg-line mistakes in PATH
python3 -I tools/lint/error_locations_test.py          # the lint's own tests
```

## Unit tests on the native lane

`loup test` runs the unit tests under the interpreter. The server is a native `loup build --runtime libos`
binary, and library code can behave differently there (Loup's `core.math` did:
`status/loup-asks/libos-core-math-accuracy.md`). To run a test file natively:

```
tools/native_test.sh tests/unit/adt/generated_float_math_test.lpscr [more test files]
```

`tools/native_test_main.py` rewrites the file into a program in `build/native-tests/<name>/`.
- Its `expectEq` / `expect` print `FAIL <case> got <actual>` and count the failure instead of stopping.
- Its `main()` calls every `test_*()`.

The script builds that program on the server's lane and runs it, printing the failures and a
`native_test: <passed>/<total> checks, <n> failures` line. It exits with status 1 if a check or a build
failed. Each build takes about a minute; run one at a time. Only test files whose assertions are
`expectEq` and `expect` are supported, which includes all generated differential tests.

## Native memory leak check

The server is long-running, so its native code must not grow per query. On the libOS lane, memory is
reference counted and the compiler decides statically what to free, and some code patterns make it free
nothing (CLAUDE.md, "Native leaks"). To check:

```
tools/leakcheck.sh                     # every subsystem: parse backend numeric datetime float
tools/leakcheck.sh parse backend       # just those
LEAKCHECK_WORK=$LOUP_PG_SCRATCH/my-leakcheck tools/leakcheck.sh   # a build directory of your own
PASSES=8 MAX_KB=128 tools/leakcheck.sh # more passes or another limit (defaults: 5 passes, 64 KB)
NOBUILD=1 tools/leakcheck.sh parse     # reuse the last build
```

For each subsystem the script builds a native program in `$LOUP_PG_SCRATCH/leakcheck/<name>/`. The program
runs the same work `PASSES` times and prints its RSS after each pass. The subsystem fails if RSS grew from
pass 2 to the last pass by more than `MAX_KB`; pass 1 is left out because it fills caches and the
allocator's pools. Each build takes 1-3 minutes and up to about 1.5 GB, so run one at a time.

| subsystem | program | one pass |
| --- | --- | --- |
| `parse` | `tests/native/leakcheck/parse/main.loup` | `raw_parser` and `nodeToStringWithLocations` over about 3,000 statements of the regress suite (`tools/leakcheck/queries.py`) |
| `backend` | `tests/native/leakcheck/backend/main.loup` | catalog bootstrap; then 20,000 rounds of syscache, lsyscache and namespace lookups, and of fmgr calls (`int4pl`, `texteq`, `text_lt`, `lower`, and an unsupported collation's error) |
| `numeric` | `tests/native/numeric/main.loup` | `tools/numeric_native_check.sh`'s cases |
| `datetime` | `tools/datetime/check/main.loup` | `tools/datetime/check.sh` over `tests/unit/adt/data/datetime_*.txt` |
| `float` | `generated_float_math_test.lpscr`, made native as `tools/native_test.sh` does | its checks |

`tools/leakcheck/wrap.py` turns a program's `main` into one pass of that loop. That is how the existing
checkers are reused unchanged.

Status on 2026-12-10 (5 passes, Loup 1.36.1; main at cc2906e vs the wave 12a branch, status/wave12a-notes.md):
- `parse` passes: 4 KB over passes 2-5 (branch; main not re-run).
- The other four fail, because loup-llvm never frees the payloads of `Result` or fmgr's `Datum` in these
  programs (status/loup-asks/native-result-payload-release-disabled.md):
  - `backend`: 26.9 MB per pass on both. Most of it is the catalog bootstrap. Measured one at a time (earlier),
    its lookups and fmgr calls are 0 bytes a call, except `lower()` at 72 bytes, the result string.
  - `numeric`: 83.5 MB per pass on both.
  - `datetime`: 188.7 MB per pass on main, 40.9 MB on the branch (datetime's keyword table entry `DateTkn` is
    a class there: natively every lookup copied the cached table's structs and never freed the copies).
  - `float`: 98 KB per pass on both.

Re-run them when that is fixed in Loup. Until then, use them to compare a change against the numbers above.

`python3 -I tools/leakcheck/dupfuncs.py [path filter]` lists top-level functions that more than one module
defines under the same name. Natively, such a collision can stop the release of a call's arguments or
result (status/loup-asks/native-same-name-function-leak.md); prefer distinct names.

The script finds growth but does not say where it comes from. To locate a leak, run a pass with
`LOUP_ARC_LIVE=1`: at exit it prints `[arc-live] total=<objects> vobj=<value blocks>`, the counts still
alive. Then cut the work down: run one query or one call per pass and find the one that leaves objects
behind.

### Session-level leak check

`tools/leakcheck/session.py` measures the running server: how many bytes its resident set grows per
statement, mode by mode, over one connection. It starts `build/postgres` (or `LOUP_POSTGRES_BIN`) with
`tests/harness/loup_server.sh` on `--port`, a fresh server per mode, runs `--warmup` rounds, then `--segments`
segments of `--rounds` rounds, and reads VmRSS from `/proc/<pid>/status` after each.

```
python3 -I tools/leakcheck/session.py --port 55100 all            # every mode (--list lists them)
python3 -I tools/leakcheck/session.py --port 55100 select1 connect
python3 -I tools/leakcheck/session.py --port 55100 --repeat parse,analyze,plan,execstart --repeat-count 10 select1
python3 -I tools/leakcheck/session.py --build-probe                 # once per change of source/
python3 -I tools/leakcheck/session.py --port 55100 --probe --warmup 50 --rounds 100 --segments 1 select1
```

- The modes cut the server by layer: `empty` and `sync` reach only the message loop, `syntax-error` the parser
  and the error path, `select1` the analyzer, planner and executor without tables, `select-catalog`,
  `select-table`, `select-index` and `select-join` add catalog and heap access, then DML, SET/SHOW,
  transaction control, the extended protocol (`ext-*`), PREPARE/EXECUTE, and `connect` (one connection per
  round, bytes per connection).
- `--repeat phase,...` runs one phase of each simple-query statement `--repeat-count` extra times and throws the
  results away (`LOUP_PG_LEAK_REPEAT=phase=N`, utils/misc/leakprobe.loup). The phase's bytes per run are
  (growth with − growth without) / N, so the phases that leak most stand out. Phases: parse, copyraw,
  analyze, env, globals, plannerenv, copyquery, rewrite, plan, execstart, execrun, printtup
  (tcop/simple_query.loup; the ones after rewrite are for SELECT only), and the finer lex, gramtree,
  rawparser, pstate, planglob, subquery, createplan, estate, initnode, execstartonly (tcop/leakrepeat.loup).
- `--probe` counts, per probe point (`leakProbe(label)`: Q:*, S:*, X:* in simple_query.loup, conn:* and
  session:end in postgres.loup, R:<phase> around repeated phases), the live objects and value blocks each round
  leaves behind. Those counts come from libOS builtins that `loup check` rejects, so they are not in source/:
  `postgres.loup`'s `censusCount` returns 0, and `--build-probe` copies source/ to
  `$LOUP_PG_SCRATCH/leakcheck-probe/src`, applies `tools/leakcheck/census.patch` there and builds
  `$LOUP_PG_SCRATCH/leakcheck-probe/postgres`, which `--probe` uses. Lists and strings are not counted, so a
  phase can grow by kilobytes while leaving no object.

Numbers and findings so far: status/wave12a-notes.md. On Loup 1.36.1 every mode that plans a statement still
grows (38 KB per `SELECT 1`, about 0.5 MB per hash join with an aggregate); `empty`, `sync`, `syntax-error` and
`ext-error` grow by 0.

## psql

`tests/native/psql_suite.sh REFERENCE_BIN_DIR REFERENCE_BUILD_DIR WORK_DIR [PORT]` runs upstream's regression suite and
psql's TAP tests with our psql (`tools/build_tools.sh psql`) against the reference server: every expected file of the
suite is psql's output, so a difference is psql's. The TAP tests need perl's IPC::Run and IO::Pty.

## pg_dump, pg_dumpall and pg_restore

`tests/native/pg_dump.sh REFERENCE_BIN_DIR [OUR_BIN_DIR] [PART...]` runs upstream's programs and ours with the same
options against one upstream server (`PGHOST`, `PGPORT`, `PGUSER`) that holds the `regression` database, and compares
output, messages, exit status, archives (read back by upstream's `pg_restore`) and databases restored from them. It
takes about five minutes; the parts are `dump`, `formats`, `restore`, `restoredb` and `dumpall`. Upstream's own
`src/bin/pg_dump/t/*.pl` run against our programs when these come first on the `PATH` of `prove`.

## The other client programs

These scripts run upstream's program and ours with the same arguments against upstream's server and compare messages,
exit codes and files; run them as a user who is not root. `REFERENCE_BINDIR` holds upstream's programs, `LOUP_BINDIR`
ours (`tools/build_tools.sh`): `tests/native/scripts.sh` (createdb, vacuumdb, ...), `pg_ctl.sh`, `standby_tools.sh`
(pg_receivewal, pg_combinebackup, pg_rewind, ...), `server_sockets.sh` (listening, lock files, peer authentication,
connection limits), `pg_upgrade.sh` and `pg_regress.sh` (pg_regress, pg_isolation_regress, isolationtester);
`contrib_tools.sh` (oid2name, vacuumlo) has its own arguments, see its head. `tests/harness/tap_tests.sh` runs upstream's TAP suites with programs that come
first on its bin directory; `LOUP_PG_TAP_TCP=` in its environment makes the framework use Unix-domain sockets.

## Random function calls

`python3 tests/harness/tools/fuzz_functions.py --help`: random calls of the functions, operators, aggregates and casts of
the reference server's catalog, with values from the edges of each type, run on both servers with
`VERBOSITY verbose` and compared. The same `--seed` gives the same statements. Some differences are not ours: the
last digit of `cbrt`, `gamma`, `erfc`, `atanh`, `acosh`, `asinh` depends on the reference's libm, and the size of
`network_cmp`'s and `macaddr_cmp`'s result on its `memcmp`.

`tests/harness/tools/fuzz_queries.py` does the same with whole statements on a few small tables: joins, grouping sets,
windows, set operations, subqueries, CTEs, `INSERT`, `UPDATE`, `DELETE` and `MERGE`; `--plans` compares the plans too. Its
statements give the same result with any plan (checked against the reference itself with other planner settings).

`tests/harness/tools/fuzz_protocol.py` sends damaged input: texts for the input functions (`input`), binary values for the
receive functions (`recv`) and sequences of broken protocol messages (`messages`). The answers, errors with all their
fields included, must be the reference's, and the server must go on serving.

`tools/fuzz/diff_fuzz.py REFHOST REFPORT HOST PORT --kind KIND` runs seeded statements of one kind (`--help` lists them;
`qid` compares the query identifiers that `EXPLAIN (VERBOSE)` shows) on both servers and writes what differs.

`tools/fuzz/proto_fuzz.py REFHOST REFPORT HOST PORT [--kind start|msg]` compares whole reply streams: `start` for startup
packets (versions, encryption requests, parameters, `options` switches), `msg` for sessions of mostly sensible messages
over prepared statements, portals, COPY and function calls. `--only RUN` repeats one and prints both replies.

## Statement trees and error locations against a reference server

- `python3 -I tests/harness/tools/diff_trees.py REFPORT LOUPPORT raw|parse|rewritten|plan OUTDIR FILE.sql...` runs SQL
  files on both servers with `debug_print_*` and compares every printed tree, without location fields. Set
  `PG_ABS_SRCDIR` for upstream's regression files.
- `python3 -I tests/harness/tools/diff_locations.py REFPORT LOUPPORT OUT FILE.sql...` does the same for the SQLSTATE and
  LOCATION of every message.

A server on a data directory (`-D`) refuses to run as root, as upstream's does: the scripts that start one switch to
another user.

## Lints

They need no build and take a few seconds each (`python3 -I tools/lint/NAME`; no output: nothing found). Run them before a
native build: most stand for a mistake that `loup check` accepts and that shows only after half an hour, or in the
running server.

| Lint | Finds |
|---|---|
| `error_locations.py --check` | an error whose file, line or function is not upstream's |
| `import_cycles.py` | import cycles, which break name binding |
| `enum_cases.py` | an enum case that the enum does not have |
| `multiline_strings.py` | a string literal over several lines |
| `uninitialised_vars.py` | an object, list or Option local without a value: it leaks |
| `option_default_lists.py` | `opt ?? []` stored or returned: its elements are freed |
| `slice_enumerate.py` | `enumerate()` of an untyped slice: no native lowering |
| `loaned_vars.py` | `listCells(l)[i]`, and node variables that start as a loan and are assigned later: they leak |
| `off_call.py` | a struct field read straight off a call, a new list passed straight to an overridden method (leaks) |
| `dict_loans.py` | an object used after its dictionary entry went away |
| `struct_loop_push.py` | the loop variable of a loop over stored structs pushed onto a list |
| `default_arg_names.py` | a function with default arguments that shares its name with one of another module |
| `finalizers.py` | a method named `finalize`: the class's finalizer, which makes the compiler copy lists program-wide |

`tools/leakcheck/dupfuncs.py` lists all top-level functions of the same name.

## Failing and idle sessions

- `python3 -I tests/native/session_failure.py PORT [USER [DATABASE]]` (E01.5): four sessions work without a pause while
  victims fail beside them (errors, lost connections, broken messages, cancelled and terminated backends, too deep
  recursion); checks that locks go, the others go on and nothing restarts. The output is upstream's.
- `python3 -I tests/native/idle_connections.py PORT PID [N ...]` (E01.3): memory per idle session, the time to connect
  and the latency of `select 1` beside N idle sessions. Works with upstream's postmaster too.
