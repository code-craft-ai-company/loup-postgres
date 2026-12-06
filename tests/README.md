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
