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

## Function manager

Every generated test calls the functions through the function manager (E12.1): `fmgr_info` by the pg_proc OID
of the prosrc, a `FunctionCallInfo`, `FunctionCallInvoke` (source/backend/utils/fmgr/). The table that maps
pg_proc OIDs to Loup functions and `fmgroids.loup` are generated by `tools/fmgr/gen_fmgrtab.py` from the adt
modules' signatures and pg_proc.dat; after adding or changing an SQL-callable function, rerun it (`--check`
exits 1 when the table is out of date, `--report --missing` lists the prosrcs with no Loup function, and
`--verify-fmgroids` compares the constants with the reference build's fmgroids.h).
`tests/unit/fmgr/fmgr_test.lpscr` covers lookup, strictness metadata, collation, soft errors, type I/O round
trips and the set-returning protocol.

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
