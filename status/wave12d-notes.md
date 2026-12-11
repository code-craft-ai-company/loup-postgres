# Wave 12d: declarative partitioning (E10.17, parts of E08.2 / E08.7)

Branch `worktree-agent-a0f224ce8ac200780`. Scratch: `$LOUP_PG_SCRATCH/wave12-partitioning/`.

## State

Written:
- increment 1: CREATE TABLE ... PARTITION BY / PARTITION OF (catalogs, \d+, pg_get_partkeydef, pg_get_expr of
  bounds, pg_get_partition_constraintdef, the bound errors);
- increment 2a: INSERT tuple routing (no UPDATE row movement yet);
- increment 3: planner expansion of partitioned tables in bound order, and plan-time pruning (partprune.c);
- increment 4a: ATTACH / DETACH PARTITION (incl. CONCURRENTLY / FINALIZE errors), default partitions and
  their revalidation on CREATE ... PARTITION OF and ATTACH;
- increment 4b: partitioned indexes (relkind 'I'): CREATE INDEX on a partitioned table (clones or attaches
  matching indexes of the partitions, recursing into sub-partitioned ones), ON ONLY (invalid until every
  partition has one), unique / primary key partition-key check, constraints with conparentid and PARTITION
  dependencies, clones for CREATE TABLE ... PARTITION OF and ATTACH, DETACH, ALTER INDEX ... ATTACH PARTITION
  with validatePartitionedIndex, DROP of partitioned / partition indexes;
- pg_partition_tree, pg_partition_root, pg_partition_ancestors, satisfies_hash_partition.

Fixed on the way: EXPLAIN of a grouping set () (commit 763114d; it ran the native server out of memory, which
killed partition_aggregate); a native miscompile of an `and` chain in dropInheritanceDependents that let
DROP TABLE drop a table a rule of another table depends on (status/loup-asks/native-and-chain-call-evaluated.md,
worked around with nested ifs).

New modules:
- `source/backend/utils/cache/partcache.loup`: PartitionKey (RelationGetPartitionKey) from pg_partitioned_table,
  with the support functions (btree order proc / hash extended proc) ready to call (`callSupport`).
- `source/backend/partitioning/partbounds.loup`: PartitionBoundInfo / PartitionDesc (bound order, default and
  null indexes), the bound comparisons and binary searches, partition hashing, get_partition_for_tuple, the
  partition constraint expressions (get_qual_from_partbound, RelationGetPartitionQual with the ancestors'),
  map_partition_varattnos, satisfies_hash_partition's hashing.
- `source/backend/partitioning/partprune.loup`: plan-time pruning (gen_partprune_steps_internal,
  match_clause_to_partition_key for Const operands, boolean partitioning, get_steps_using_prefix,
  get_matching_hash/list/range_bounds, the combine steps, default-partition refutation with the partition qual
  of a sub-partitioned table). No run-time pruning (Params / exec-time steps).
- `source/backend/commands/tablecmds_partition.loup`: transformPartitionSpec / ComputePartitionAttrs /
  StorePartitionKey, transformPartitionBound (+ range bounds, validateInfiniteBounds, bound values),
  check_new_partition_bound, StorePartitionBound, update_default_partition_oid, check_default_partition_contents.
- `source/backend/commands/indexcmds_opclass.loup`: ResolveOpClass moved out of indexcmds (import cycle).
- `source/backend/commands/indexcmds_partition.loup`: an index's definition read back from the catalogs and
  moved to a partition's columns (generateClonedIndexStmt), CompareIndexInfo, IndexSetParentIndex,
  ConstraintSetParentConstraint, the unique-index partition key check.
- `source/backend/executor/execPartition.loup`: PartitionTupleRouting / PartitionDispatch (ExecFindPartition,
  FormPartitionKeyDatum, the failing-key description), row conversion maps, PartitionCheckState, the
  validation scan of ATTACH / default partitions (relationRowsViolateQual).

Changed: heap.loup (relkind 'p' without storage; partitions' AUTO dependency on the parent; drop clears
partdefid / deletes pg_partitioned_table; CreateConstraintEntry's conparentid), index.loup (partitioned
indexes without storage, pg_inherits row and PARTITION dependencies of a partition index),
dependency_delete.loup (findDependentObjects' PARTITION_PRI / PARTITION_SEC and reportDependentObjects' check),
pg_inherits.loup (get_partition_parent / ancestors), tablecmds.loup (DefineRelation wiring, MergeAttributes for
partitions, DROP of partitioned tables and their partitions, partition indexes), tablecmds_alter.loup
(ATTACH / DETACH, CreateInheritance / RemoveInheritance), indexcmds.loup (DefineIndex on partitioned tables,
ALTER INDEX ... ATTACH PARTITION), utility.loup (index clones of a new partition, DETACH CONCURRENTLY outside a
transaction block), ruleutils.loup (PartitionBoundSpec deparse, pg_get_partkeydef_worker,
pg_get_partition_constraintdef, session hooks), ruleutils_fmgr / fmgrsession / partitionfuncs (pg_partition_root
/ ancestors, satisfies_hash_partition), nodeModifyTable.loup (routing, ExecPartitionCheck on a partition, failing
rows in the root's layout), inherit.loup / plancat.loup / allpaths.loup (expand_partitioned_rtentry in bound
order with pruning, ONLY on a partitioned table is a dummy rel).

## Not done yet

- UPDATE / DELETE on a partitioned table (inherited UPDATE / DELETE needs several result relations in
  ModifyTable; inherit.loup throws notYet), row movement, ON CONFLICT on partitioned tables.
- run-time pruning, partitionwise join / aggregate, part_scheme on RelOptInfo; partitioned indexes are not in
  the planner's indexlist of the partitioned table (unique proofs).
- COPY FROM into a partitioned table.
- CREATE TABLE ... LIKE (not supported at all yet; the `indexing` test uses it a lot).
- triggers and foreign keys cloned to partitions (ATTACH refuses a parent with row triggers or foreign keys).
- exclusion constraints on partitioned tables; REINDEX of partitioned indexes; partitioned materialized views
  and partitioned indexes in partition_info's views.
- planner gaps the partition tests reach: "inheritance in a pulled-up subquery", "implied equalities for child
  relations", "join implied equalities for child relations", run-time pruning of a MergeAppend.

## Verification

Scratch is `$LOUP_PG_SCRATCH/wave12-partitioning/`. Native build3 (commit cdbb4b7's source) is
`postgres-build3`.
- `loup check`: rc 0 (logs/check5.log). error_locations --check, import_cycles and dupfuncs show nothing new.
- Unit suite (`JOBS=2 tools/test.sh`, logs/unit-all.log): 185 passed. Timeouts were rerun with
  `--timeout 900` (logs/unit-rerun.log) and the rest in logs/unit-rerun2.log.
- Wire corpora on build3 (wire-build3/summary.txt): partitioning.cases is identical to the reference
  (286 cases). Every other corpus is identical except indexes' known pg_class_oid_index line, the same as main.
- pg_regress, one test at a time (regress_each.sh). Main's binary is in regress-main/ and build3 in
  regress-final/; the numbers are diff lines:

  | test | main | wave 12d |
  |---|---|---|
  | create_table | 1130 | 238 |
  | alter_table | 2491 | 1931 |
  | insert | 1559 | 473 |
  | update | 1171 | 794 |
  | partition_prune | 6367 | 2763 |
  | partition_join | 6593 | 4804 |
  | partition_aggregate | 1758 | 1304 |
  | partition_info | 378 | 34 |
  | indexing | 2594 | 864 |
  | inherit | 2580 | 1818 |
  | foreign_key | 3021 | 2370 |
  | hash_part | 166 | 0 |
