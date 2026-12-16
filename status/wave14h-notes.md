# Wave 14h: SQL function call-site state (the per-call leak), materialized views, CREATE TABLE AS

Branch `worktree-agent-abe7ecdfa18ae933b`, from main dcc00d9 (main has not moved since). Scratch:
`$LOUP_PG_SCRATCH/wave14-sqlfunc-matview/` ($S below).

## 1. The per-call leak of non-inlined SQL functions

### What leaked

Every call of a non-inlined SQL function ran the body through a fresh `ExecutorStart` / `ExecutorEnd` (and,
for bodies the 14f plan cache does not cover, a fresh parse / rewrite / plan). Natively each executor start
left ~12 KB behind (one statement) and a two-statement body ~160 KB (the second statement was planned on every
call). A probe of the pieces showed the EState and plan-state objects themselves are freed; what stays is list
storage of the per-query structures, which no single fix in the executor removed. So the fix avoids starting
executors per call, as upstream's fcache does (functions.c keeps the plans and the execution state in
`fn_extra` for the life of the call site).

### The fix: per-call-site state (`SqlFunctionSite`, tcop/sqlfunc_session.loup)

- fmgr marks the FmgrInfo of a SQL-language function (`fn_issql`). When execExpr builds a call of one inside an
  executor started by `ExecutorStart` (EState `es_managed`), the FunctionCallInfo gets the EState's
  `SqlCallSiteList`. The first scalar call creates the site (`FmgrSession.newSqlCallSite`, overridden by
  `StatementFmgrSession`), registers it in the list, and hangs it on the FunctionCallInfo (`fc.sqlSite`, the
  `fn_extra` of upstream). ExecutorEnd, ExecutorAbortTeardown and a failed ExecutorStart shut every site of
  the EState down (last added first).
- The site analyses, rewrites and plans each body statement when the first call reaches it (as upstream:
  each statement sees what the ones before it did) and keeps the plans. A SELECT whose plan locks no rows, has
  no data-modifying CTE, and whose plan nodes all recompute on a rescan (Result, SeqScan, IndexScan,
  IndexOnlyScan, BitmapHeapScan/BitmapIndexScan, Limit, NestLoop, Agg, Sort, Material, Hash, HashJoin,
  SubqueryScan) also keeps its started executor: later calls overwrite the parameter values in place in the
  site's ParamListInfo and run `ExecutorRestart` (initplans' execPlan markers restored, every subplan marked
  stale, a changed parameter set on every node so each rescans lazily, done flags reset) then `ExecutorRun`
  with count 1 into a scalar receiver. Other statements (DML, utility, SELECT with other nodes) start an
  executor per call from the kept plan.
- The kept state is dropped (executors ended, plans forgotten) when the catalog generation, the user, the
  search path or the active snapshot (a new push serial in snapmgr, `ActiveSnapshotSerial`) changes, and after
  an error in the body (`dropStateQuietly`, then the error gets the usual "SQL function ... statement N"
  context). A recursive call (`busy`) and non-scalar results (composite, RECORD, set-returning) take the old
  path; so do calls outside an ExecutorStart'ed executor (planner constant folding, PL/pgSQL expressions).
- Utility statements in SQL function bodies now run (ProcessUtility with the statement's UtilityContext:
  select_into's `make_table`, `CREATE TABLE AS` in a function).

### Measurements (native, `$S/sqlfleak.py`, 3 runs of 3000 calls on one connection; leak-main.txt / leak-b1.txt;
build 4 on the merged source, leak-b4.txt, is within 2% of build 1 on every line)

| Loop | before | after |
|---|---|---|
| one-statement function, `count(lk1(g))` | 12,404 B/call, 0.76 s/run | 149 B/call, 0.04 s/run |
| two-statement function | 164,195 B/call, 8.20 s/run | 165 B/call, 0.07 s/run |
| inlined function (reference) | 119 B/call | 117 B/call |
| INSERT + SELECT body (300 calls) | 289,756 B/call, 2.73 s/run | 31,858 B/call, 0.69 s/run |
| PL/pgSQL function (not in scope) | 3,706 B/call | 3,706 B/call |
| set-returning SQL function (old path) | 14,609 B/call | 14,595 B/call |
| `count(*) FROM information_schema.columns` | 27,157 KB/run | 26,917 KB/run |
| `information_schema.views` | 1,528 KB/run | 1,514 KB/run |

The growth per call of a scalar SQL function is now that of an inlined one. The DML body still starts an
executor per call for its INSERT (~12 KB each, plus the row).

### information_schema: not the SQL functions

The information_schema growth did not move, and probing it (`$S/sqlprobe.py`, probe1-4.txt) shows why: it is
per scanned row, not per function call. `SELECT count(*) FROM pg_attribute` alone grows 450 KB a run; a
table of 1000 rows with a 1500-byte text column grows 4.6 MB per `count(*)` (≈3× the text per row) but
115 KB when a qual rejects every row, and 100,000 int rows grow 74 KB. So every varlena value deformed from a
scanned row stays allocated natively: the known "payload of a Datum is never freed" limitation
(status/loup-asks/native-result-payload-release-disabled.md). Plain `count(*)` deforms every column because
nodeAgg's `fetchInput` calls `slot_getallattrs` on each input row (upstream does not); hash joins, sorts and
`ExecCopySlot` deform all columns too. The SQL functions of the information_schema views
(`_pg_char_max_length` etc.) add ~400 B a call on top. Fixing the payload release (Loup) or deforming lazily in
Agg / Hash / Sort would be the next steps; neither is done here.

## 2. Materialized views and CREATE TABLE AS

- CREATE MATERIALIZED VIEW [IF NOT EXISTS] ... [WITH [NO] DATA] (createas.loup, matview.loup): relkind 'm'
  (DefineRelation's `matview`), its query stored as the "_RETURN" rule (DefineQueryRewrite), populated by
  `RefreshMatViewByOid` as the owner in a security-restricted operation; transformCreateTableAsStmt's checks
  (temporary objects, $n parameters). `relispopulated` is false for a new matview until filled.
- REFRESH MATERIALIZED VIEW [CONCURRENTLY] [WITH [NO] DATA]: the checks of RefreshMatViewByOid / ExecRefreshMatView
  (not a matview, CONCURRENTLY + unpopulated, CONCURRENTLY + WITH NO DATA, no usable unique index with its
  hint, MAINTAIN privilege). Without CONCURRENTLY: new storage (RelationSetNewRelfilenumber), rows inserted
  frozen, indexes rebuilt (a duplicate is the unique index's error). CONCURRENTLY diffs in memory instead of
  upstream's temporary table and SQL: duplicate rows without nulls → 21000 with the row; old rows whose image
  no new row has are deleted, unmatched new rows inserted with their index entries; unchanged rows keep their
  ctid.
- Scans of an unpopulated matview: 55000 "has not been populated" (ExecOpenScanRelation, skipped under
  EXPLAIN-only / WITH NO DATA); row locks: 42809 "cannot lock rows in materialized view"; DML: "cannot change
  materialized view". DROP MATERIALIZED VIEW (RemoveRelations) and CREATE INDEX on a matview (DefineIndex
  refused relkind 'm') are new; ALTER ... SET SCHEMA / RENAME, \d+, pg_matviews and dependency descriptions
  already handled relkind 'm'.
- CREATE TABLE AS / SELECT INTO run through `ExecCreateTableAs` from simple_query and from ProcessUtility
  (SQL / PL/pgSQL bodies). EXPLAIN [ANALYZE] CREATE ... WITH NO DATA plans but does not run ("never
  executed"). COPY (SELECT INTO) is refused as upstream. PL/pgSQL RETURN QUERY refuses a statement that returns
  no rows ("SELECT INTO query does not return tuples", SPI's must_return_tuples).
- REFRESH of a UNION ALL matview failed natively with "unrecognized node type: 6": flatten_simple_union_all's
  downcast of `parse.setOperations` holds no reference, and for a query read from pg_rewrite clearing the
  field freed the tree (pullup.loup keeps it in a list until the leaves are pulled up; Loup repro
  status/loup-asks/native-downcast-of-field-borrows.md, new CLAUDE.md rule).
- DROP SCHEMA ... CASCADE of a schema holding a table with a TOAST table and a view or matview failed with
  "cache lookup failed for relation N" (already on main; create_index's `schema_to_reindex` reaches it now that
  its matview is created): the TOAST table, an internal dependent, could be deleted on its own before its
  table, whose heap_drop_with_catalog then looked it up. heap.loup skips a TOAST table that is gone.

## Results (regress_each, one test at a time; diff lines / peak MB / s)

Before = main dcc00d9; after = build 4 (this branch merged with main 79455b9, wave 14d included: the ~25 MB
higher peak of every test comes with 14d's text search catalogs; s vary with the machine's load).

| test | before | after |
|---|---|---|
| matview | 763 / 1393 / 18 | 6 / 1592 / 27 |
| select_into | 49 / 1365 / 16 | 0 / 1391 / 15 |
| updatable_views | 126 / 2149 / 76 | 126 / 2173 / 73 |
| create_function_sql | 474 / 1522 / 25 | 435 / 1549 / 26 |
| rangefuncs | 603 / 1474 / 32 | 603 / 1500 / 29 |
| triggers | 71 / 1716 / 74 | 67 / 1740 / 74 |
| plpgsql | 155 / 1602 / 56 | 147 / 1626 / 72 |
| create_am | 488 / 1976 / 59 | 458 / 2015 / 59 |
| create_view | 138 / 1620 / 35 | 129 / 1649 / 42 |
| rules | 267 / 1640 / 36 | 267 / 1664 / 34 |
| insert | 162 / 1704 / 42 | 162 / 1731 / 41 |
| update | 203 / 1489 / 26 | 203 / 1515 / 25 |
| sysviews | 190 / 1369 / 14 | 190 / 1398 / 12 |
| misc_functions | 826 / 1386 / 16 | 826 / 1412 / 13 |
| polymorphism | 797 / 1441 / 24 | 797 / 1467 / 21 |
| rowtypes | 680 / 1458 / 22 | 680 / 1483 / 20 |
| with | 164 / 1555 / 21 | 164 / 1580 / 21 |

matview's 6 lines are DROP OWNED BY (not implemented) and the DROP ROLE that fails after it. Lines that are new
against before: create_am (its create_index part) shows the REINDEX section's output that the missing matview
used to cut short; sysviews' pg_timezone_abbrevs queries now get past the planner to "pg_timezone_abbrevs_zone
is not implemented" instead of "unrecognized node type: 6" (same count); create_view's DROP SCHEMA now succeeds
(two "cache lookup failed" errors gone), so its NOTICE counts 80 objects where upstream counts more.

## Left

- matview: DROP OWNED BY (DropOwnedStmt is not implemented), RestrictSearchPath during a refresh, the
  statistics counters.
- information_schema growth: see above (Datum payloads; Agg's deform-all).
- EXPLAIN ANALYZE of a bitmap heap scan lacks "Heap Blocks: exact=N" (seen while writing the corpus).
- Site state for set-returning and composite SQL functions (they still start an executor per call).

## Verification (final source: main 79455b9 merged, 181d7a2; later merges of main changed only status/)

All logs under `$LOUP_PG_SCRATCH/wave14-sqlfunc-matview/`.
- `loup check` rc 0 (check4.log). fmgr tables regenerated after the merge: unchanged (this wave adds no
  built-ins); fmgr_test counts already 3149 / 2048.
- Native build 4 rc 0 (build4.log; binary postgres-b4).
- tools/test.sh (lints included): 183 passed, 0 failed, 66 timeouts (unitall3.log, beside native builds); the 66
  rerun with `loup test --strict --jobs 2 --timeout 2400`: 66 passed (unitall3-rerun.log).
- Wire corpora on build 4: all 39 identical (after-b4.log, wire-b4-*.txt), textsearch and matview among them.
- regress_each on build 4: the table above (regress-b4/, regress-b4b/ for matview and select_into, whose first
  server start timed out while initdb took 25 s on the loaded machine).
- Leak on build 4: leak-b4.txt (one-statement 148 B/call, two-statement 163 B/call).
- dupfuncs: 194 entries, no new duplicate (dup-final.txt).
- Loup repro built natively: repro1/ prints "tag 6 (expected 20)", `loup run` "tag 20".

## Shared files touched

fmgr.loup, fmgrapi.loup, fmgrsession.loup (SqlCallSite / SqlCallSiteList), execnodes.loup (EState fields,
EXEC_FLAG_WITH_NO_DATA), execMain.loup (ExecutorStart's `trackNodes` / `eflags`, ExecutorRestart,
ExecutorEndQuietly, CheckValidRowMarkRel for matviews), execExpr.loup, execProcnode.loup, nodeSeqscan.loup
(`scanRelid` is pub safe now), nodeModifyTable.loup, snapmgr.loup (ActiveSnapshotSerial), tablecmds.loup
(DefineRelation `matview`, DROP MATERIALIZED VIEW), tablecmds_truncate.loup (reindex_relation pub), heap.loup
(relispopulated), view.loup (helpers pub), indexcmds.loup, explain.loup, copy.loup, utility.loup
(UtilityContext.plannerEnv, CTAS / REFRESH), simple_query.loup, pullup.loup, pl_exec.loup, pl_exec_stmts.loup.
