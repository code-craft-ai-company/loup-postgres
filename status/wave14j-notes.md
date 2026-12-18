# Wave 14j: extended statistics and statistics import

Branch `worktree-agent-af6bcd0974c000ae1`, from main 79455b9; main merged at c07a701 (bfce532), 744d51c (91d02d6, wave 14g), a7543e4 (644954b) and
c6229c7 (9078e93, wave 14h).
Scratch: `$LOUP_PG_SCRATCH/wave14-stats/` ($S below). Ports 566xx.

## State

Written:
- CREATE / ALTER / DROP STATISTICS (`source/backend/commands/statscmds.loup`): ndistinct, dependencies, mcv and
  expression statistics, IF NOT EXISTS, RENAME / OWNER / SET SCHEMA / SET STATISTICS, pg_depend rows, DROP through
  dropcmds, `\d` footer and `\dX` (pg_get_statisticsobjdef*, pg_statistics_obj_is_visible). A statistics object
  goes with its table (heap_drop_with_catalog) and with DROP SCHEMA CASCADE; ALTER COLUMN TYPE / SET EXPRESSION
  rebuild it from its definition, keeping its owner (RememberStatisticsForRebuilding, ATPostAlterTypeCleanup).
- pg_ndistinct / pg_dependencies / pg_mcv_list (JSON in and out), pg_mcv_list_items().
- ANALYZE builds the kinds (`source/backend/statistics/extended_stats*.loup`) and stores pg_statistic_ext_data;
  stxdexpr (pg_statistic[]) is a text codec (`stat_expr_codec.loup`). Partitioned tables get their relstats.
- ANALYZE of array columns (`source/backend/utils/adt/array_typanalyze.loup`): Lossy Counting most common
  elements and the distinct element count histogram (MCELEM / DECHIST slots); the selectivity of `@>`, `&&`, `<@`,
  `= ANY`, `<> ALL` uses them (mcelem_array_contained_selec ported in float32), and estimate_array_length reads the
  DECHIST average (qual order and cost of `x = ANY (column)`).
- Planner: get_relation_statistics, statext clauselist selectivity (MCV and functional dependencies, AND / OR),
  estimate_num_groups and hash bucket sizes with multivariate ndistinct, expression statistics in examine_variable.
- pg_restore/clear_relation_stats, pg_restore/clear_attribute_stats, pg_restore/clear_extended_stats with their
  warnings and errors (`source/backend/statistics/*`), reached through FmgrSession.statsImport (no import cycle).
  The relation stays pinned against ALTER TABLE while a restore runs (relcache_refcnt.loup, "cannot ALTER TABLE
  because it is being used by active queries"); ShareUpdateExclusiveLock is taken and shown in pg_locks.
- CREATE / DROP OPERATOR (`source/backend/commands/operatorcmds.loup`, `catalog/pg_operator.loup`), for the
  leakproofness tests of stats_ext.
- `pg_temp` as an explicit schema name (LookupExplicitNamespace) and the temp schema skipped by visibility checks;
  pg_backend_pid().
- Statistics access checks: examine_variable's acl_ok from all_rows_selectable (column, index expression and
  extended expression statistics), statistic_proc_security_check's proleakproof fallback, statext's leakproof
  check: a non-leakproof operator no longer sees pg_statistic values the user may not read (stats_ext's op_leak).
  object_ownercheck knows pg_operator's owner.
- ANALYZE of tsvector columns and their domains (`source/backend/tsearch/ts_typanalyze.loup`): Lossy Counting
  most common lexemes (MCELEM, texteq, default collation) replace the standard statistics; tsmatchsel uses them.
- pg_ndistinct / pg_dependencies / pg_mcv_list are binary-coercible to bytea: bytea's functions read their stored
  string (datumBytes takes a Text datum), so EXCEPT over pg_stats_ext rows works.
- Plain EXPLAIN checks the relations' permissions (upstream's ExecutorStart with EXEC_FLAG_EXPLAIN_ONLY).
- BEGIN ATOMIC bodies are planned from a copy of the stored Query; flatten_simple_union_all keeps the
  set-operation tree alive (main's workaround, see Loup asks).

Tests: `tests/unit/statistics/extstats_test.lpscr`, `tests/unit/statistics/array_typanalyze_test.lpscr`,
`tests/unit/statistics/ts_typanalyze_test.lpscr`; wire corpus `tests/compat/wire/statistics.cases` (147 cases).
tests/unit/tcop/indexes_test.lpscr expected an empty btree index at relpages 0 / reltuples -1; 19.0 gives 1 / 0
(index_create leaves the index's reltuples at palloc0's 0, so index_update_stats updates it; checked on the
reference server), which this branch implements: the expectation is corrected.

## Measurements

regress_each (native): diff lines / peak MB / seconds. Before: main 79455b9's binary (`$S/regress-before`,
`$S/sample-before`, `$S/ts-before`); after: b7, HEAD c6229c7 with main 9078e93 (wave 14h) merged (`$S/regress-b7`). Seconds depend on the machine's load.

| test                | before         | after          |
|---------------------|----------------|----------------|
| stats_ext           | 1747 / 2350 / 104 | 35 / 2439 / 158 |
| stats_import        | 2354 / 2178 / 48 | 15 / 2215 / 59 |
| join                | 3402 / 2669 / 147 | 3306 / 2554 / 177 |
| aggregates          | 1802 / 1646 / 49 | 1802 / 1662 / 65 |
| select              | 184 / 1420 / 20 | 184 / 1434 / 26 |
| subselect           | 1268 / 1618 / 37 | 1093 / 1622 / 37 |
| partition_join      | 841 / 2053 / 105 | 833 / 2015 / 97 |
| partition_aggregate | 778 / 1643 / 52 | 778 / 1655 / 47 |
| stats               | 1897 / 1526 / 73 | 1897 / 1540 / 84 |
| vacuum              | 383 / 1488 / 37 | 379 / 1494 / 31 |
| misc_functions      | 820 / 1417 / 22 | 820 / 1432 / 22 |
| opr_sanity          | 37 / 1871 / 48 | 37 / 1753 / 51 |
| psql                | 1197 / 2411 / 82 | 1189 / 2068 / 92 |
| tsearch             | 168 / 1871 / 80 | 168 / 1886 / 74 |
| tstypes             | 0 / 1405 / 25  | 0 / 1421 / 25  |
| matview             | (new in 14h)   | 6 / 1590 / 49  |

stats_ext / stats_import peak higher because they now do the work (statistics built and read); the other tests'
peaks are within the run-to-run spread (some lower after 14h's SQL-function fix). tsearch's peak was 2007 MB on
b5: lookupAttStats parsed a slot's stanumbers with float4in on every examine_variable, and each float4in call
leaks its Result's struct payload natively (about 210 bytes); a tsvector column's MCELEM slot has thousands of
numbers, so one `@@` EXPLAIN grew the server by about 848 KB. 255b903 parses a slot's numbers once (a cache keyed
by the texts): on b7 an `@@` EXPLAIN grows 116 KB, a `t < 'm'` EXPLAIN 102 KB and one with no qual 59 KB (the
general per-EXPLAIN growth, not this wave's), and tsearch peaks at 1886 MB again.

## Verification (final source: source/ identical to c6229c7, main 5f2b385 merged)

- `loup check` rc 0 (`$S/check-merge14h.log`); error_locations `--check` and import_cycles rc 0; dupfuncs: no new
  names (`$S/dup-merge14h.log`). fmgr tables unchanged by the merges (2105 implemented, `--check` clean).
- Native build b7 (`$S/postgres-b7`, `$S/build7.log`) from c6229c7, whose source/ the final tree keeps unchanged.
- Unit suite: `tools/test.sh` 183 passed, 0 failed, 72 timeouts (`$S/unit-final4.log`); the 72 rerun with
  `loup test --strict --timeout 2400`: 65 passed (`$S/rerun-final4.log`); the other 7 pass on the final files
  (`$S/ut-final9{a,b,c}.log`, timeout 4800): indexes_test (expectation corrected to 19.0), error_sequence,
  schema_types, srf, triggers (front-end workaround), viewdef_session and hash_index (2400 s was too short under
  load 17). 255 of 255 pass.
- Wire corpora: 41 of 41 identical on b7 (`$S/wire-b7.log`; alter_table rerun alone, `$S/wire-b7-at.log`, after
  its first run met a server still starting).
- regress_each on b7: the table above (`$S/regress-b7/summary.txt`), every test at or below its before count.
- Fix checks against the reference server: tssel, tssel3, newcases, tsdom, ndeq, lkc, union2, own identical
  (`$S/sql/*.b7`).

## Left

- stats_ext (35 lines, two causes; the matview hunks went with 14h): `\dX` under SET ROLE lists
  `stts_s1.stts_foo` because our search_path does not drop schemas without USAGE (namespaces.loup
  recomputeNamespacePath has no ACL_USAGE check, and the cached active path is not keyed by role); the range
  type's statistics (range_typanalyze: range_length_histogram, range_empty_frac, range_bounds_histogram).
- stats_import: eager aggregation (grouping.loup check_eager_aggregation is notYet) and range_typanalyze again
  (expression statistics of a range expression).
- A permission error raised by EXPLAIN inside a plpgsql `FOR r IN EXPLAIN ...` gets an extra `SQL statement`
  CONTEXT line: our cursor runs the utility statement when it opens it, upstream at the first fetch.
- ANALYZE of a table with a tsvector column grows the server by about 2.3 MB a run on main too (measured on main's
  binary with the tsearch data); not located.
- `pg_column_size` is not implemented (used only by my exploratory queries).

## Loup asks

- `status/loup-asks/frontend-constructor-resolves-to-builtin.md`, second case: after the 14h merge four unit tests
  (error_sequence, schema_types, srf, triggers) failed under `loup test` because the interpreter lane bound
  tsrank.loup's `DocRep()` / `QueryRep(n)` to core.math built-ins (`_host_mround`, `isInfinite`, `minInt`,
  `_host_msqrt`). No class body anywhere names a later-declared function as a value, so CLAUDE.md's cd829c7 rule
  does not cover it. Moving tsrank's classes above its functions fixed those four but broke indexes_test the
  other way round (libm_fp's `cm_sqrt` bound to tsrank's `calc_rank_and`): declaration order only moves the
  bug. Workaround: the four tests import tsrank second; source/ is unchanged. Main alone is not affected; the
  server checks, builds and runs correctly. Any later change to the module graph can bring it back elsewhere.
- No other new bug. A BEGIN ATOMIC body's UNION ALL failed natively A BEGIN ATOMIC body's UNION ALL failed natively ("unrecognized node type: 6"): the bug 14h reduced in
  `status/loup-asks/native-downcast-of-field-borrows.md` (added there as a second trigger). My copy-the-tree
  workaround was replaced in the merge by main's (a list keeps the tree alive).

## Shared files touched

catalog/heap.loup (statistics objects dropped with the table; TOAST drop guarded), utils/fmgr/datum.loup (datumBytes of a Text datum), commands/explain.loup (permission check),
catalog/index.loup
(autovacuum_enabled = false keeps the table's restored stats; an index starts at reltuples 0), catalog/namespaces.loup
(pg_temp), catalog/objectaddress*.loup, commands/analyze.loup (array typanalyze, extended statistics, partitioned
relstats), commands/tablecmds_alter.loup (statistics rebuild, pinned-relation check), commands/dropcmds.loup,
tcop/utility.loup, tcop/sqlfunc_session.loup, executor/nodeHash.loup (rescan on parameter change),
optimizer/path/clausesel.loup, optimizer/path/costsize.loup, optimizer/util/plancat.loup, optimizer/util/plannerenv.loup (statNumbers cache),
catalog/aclchk_check.loup (operator and statistics
owners), utils/adt/selfuncs_*.loup, utils/adt/regproc.loup, utils/adt/lockfuncs.loup, fmgr tables (2105
implemented after merging 14g).
