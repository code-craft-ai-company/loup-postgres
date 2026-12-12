# Wave 13d: the error-path memory runaway (join) and the subselect timeout

Branch worktree-agent-a577d8c8452c7cbb3, merged from lead-integrate-12de, the 13a branch and main (a3faffd).
Ports 557xx, scratch $LOUP_PG_SCRATCH/wave13-error-runaway/ ($S below).

## Task 1: `select * from t, t;` then any statement

### What it is

Not a runaway in the analysis of the second statement: the FIRST error corrupts the native heap. Measured on
13a's binary ($S/variants*.txt, $S/variants.sh, 4 GB cap): after `select * from int4_tbl, int4_tbl;` (ERROR
42712 from checkNameSpaceConflicts) the next message on ANY connection kills the server, whatever it is
(`select 1`, `show`, `;`, a new connection's startup). The kernel log has `segfault ... error 4` in the
allocator (a load through a corrupted free-list word). In the join regress test, with other statements in
between, the corrupted heap instead ran the server to its 16 GB cap. A session that ends right after the error
leaves the server alive (nothing allocates the poisoned block). `(select 1) a, (select 2) a` does it too (no
relations); the same conflict raised inside a JOIN (`t join t on true`) and other errors in the second FROM item
(`xx1, nosuchtable`) do not. `loup run` (tests/unit/tcop/error_sequence_test.lpscr, interpreted) is correct.

### Root cause: loup#2648 (Loup native, raise edge)

transformFromClause did `let item = transformFromClauseItem(...); checkNameSpaceConflicts(pstate,
ps.p_namespace, item.nspace);`. The call lends `item.nspace` a count (list_retain). On the raise edge the
emitter releases the frame's bindings FIRST (`loup_arc_release(item)`: the FromItem's finalizer
`__loup_runtime_value_drop`s its list field, which frees it whatever its count) and THEN the lent count
(`__loup_runtime_list_free(item.nspace)`): a decrement into a freed block. IR of the plan runner
($S/tfc.ll, block eh_uw_5) shows the order. The JOIN path passes locals, hence no crash there.

One-file repro: $S/r3 (`loup run` `caught 2000 bad 0`, native segfault); the two workarounds in $S/r4 (native
`caught 2000 bad 0`, census 0). Loup tracker: loup#2648 (open, Release 1.36.2) is exactly this (found there on
sh.llvm; same on the libOS lane). Written up in status/loup-asks/native-raise-edge-lent-field-freed.md; nothing
filed.

### Fix

Read the field into a local before the call (`let itemNs = item.nspace;`, natively a copy): parse_clause.loup
transformFromClause, analyze.loup transformSetOperationTree (determineRecursiveColTypes(..., ltl.tl)).

tools/leakcheck/uw_scan.py IR.ll lists raise edges of this shape (a binding holding a call result released
before the lent count of one of its list fields). On the plan runner's IR (parser + planner + adt): 89 edges in
45 functions; most callees cannot raise on user input (constructors, pathBytes, numSlice, ...).

## Task 2: subselect timeout

Hashed SubPlans were run by rescanning the subquery for every evaluation ("hashed subplans are evaluated by
scanning"): `f1 in (select unique1 from tenk1 a)` inside a join filter (5 x 10,000 evaluations x 10,000 rows) and
the EXISTS-to-ANY `exists(select 1 from tenk1 k where k.unique1 = t.unique2) or ten < 0` (10,000 x 10,000) each
ran for hours. Ported ExecHashSubPlan / buildSubPlanHash / findPartialMatch / ExecInitSubPlan's hashing setup on
execGrouping's TupleHashTable (TupleMatcher gained a probe-first argument order for the cross-type operators;
execHashKeys gained get_compatible_hash_operators).

## Verification (binary $S/bin-1 = 8ea83d2, native build 102 min)

- `loup check`: exit 0 ($S/check-a.log).
- Unit: tests/unit/tcop/error_sequence_test.lpscr and hashed_subplan_test.lpscr pass interpreted (expected rows of
  the latter taken from the 19.0 reference). Full suite (JOBS=2, $S/unit-1.log): 188 passed, 1 failed, 43
  timeout of 232. The 43 time-outs all pass with `--timeout 2400` ($S/unit-1-rerun.log). The failure,
  exec_expr_test's test_exists_any, ran a hashed SubPlan over an empty catalog: the hash operators now come from
  pg_amop / pg_amproc, as upstream's do, so that test now uses the bootstrap catalog (e3277d3); 22 ok
  ($S/ut-expr.log).
- Crash variants ($S/variants-all.txt, 39 sequences): all 39 survive (13a's binary: every comma-FROM conflict
  followed by a statement killed the server). xx4.sql: completes, peak 1136 MB.
- Wire corpora: all 27 identical to the reference ($S/diff-1/), incl. the new syntax-errors block (the error
  sequence in one session) and the planner block (hashed SubPlans: NULLs, two columns, int4 vs int8, NOT IN,
  EXPLAIN VERBOSE shows `(hashed SubPlan any_1)`).
- tools/leakcheck.sh ($S/leakcheck.log): parse ok (4 KB); backend 26.9 MB/pass, numeric 83.6 MB, datetime 41.1 MB,
  float 109 KB: the same as 13a's (the known Result/Datum payload failures).
- Trial merge with main c319220 (wave 13c): clean (`git merge-tree`); no planner files changed here.

regress_each (16G cap, 900 s), "diff lines / peak MB / seconds":

| test | before (13a bin-1) | after (bin-1 here) |
|---|---|---|
| join | 5546 / 16 GB / 888 DEAD | 6267 / 1760 / 900 TIMEOUT (completes in 1293 s uncapped, peak 1851 MB) |
| subselect | 2764 / 1389 / 900 TIMEOUT | 1476 / 1463 / 21 ok |
| select | 212 / 1291 / 12 | 212 / 1292 / 15 |
| union | 535 / 1342 / 14 | 535 / 1343 / 16 |
| case | 48 / 1272 / 12 | 48 / 1273 / 12 |
| aggregates | 2017 / 1496 / 41 | 2017 / 1497 / 29 |
| window | 849 / 1428 / 19 | 849 / 1429 / 22 |
| with | 2970 / 15833 / 900 TIMEOUT | 2970 / 13025 / 900 TIMEOUT |
| errors | 20 / 1264 / 11 | 20 / 1264 / 10 |
| create_view | 146 / 1537 / 30 | 146 / 1538 / 30 |
| plpgsql | 410 / 1477 / 44 | 410 / 1477 / 47 |

Logs: $S/regress-before/, $S/regress-1/; per-statement times $S/timed-join-bin1/, $S/timed-skip-bin1/.

## Left

- join's 900 s: three statements take 1230 s of the 1293 (timed run, $S/timed-join-bin1/results/join.out), all
  planner coverage, no error path: (1) `int4_tbl t1, lateral (... tenk1 t2, lateral (select t2.ten as x offset
  0) s0 join tenk1 t3 ...)` 610 s: upstream nests an Index Scan on tenk1_unique1 (Index Cond on t2.hundred +
  t2.ten) under the lateral Result, ours seq-scans t3 under a Materialize; (2) `tenk1 a, tenk1 b join lateral
  (values(a.unique1),(-1)) ss(x)` 403 s: upstream NestLoop(a, VALUES) + Memoize over an index-only scan on b,
  ours Materialize over a nested loop that depends on a (rerun 10,000 times); (3) `t2.thousand = t1.tenthous OR
  ... = t1.unique1 OR ... = t1.unique2` 220 s: upstream turns the OR into `thousand = ANY (ARRAY[...])` as an
  index condition (group_similar_or_args), ours a join filter.
- with: `select * from v_cycle1` never ends: SEARCH/CYCLE clauses are not rewritten (rewriteSearchCycle.c,
  rewriteSearchAndCycle, is not ported), so the cycle never stops the recursion; the other SEARCH/CYCLE
  statements fail with "slot_getsomeattrs on a virtual slot with missing columns". Pre-existing, not this wave.
- loup#2648 sites outside parser/planner/adt (executor, commands, tcop, plpgsql) are not scanned: the server
  IR of this build was not kept. `LOUP_DUMP_LLVM_IR=1` build + tools/leakcheck/uw_scan.py would list them.
- Suggested CLAUDE.md rule (lead's call): natively, never pass a list field of a local that holds a call's
  result straight to a call that may raise (`f(item.list)`): read it into a local first (loup#2648).
