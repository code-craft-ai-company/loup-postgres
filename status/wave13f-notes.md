# Wave 13f: join and with (slow statements, SEARCH / CYCLE)

Branch `worktree-agent-a7691f63e53a2d592`, from main 5b7bfdd. Scratch: `$LOUP_PG_SCRATCH/wave13-join-cycle/`
($W below). Before binary: 13d's (8ea83d2), copied to `$W/bin-13d`.

## Why join was slow (1293 s uncapped)

- (a) 610 s, the lateral Result / tenk1_unique1 statement: not a planner bug. `regress_each.sh` ran only
  `test_setup join`, and tenk1's indexes come from `create_index` (an earlier schedule group), so every index
  plan in join.out became a seq-scan nest loop. With `test_setup create_index join` the plan is upstream's and
  the statement takes under a second. `regress_each.sh --setup "create_index"` now runs extra setup tests.
- (b) 403 s (865 s with the indexes), `tenk1 a, tenk1 b join lateral (values(a.unique1),(-1)) ss(x) on ...`:
  create_material_path dropped its subpath's param_info, so the {b, VALUES} join (parameterized by a through
  the lateral VALUES) looked unparameterized and was put under a Materialize as the inner side of a plain nest
  loop. Upstream copies param_info (pathnode.c create_material_path); with it the plan is upstream's Nested
  Loop / Values Scan / Memoize / Index Only Scan.
- (c) 220 s (28 s with the indexes), the OR-to-SAOP statement: the plan was already upstream's (Index Cond:
  thousand = ANY (ARRAY[...])); the time was the btree scan of an "= ANY" key, which started at the smallest
  element and read every entry up to the largest. The scan now runs one descent per array element (as
  upstream's array-key advancement re-descends), in index order, forward and backward, and marks/restores the
  element (nbtsearch.loup, nbtutils.loup bt_leadingArrayKey / bt_startBoundElem / bt_checkkeysElem).

## with

- rewriteSearchCycle.c ported (source/backend/rewrite/rewriteSearchCycle.loup), called from fireRIRrules for
  every CTE with a SEARCH or CYCLE clause, as upstream's fireRIRrules does at its start.
- Record comparison and hashing (rowtypes.c record_eq/ne/lt/gt/le/ge, btrecordcmp, record_larger/smaller,
  hash_record), wired in fmgr (gen_fmgrtab.py now keeps the record and _record pseudo-type opclass procs) and
  typcache (a composite type uses record's procs).
- random() (pseudorandomfuncs.c drandom, on common/pg_prng).
- A first temp table whose foreign key references itself: the FK's ALTER TABLE ran with the statement's search
  path, computed before pg_temp_N existed ("relation does not exist"); utility.loup adds the temp namespace
  (upstream: InitTempTableNamespace invalidates the search path).
- Row comparisons `ROW(a, b) < ROW(c, d)` (RowCompareExpr) execute: EEOP_ROWCOMPARE_STEP / FINAL
  (execExpr.c ExecInitExprRec T_RowCompareExpr, execExprInterp.c), with the opfamily's BTORDER_PROC
  (execCompare.loup rowCompareComparator). Before: "unrecognized node type: 37".
- A recursive CTE nested in another's recursive term (`with recursive q as (... union all (with recursive x as
  (... select * from q ...)))`): x's subplan is initialized before q's RecursiveUnion, so its WorkTableScan of
  q failed "WorkTableScan without its RecursiveUnion". It now finds the RecursiveUnion at the first execution
  (as upstream does) and takes its scan type from the CTE's range table entry.
- Data-modifying WITH statements ran only as far as the query read them: `WITH t AS (INSERT ...) SELECT 1`
  inserted nothing, `... SELECT * FROM t LIMIT 1` one row. ExecInitModifyTable now lists the ModifyTables
  that do not set the tag (es_auxmodifytables) and ExecutorEnd runs them to completion first
  (ExecPostprocessPlan). Only the statement's own ModifyTable counts into es_processed (upstream's
  `if (canSetTag) es_processed++`): `WITH t AS (INSERT ... 2 rows) INSERT ... 2 rows` said INSERT 0 4.

## Shared planner files touched

- source/backend/optimizer/util/pathnode.loup: one line (create_material_path copies param_info).
- Executor (not planner): execMain.loup (ExecPostprocessPlan), execnodes.loup (es_auxmodifytables),
  nodeModifyTable.loup (canSetTag), nodeWorktablescan.loup.

## Measurements

regress_each, diff lines / peak MB / seconds, machine load average ~18 on 4 cores throughout. "main" is
main 5b7bfdd's binary (13c's build6), the fair baseline; "13d" is the 13d WIP binary the first baseline used.
"final" is this branch before merging main (b722900), "final + 13b" after merging main 655d75a
(4ca3e0a); both built natively.

| test | 13d | main | final | final + 13b |
|---|---|---|---|---|
| join | 4974 / 1851 / 919 ok | 5281 / - / 1579 DEAD | 5101 / - / 615 DEAD | 5101 / - / 414 DEAD |
| join, `--setup create_index` | 3953 / 2399 / 918 ok | 4402 / - / 959 DEAD | 4206 / - / 136 DEAD | 4206 / - / 89 DEAD |
| with | 2975 / 16G / 1038 OOM | 2975 / 16G / 1702 OOM | 455 / 1443 / 37 ok | 455 / 1455 / 19 ok |
| subselect | 1476 / 1463 / 26 | 2761 / 1401 / 1800 TIMEOUT | 2745 / 1403 / 1800 TIMEOUT | 1393 / 1496 / 1706 ok |
| select_parallel | 1480 / 1568 / 18 | 1480 / 1573 / 27 | 1480 / 1575 / 28 | 1480 / 1589 / 21 |
| aggregates | 2017 / 1497 / 30 | 1928 / 1504 / 67 | 1896 / 1506 / 72 | 1896 / 1521 / 52 |
| union | 535 / 1343 / 18 | 405 / 1348 / 19 | 325 / 1351 / 23 | 325 / 1364 / 19 |
| limit | 437 / 1309 / 16 | 437 / 1314 / 20 | 383 / 1320 / 18 | 383 / 1331 / 16 |
| create_view | 146 / 1538 / 38 | 146 / 1542 / 59 | 146 / 1544 / 54 | 138 / 1565 / 40 |
| rowsecurity | 5115 / 1453 / 36 | 5062 / 1474 / 44 | 5062 / 1476 / 49 | 5062 / 1494 / 39 |

- join DEAD on main and here: `delete from xx1 using (select * from int4_tbl where f1 = x1) ss` (join.out
  line 11716 of 12513) crashes the server; 13d fixes it (raise-edge double free in transformFromClause,
  loup#2648), so join runs to the end once 13d is merged. Up to there it takes 615 s here against 1579 s.
- subselect TIMEOUT on main and here (it finished in 1706 s, just under the cap, after the merge): the nested
  IN statement (`case when f1 in (select unique1 ...)`) needs 13d's hashed SubPlans; main's binary takes
  over 300 s on it alone (checked with a 10000-row copy).
- Timed join with indexes (`rtimed.sh ... test_setup create_index join`, statements up to the crash): the
  lateral VALUES statement 865 s -> 2.2 s, the OR-SAOP count 28.6 s -> 0.6 s; all 944 statements 42 s.

## Left

- Memoize has no cache (every lookup misses); EXPLAIN ANALYZE's Hits/Misses line is only in memoize.out.
- join's remaining errors are planner gaps owned elsewhere (FULL JOIN against constant ECs, child join
  implied equalities, PlaceHolderVar index operands, eager aggregation, row marks, parallel scans, GEQO, ...).
- with: record constants are not folded (EXPLAIN shows `ARRAY[ROW(1)]` for upstream's `'{(1)}'::record[]`, three
  plans) and whole-row Vars of type record do not execute (6 statements): both need anonymous record typmods
  (assign_record_type_typmod / BlessTupleDesc), not ported. Also MERGE (7), window run conditions (2), eager
  aggregation, ON CONFLICT over a pulled-up subquery, MULTIEXPR sub-selects.
- The temp namespace is pg_temp_<pid> here, pg_temp_<proc number> upstream (VERBOSITY verbose's SCHEMA NAME).

## Verification (HEAD 4ca3e0a = this branch + main 655d75a)

Logs under `$LOUP_PG_SCRATCH/wave13-join-cycle/`.
- `loup check`: rc 0 (check-merge.log).
- Native build of 4ca3e0a: rc 0 (build3.log), copied to bin-merged.
- `tools/test.sh`: 179 passed, 0 failed, 54 timeouts (unit-merged.log); the 54 rerun with
  `loup test --strict --jobs 2 --timeout 2400`: 54 passed (unit-rerun2.log).
- Wire corpora, every tests/compat/wire/*.cases, each on a fresh reference cluster: 30 of 30 identical
  (wire-merged/summary.txt).
- regress_each: merged.txt (table above).
- tools/leakcheck/dupfuncs.py: no new duplicate names (dup-merged.txt).
- No new Loup bugs found. join's crash is loup#2648, fixed on 13d's branch.
