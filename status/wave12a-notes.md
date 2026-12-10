# Wave 12a: session memory growth (notes; stopped by the user 2026-12-09, work in progress)

Goal: the native server's RSS grows with every statement. It should grow by about 0 bytes per statement. Branch
`worktree-agent-a7b36b404c550e47f`. Nothing is merged. Scratch: `$LOUP_PG_SCRATCH/wave12-session-leaks/`.
- `base/postgres`: main's binary at cc2906e.
- `b1/postgres`: build 1.
- `baseline-1.txt`, `b1-rss.txt`, `b1-probe1.txt`: the full outputs.
- `build2-p2.log`: loup-llvm's `LOUP_LLVM_P2_DEBUG=@` verdicts for the whole server.
- `census/`: micro tests.

## What is on the branch

Committed as one WIP commit. Unverified: the unit suite and the wire corpora have not been run, and the last
three items below have not been built.

- `tools/leakcheck/session.py` (new): the session-level harness.
  - Starts `build/postgres`, or `LOUP_POSTGRES_BIN`, with `tests/harness/loup_server.sh` on `--port`
    (default 55100), with a fresh server per mode unless `--one-server` is given. Reads RSS from
    `/proc/<pid>/status`, taking the pid from the pid file.
  - Runs a mode `--warmup` rounds, then `--segments` x `--rounds` rounds, and prints bytes per round and
    per statement. `--list` lists the modes; `all` runs every mode.
  - Modes: simple query (select1, expressions, functions, catalog, table, index, join, insert, update,
    errors, SET/SHOW, transaction control, savepoint, multi-statement), extended protocol (`ext-unnamed`
    P/B/E/S, `ext-parse`, `ext-named` B/E of a named statement, `ext-portal`, `ext-error`), `sql-execute`,
    `prepare-deallocate` and `connect` (one connection per round).
  - `--probe` (bisect by layer): runs the server with `LOUP_PG_LEAK_PROBE=1` and sums, per probe point,
    the live objects and value blocks each round leaves.
  - `--repeat phase,...` with `--repeat-count N`: runs the server with `LOUP_PG_LEAK_REPEAT=phase=N` and
    reports the bytes of one run of the phase as (growth with − growth without) / N. Not built yet.
  - Run it under the lock, as one command:
    `LOUP_POSTGRES_BIN=... flock $LOUP_PG_SCRATCH/native-build.lock python3 -I tools/leakcheck/session.py --port 551xx [modes|all]`.
- `source/backend/utils/misc/leakprobe.loup` (new, host.dual): the probe hook (`leakProbe(label)`) and the
  repeat knob (`leakRepeat(phase)`). Both are off unless the environment variables are set.
- `source/backend/tcop/postgres.loup`:
  - `installLeakProbe()` (called from main.lphc) and `nativeLeakProbe`, which prints
    `[leakprobe] <label> <dObjects> <dValueBlocks>` to the server log.
  - Probe points in messageLoop. The `ext:done:<msgtype>` label has not been built.
  - **`loup check` fails on two lines**: `loup_arc_live()` and `__loup_runtime_vobj_live_count()` are
    accepted by `loup build --runtime libos` (build 1 built and ran with them) but are "undefined
    identifier" to `loup check`. Decide before merging:
    - drop the counts and print RSS instead;
    - keep the calls in a patch applied only for leak builds;
    - ask Loup for a checked census API.
  - Not built: `ServerContext.unregister` really removes the pid and key. Before, it only marked the pid -1,
    so `pids` and `keys` grew by one entry per connection, for the life of the postmaster. Also a
    `session:end` probe.
- `source/backend/tcop/simple_query.loup`:
  - Probe points: Q:*, S:*, X:*.
  - Not built: the repeat phases (`repeatRawPhases`: parse, copyraw, analyze, env, globals, plannerenv;
    `repeatQueryPhases`, SELECT only: copyquery, rewrite, plan, execstart, execrun, printtup), and
    `discardMessage`.
- `source/backend/optimizer/plan/planner.loup` and `util/plancore.loup`: planner teardown.
  - `standard_planner` runs `standard_planner_body` and then, in all cases including errors,
    `planner_teardown`.
  - The teardown clears the PlannerInfo / RelOptInfo back-references (parent_root, subroots, rels and
    their paths, eq_classes, and so on) that form reference cycles, which ARC never frees.
  - Built in build 1; run-checked by the harness only.

## Measured (B per statement; RSS growth over 3 x 300 rounds after 200 warm-up rounds)

| mode | main (cc2906e) | build 1 (planner teardown) |
| --- | ---: | ---: |
| empty, sync, syntax-error, ext-error | 0 | 0 |
| error (`1/0`) | 30028 | 30019 |
| undefined (table) | 9525 | 9525 |
| select1 | 46339 | 37934 |
| select-expr | 78793 | 70360 |
| select-func | 79016 | 70347 |
| select-catalog | 204136 | 176519 |
| select-table | 108376 | 102131 |
| select-index | 131277 | 120190 |
| select-join | 523815 | 486163 |
| insert | 126393 | 116813 |
| insert-rollback | 44439 | 41276 |
| update | 180065 | 167781 |
| set | 8574 | 8570 |
| show | 4920 | 4920 |
| begin-commit | 3520 | 3520 |
| multi | 45682 | 37208 |
| savepoint | 2598 | 2598 |
| ext-unnamed (P/B/E/S) | 119257 | 110665 |
| ext-parse | 20407 | 20407 |
| ext-named (B/E/S) | 11437 | 11451 |
| ext-portal | 11492 | 11487 |
| sql-execute | 22291 | 22300 |
| prepare-deallocate | 11926 | 11926 |
| connect (per connection) | 174121 | 174139 |

So the planner cycles are a small part: 8-38 KB per planned statement.

### Probe on build 1: live class instances / value blocks left per round

| mode | objects / value blocks |
| --- | --- |
| select1 | 29 / 0 |
| undefined | 8 / 0 |
| error | 25 / 1 |
| select-expr | 56 / 1 |
| begin-commit | 6 / 0 |
| set | 6 / 25 |
| ext-unnamed | 91 / 0 |
| ext-parse | 17 / 0 |
| ext-named | 7 / 0 |
| sql-execute | 16 / 0 |
| select-catalog | 150 / 3 |
| connect | about 0 objects, 2153 value blocks per connection |

Where select1's objects appear:
- Q:parse +13;
- S:analyze +6;
- S:plan +20;
- X:start +26 and X:run +5, most of which S:execPlanned frees again (−24).

Objects at about 1.3 KB of RSS each cannot explain the bytes. Most of the growth is lists and strings, which no
census counter counts.

### What it is not, and what it may be

- Micro tests in `census/` (Loup 1.36.1, libOS), all freed correctly:
  - the analyzer's downcast shapes (`let n: T = x! as T`, a loop-carried `var stmt: T = x! as T`);
  - a class holding struct fields (GucVar/GVal-like), and dropped copies of a session of 100 such
    variables;
  - replacing a struct field 1000 times.

  So the per-connection value blocks are not explained by GucVar's shape on its own.
- `build2-p2.log`, the whole-server verdicts:
  - `Result` is rejected (in `in_range_timestamp_interval`);
  - fmgr's `Datum`, compiled as `__qt201_Datum`, is rejected in `datum.loup:intArrayDatum` ("value block
    used more than once");
  - the catalog's `Datum` (catstore.loup), compiled as `__qt66_Datum`, is rejected in
    `catcache.loup:keyPart`.

  So natively no payload of `Result`, fmgr `Datum` or catalog `Datum` is ever freed
  (status/loup-asks/native-result-payload-release-disabled.md, fixed by Loup 1.36.2's per-site verdict).
  Every `Datum.Text(s)`, `Datum.Numeric(n)` and every catalog key built per lookup leaks its payload. This is
  probably a large share of the uncounted bytes, especially in select-catalog, select-join and the
  per-row paths. It cannot be fixed per site in the server: the verdict is per type for the whole program.
- Not yet examined: the exception-unwind paths (error, undefined) and the 91 objects per round of
  ext-unnamed.

## Next steps

1. Rebuild this branch. Builds 2 and 3 never completed:
   - build 2 stopped on `byteLength()` of a match-bound string, now `.length()`; it is an ASCII env value,
     already covered by native-unlowered-list-string-methods.md;
   - build 3 was cancelled while queued.

   Run `loup check` under the lock first: it will report only the two census lines above.
2. Run `session.py --repeat parse,copyraw,analyze,env,globals,plannerenv,copyquery,rewrite,plan,execstart,execrun,printtup --repeat-count 10 select1 select-catalog select-join`.
   This gives bytes per run of each phase, so the fixes can aim at the largest phases.
3. Measure `connect` with `--probe` (now with `session:end`) and check that the unregister fix removes the
   per-connection list growth. Then find what holds the remaining ~2150 value blocks per connection: probably
   the session's GucSession copy (430 GUCs × the cur/reset GVal pair, plus the constructor's discarded set).
   Try a session that ends right after startup.
4. Executor: after ExecutorEnd, check the EState ↔ PlanState cycles (es_subplanstates, es_instrumented,
   es_param_nodes, and PlanState.state ↔ ExprContext.ecxt_estate) and break them in a teardown, as the
   planner teardown does.
5. Re-measure everything on Loup 1.36.2 (the Result/Datum payload release) before going further on per-row
   string leaks.
6. Then: the README section (tests/README.md, after "Native memory leak check") with the final numbers; the
   full unit suite (JOBS=2, under the lock); diff_psql on select-basics, extended, planner and explain,
   with DIFF_PSQL_LOUPPORT 551xx.

No new Loup asks were written. The Datum/Result verdicts are already covered, and the micro tests found no new
compiler bug.
