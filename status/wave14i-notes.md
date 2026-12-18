# Wave 14i: index access methods and their operator classes (agent 14i)

Branch `worktree-agent-a5f8fa37dc940ac05`. Scratch: `$LOUP_PG_SCRATCH/wave14-index-am`.

## What works

- GiST (`access/gist/`): build (sorted build with sortsupport, else insertion), insert with page splits
  (gistSplit / gistSplitByKey with secondary splits), plain / bitmap / index-only / ordered-by-distance scans,
  VACUUM, INCLUDE columns, EXCLUDE constraints. Operator classes: point, box, circle, polygon
  (`gistproc.loup`), range_ops and multirange_ops (`utils/adt/rangetypes_gist.loup`), inet_ops
  (`network_gist.loup`), tsvector_ops with siglen and tsquery_ops (`tsgistidx.loup`, `tsquery_gist.loup`).
- SP-GiST (`access/spgist/`): insert (choose / split / add node / picksplit), scans incl. index-only and
  ordered, VACUUM. Operator classes: quad_point_ops, kd_point_ops, box / poly quad trees
  (`geo_spgist_ops.loup`), text_ops (`spgtextproc.loup`), range_ops (`rangetypes_spgist.loup`), inet_ops
  (`network_spgist.loup`). Polymorphic opclass input types resolve to the column's type.
- GIN (`access/gin/`): entry tree, posting lists and posting trees, fastupdate pending list
  (gin_clean_pending_list, gin_pending_list_limit), VACUUM, gincostestimate. Operator classes: array_ops (no
  compare support function: the element type's btree comparator), tsvector_ops, jsonb_ops, jsonb_path_ops.
- Bitmap scans: `= ANY (array)` keys for AMs without amsearcharray (GIN, SP-GiST) run one scan per element
  combination (MultiExecBitmapIndexScan); a bitmap heap scan with no recheck quals returns every row.
- Commands: REINDEX (INDEX / TABLE / SCHEMA, CONCURRENTLY), CREATE INDEX CONCURRENTLY, DROP INDEX
  CONCURRENTLY checks, ALTER TABLE ADD CONSTRAINT ... USING INDEX, CHECKPOINT (option errors with their
  position), operator class options (siglen), ALTER INDEX ... SET / RESET with the access method's
  reloptions, amutils (pg_index_column_has_property etc.). EXCLUDE
  constraints on any AM with amgettuple (GiST, SP-GiST, btree, hash: check_exclusion_or_unique_constraint
  scans through `index_beginscan_snapshot` with a dirty snapshot).
- Pseudo-type index keys (anyrange of multirange_ops) are stored as bytes (`heaptuple.loup`
  storageKindOf), not through output functions.
- Planner: use_physical_tlist's index-only and bitmap checks, indexcol_is_bool_constant_for_query (boolean
  index columns pinned by WHERE do not block an ordering), range / multirange selectivities from ANALYZE
  histograms (`rangetypes_selfuncs.loup`, `rangetypes_typanalyze.loup`; the multirange `<@ range` estimate
  reads no length histogram, as 19.0 does).
- Heap: heap_page_prune_opt sets the visibility map only for read-only scans; an index build's scan does not
  (relallvisible stayed 0 upstream after CREATE INDEX; ours made index-only scans look cheap).
- Wire corpus `tests/compat/wire/index-am.cases`; unit tests `tests/unit/storage/{gist_ts,gist_inet,gin,
  spgist,spgist_inet,index_am_sql}_test.lpscr`, `tests/unit/commands/range_stats_test.lpscr`.

## Measurements

`tests/harness/regress_each.sh`, one test at a time. "Before" is main's binary (79455b9); "after" is build 7
(the merged branch, 30b0129). Each cell shows diff lines / peak MB / seconds. The seconds are not comparable:
the after runs had a load average of 15-20 on 4 cores, with other agents' builds and tests running.

| test | before | after |
|---|---|---|
| spgist | 40 / 1410 / 7 | 0 / 1488 / 97 |
| amutils | 192 / 2960 / 136 | 33 / 2855 / 219 (BRIN only) |
| btree_index | 4 / 2547 / 113 | 0 / 2643 / 121 |
| hash_index | 18 / 1486 / 15 | 10 / 1539 / 40 (DECLARE CURSOR) |
| create_index | 1222 / 1970 / 26 | 316 / 2066 / 100 |
| create_index_spgist | 1154 / 1642 / 11 | 0 / 1641 / 58 |
| gist | 248 / 1597 / 9 | 0 / 3635 / 145 |
| gin | 173 / 1651 / 17 | 0 / 1746 / 118 |
| tsearch | 168 / 1863 / 22 | 0 / 1922 / 61 |
| index_including_gist | 119 / 1446 / 9 | 0 / 2095 / 66 |
| brin | 265 / 2066 / 34 | 257 / 2178 / 86 |

The amutils and btree_index "before" numbers use the deps this branch gives them in regress_each.sh.

No-regression sample (diff lines, before → after): join 3402 → 3402, subselect 1268 → 1268, select 184 → 184,
aggregates 1802 → 1802, partition_prune 650 → 650, inherit 504 → 420, rangetypes 321 → 33, multirangetypes
726 → 95, jsonb 114 → 49, arrays 454 → 454, opr_sanity 37 → 37, memoize 172 → 172, inet 38 → 0. Peak memory
is 10-100 MB higher throughout. gist's peak grew from 1597 to 3635 MB, but 248 diff lines of errors used to
cut that test short.

All 40 wire corpora are identical to 19.0, including the new `index-am.cases`.

## What is left

- create_index: CREATE TABLE AS inside PL/pgSQL and matviews (14h), VACUUM FULL, CREATE TEMP TABLE ... ON
  COMMIT DROP / DELETE ROWS (needs per-session on-commit actions), CREATE STATISTICS, ALTER TABLE ... CLUSTER
  ON, pg_current_xact_id / pg_my_temp_schema, REINDEX CONCURRENTLY's "being used by active queries" check
  (CheckTableNotInUse) when a function drops an index mid-reindex.
- hash_index: DECLARE CURSOR.
- BRIN is not implemented (brin regress test).
- jsonpath GIN strategies (@?, @@) scan the whole index and recheck.
- Native: `replace_text_regexp` needed the and-guard workaround (status/loup-asks/native-and-guard-clobbers-var.md).
  Other `if (a and b) { x = ... }` sites may still miscompile in a later build.
- The heap scan always passes rel_read_only = true to heap_page_prune_opt (upstream: false for scans of a
  result relation); only the index build passes false.

## Shared files touched

Outside the AM directories and the new opclass modules:

- access: heap/heapam, heapam_handler, pruneheap (VM only when rel_read_only), vacuumlazy; index/amapi,
  genam, indexam (`index_beginscan_snapshot`); nbtree/nbtinsert; transam/xact; common/heaptuple
  (pseudo-type storage kind).
- catalog: heap (CheckAttributeType for index expressions), index.
- commands: analyze (typanalyze hooks), indexcmds (+_partition, _reindex), sequence, tablecmds (+_alter,
  _usingindex).
- executor: execIndexKeys (`operatorKey` is pub), execIndexing (exclusion on any AM), nodeBitmapHeapscan,
  nodeBitmapIndexscan, nodeIndexonlyscan, nodeIndexscan.
- optimizer: path/indxpath, path/pathkeys (`build_index_pathkeys` takes the bool-constant columns),
  plan/createplan, util/plancat_index.
- parser/parse_utilcmd; postmaster/checkpointer (`ExecCheckpoint` takes the source text); tcop/simple_query,
  tcop/utility.
- utils: adt/network, adt/regexp (and-guard workaround), adt/selfuncs_index, adt/selfuncs_misc,
  cache/relcache_index, fmgr/fmgrsession, fmgr/fmgrtab_reg (regenerated).
- tools/fmgr/gen_fmgrtab.py, tests/unit/fmgr/fmgr_test.lpscr (counts), tests/harness/regress_each.sh,
  status/loup-asks/import-cycle-type-identity-errors.md, status/loup-asks/native-and-guard-clobbers-var.md.
