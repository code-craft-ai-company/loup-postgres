# Wave 12a: session memory growth (notes, 2026-12-10)

Goal: the native server's RSS grows with every statement and every connection; it should grow by about 0.
Branch `worktree-agent-a7b36b404c550e47f`. Scratch: `$LOUP_PG_SCRATCH/wave12-session-leaks/` (`logs/` has
every run quoted below; `base/postgres` is main's binary at cc2906e, whose source/ is main's today).

Result: the harness, the probes and a first round of fixes. Per connection, growth is down 99% (174.7 KB to
0.9 KB). Per planned statement it is down 6-19% (table below), so most of it is still there. What remains is mostly whole-program release decisions of
loup-llvm 1.36.1 that the server cannot change per site (see "What is left").

## The harness (tests/README.md, "Session-level leak check")

- `tools/leakcheck/session.py`: per-mode RSS growth over one connection (28 modes: simple query, extended
  protocol, errors, SET/SHOW, transactions, `connect`, ...). Plain runs read RSS only.
- `--repeat phase,... --repeat-count N` runs one phase of each statement N extra times
  (`LOUP_PG_LEAK_REPEAT`) and prints its bytes per run. Coarse phases in simple_query.loup (parse, copyraw,
  analyze, env, globals, plannerenv, copyquery, rewrite, plan, execstart, execrun, printtup); finer ones in
  `source/backend/tcop/leakrepeat.loup` (lex, gramtree, rawparser, pstate, planglob, subquery, createplan,
  estate, initnode, execstartonly).
- `--probe` with the binary of `--build-probe`: live objects / value blocks left per round, by probe point
  (Q:*, S:*, X:*, conn:*, session:end, R:<phase>). The census builtins (`loup_arc_live()`,
  `__loup_runtime_vobj_live_count()`) are not accepted by `loup check`, so source/ has a stub
  (`postgres.loup: censusCount` returns 0) and `tools/leakcheck/census.patch` is applied only to the copy that
  `--build-probe` builds (lead's decision). Lists and strings are not counted by any builtin
  (`loup_str_live`, `loup_coll_live`, `loup_val_live`, `__loup_runtime_arc_census_get` are undefined to the
  front end).

## Fixes on the branch

1. Connection: `ServerContext.unregister` removes the backend's pid and cancel key (they were only marked -1,
   so both lists grew by one entry per connection for the life of the postmaster).
2. Connection: `GVal` (a GUC's value, held three times by each of ~430 `GucVar`s) is a class instead of a
   struct, and `GucSession.copy()` no longer builds a full default session first (`GucSession(false)`).
   Natively in the server the struct values were never freed: 852 value blocks per `GucSession()`, 1278 per
   copy (status/loup-asks/native-struct-values-in-server-not-freed.md, not filed). `connect`: 174.7 KB per
   connection → 0.9 KB (with items 1 and 3).
3. SET: `setConfigOption` binds the new value once (`newValueFor`) instead of reassigning a `var GVal`; and
   `UnitConv` (the memory/time unit table) and datetime's `DateTkn` (datetktbl, deltatktbl) are classes:
   returning the cached `list[UnitConv]` copied its 25 structs and never freed the copies (25 value blocks
   per SET of a memory setting).
4. Planner: teardown (from the WIP commit) now covers every PlannerInfo of the call. Each `PRoot` is
   registered (`registerPlannerRoot`, plancore.loup) at its six creation sites, and `standard_planner` tears
   down the ones created since its mark, on success and on error.
5. Executor: `ExecutorEnd` ends with `EState.releasePlanStates()` (empties es_subplanstates, es_subplanExec,
   es_param_nodes, es_instrumented, the EState → PlanState references); `ExecutorStart` releases them when
   InitPlanStates throws, and execPlanned calls `ExecutorAbortTeardown` when Run/End throws.
6. CLAUDE.md rule sites: `for (t in X.relation(n).tuples)` bound first (4 sites), `var ps: PlanState =
   result!` typed (execProcnode).

   Tried and reverted:
   - 16 `let x: T = call()! as T` sites rewritten as `let r = call(); let x: T = r! as T;` (CLAUDE.md's
     "bind the call result first"). Natively the object was freed while still in use where `x` escaped the
     function: constant-folded CASE/COALESCE failed with "unrecognized node type: 0", UNION ALL with "node
     type 6", and ALTER TABLE, foreign keys, rules, triggers and views crashed the backend (wire corpora of
     the first final build, `wire-final/`). Bisected to these sites (build p1 passed, p2 failed); the revert
     passes every corpus. status/loup-asks/native-bound-cast-of-call-result-freed.md (not filed).
   - Binding `rawParser(...)` before `.tree`, and six similar `f(...).field` reads in the analyzer: no
     measurable change (raw_parser still leaves 8 KB per SELECT 1).
7. Catalog `Datum`'s list payloads: the `for` over a payload inside a match arm made loup-llvm give up releasing
   them for the whole program; moved into helpers in catcache `keyPart` (confirmed by build p2's verdicts) and
   `CatalogSlotDeformer.deform` (the next rejection p2 reported; not yet confirmed by a build).
8. `tools/leakcheck.sh` takes `LEAKCHECK_WORK` (each agent its own build directory).

## Measured

Bytes per statement (per connection for `connect`): RSS growth over 3 x 300 rounds after 200 warm-up rounds,
`session.py all`. main: `logs/session-main.txt` (main's binary); branch: `logs/session-final2.txt` (the
binary of this commit, `final2/postgres`). Run-to-run noise is a few bytes.

| mode | main (cc2906e) | branch | change |
| --- | ---: | ---: | ---: |
| empty | 0 | 0 |  |
| sync | 0 | 0 |  |
| syntax-error | 0 | 0 |  |
| error | 30019 | 30019 | +0% |
| undefined | 9525 | 9530 | +0% |
| select1 | 46339 | 37934 | -18% |
| select-expr | 78771 | 70360 | -11% |
| select-func | 79007 | 70328 | -11% |
| select-catalog | 204140 | 176551 | -14% |
| select-table | 108394 | 102154 | -6% |
| select-index | 131268 | 120199 | -8% |
| select-join | 523819 | 486163 | -7% |
| insert | 126421 | 116813 | -8% |
| insert-rollback | 44443 | 41271 | -7% |
| update | 180056 | 167772 | -7% |
| set | 8583 | 7200 | -16% |
| show | 4920 | 3600 | -27% |
| begin-commit | 3520 | 3520 | +0% |
| multi | 45684 | 37196 | -19% |
| savepoint | 2599 | 2599 | +0% |
| ext-unnamed | 119244 | 110678 | -7% |
| ext-parse | 20407 | 20412 | +0% |
| ext-named | 11451 | 11441 | -0% |
| ext-portal | 11492 | 11501 | +0% |
| ext-error | 0 | 0 |  |
| sql-execute | 22305 | 22291 | -0% |
| prepare-deallocate | 11928 | 11928 | +0% |
| connect | 174699 | 892 | -99% |

- After merging main at 1fb5e90 (wave 12b), the merged build (`logs/session-merged.txt`) gives the same
  numbers within 1.5 KB (select-index 121.7 KB), and `connect` 146 B per connection.
- `connect`: 99% less. The remaining ~0.9 KB per connection is in the postmaster's or backend's list/string
  growth that no census counts.
- The planned-statement modes: 6-19% less, from the planner and executor teardowns and the GUC fixes.
- `tools/leakcheck.sh` (`logs/leakcheck-final.log`, `logs/leakcheck-main.log`): `datetime` 188.7 MB per pass
  on main → 40.9 MB (DateTkn, item 3); `backend` 26.9 MB, `numeric` 83.5 MB and `float` 98 KB per pass are
  unchanged; `parse` passes (4 KB). README's older numbers were updated.
- Build p2, which also had the 16 cast rewrites reverted below, measured ext-unnamed 86.6 KB, ext-parse 13.5 KB
  and prepare-deallocate 8.5 KB. Those gains went away with the revert, so they probably came from objects freed
  too early, not from a real fix.

## Verification (merged with main at 1fb5e90; logs under `$LOUP_PG_SCRATCH/wave12-session-leaks/logs/`)

- `loup check`: clean (`check-merged.log`).
- Native build: `tools/build.sh` succeeds (`build-merged.log`, binary kept as `merged/postgres`).
- Unit suite, `JOBS=2 tools/test.sh`: 204 passed, 0 failed, 20 over the 300 s per-file cap on the loaded machine
  (`unit-merged.log`); those 20 rerun with `--timeout 2400`: 20 passed (`unit-merged-reruns.log`).
- Wire corpora, all 24 through diff_psql.sh (`wire-merged/summary.txt`): identical except indexes, whose 2
  lines (pg_class_oid_index relpages) are the ones wave 12b reports for main. Before the merge, all 23 matched
  main's binary (`wire-final2/` vs `wire-main/`, indexes identical to main's 24 lines).
- `tools/leakcheck.sh`: see "Measured".

## Where the bytes are (build p2, `logs/repeat-p2.txt`, `logs/probe-repeat-p2.txt`)

Bytes per run of a phase, from `--repeat` (p2 = fixes 1, 4, 5, 7 (keyPart), plus the cast rewrites reverted later; the
first final build, with items 2 and 3 added, gave the same numbers, `logs/repeat-final.txt`):

| phase | select1 | select-join |
| --- | ---: | ---: |
| parse (raw_parser) | 8056 | 40430 |
| lex alone, grammar tree alone (no actions) | 0 | 0 |
| analyze | 3514 | 63561 |
| plan | 13195 | 152655 |
| execstart (ExecutorStart) | 11328 | 221444 |
| of which ExecInitNode | 9734 | 219870 |
| execrun, printtup (p1) | ~0, 1.7 K | 237 K, 239 K (cumulative) |

- raw_parser left the whole raw tree per run (7 objects for SELECT 1, 34 for the join), although the lexer and
  the grammar alone leave nothing, and the same parse in a small native program leaves 0 bytes over 20,000 runs
  (`parsemicro/`). Binding the RawParse before reading `.tree` changed nothing. Whole-program verdict;
  not found.
- ExecInitNode's PlanState trees are still alive after ExecutorEnd and releasePlanStates (5 objects per run for
  SELECT 1, 109 for the join). No remaining cycle was found by reading execnodes (ExprContext → EState is one
  way, ExprState.parent is set only by TableFuncScan). Not found.
- The planner leaves 20 (SELECT 1) to 143 (join) objects per statement (S:plan probe) even with every root torn
  down; `subquery`/`createplan` alone
  (leakcheck_planner_phase) leave more than the whole `plan` phase, so the teardown there misses something.
- loup-llvm 1.36.1's whole-program verdicts (build p2, `LOUP_LLVM_P2_DEBUG=@`, `p2/build-p2debug.log`):
  - `Result`: rejected (`in_range_timestamp_interval`): its object and struct payloads are never freed;
  - fmgr `Datum` (`__qt201_Datum`): rejected in `intArrayDatum` ("fresh value used more than once");
  - catalog `Datum` (`__qt66_Datum`): no longer rejected in `keyPart`, now in `CatalogSlotDeformer.deform`
    (fixed on the branch, unconfirmed).
  These are status/loup-asks/native-result-payload-release-disabled.md (fixed in Loup 1.36.2, not available
  here). Attributed to it: most of the per-row growth (select-table, select-index, insert, update) and of
  execrun/printtup, which pass every value through fmgr `Datum` and `Result`.

## What is left (next steps)

1. Loup 1.36.2 (per-site Result/Datum verdict): re-measure everything before more per-site work.
2. Find what keeps PlanState trees alive after ExecutorEnd (`--probe --repeat initnode`): the largest phase of a
   join (220 KB per run).
3. The planner's remaining objects: compare `subquery` and `plan` phases' probe counts per object type (needs a
   per-class census, which libOS does not export).
4. Each verdict fix shows only the next rejection, and only after a 40-60 minute build: a small program that
   imports all of source/ and prints the verdicts would be faster.
