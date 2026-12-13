# Wave 13e: the partition planner (partition schemes, run-time pruning, partitionwise join and aggregate)

Branch `worktree-agent-a980f5f9bfaf9c44f`, from main 5b7bfdd. Scratch: `$LOUP_PG_SCRATCH/wave13-partition-planner/`
($W below).

## State

Written:
- Partition schemes on RelOptInfo (`source/backend/optimizer/util/partinfo.loup`): part_scheme, boundinfo,
  nparts, part_rels, live_parts, all_partrels, partexprs / nullable_partexprs, the partition constraint
  (plancat.c set_relation_partition_info, find_partition_scheme, set_baserel_partition_key_exprs).
  `expand_partitioned_rtentry` fills part_rels / live_parts; `IS_PARTITIONED_REL`.
- Run-time partition pruning: make_partition_pruneinfo and the pruning steps for the initial and exec targets
  (partprune.loup), PartitionPruneInfo on Append / MergeAppend (createplan), setrefs' register_partpruneinfo
  (PlannedStmt.partPruneInfos), the executor side (`source/backend/executor/execPartitionPrune.loup`:
  CreatePartitionPruneState, ExecFindMatchingSubPlans, initial pruning at ExecInitAppend / MergeAppend, exec
  pruning when parameters change), and EXPLAIN's "Subplans Removed" (plain EXPLAIN runs the initial pruning,
  ExplainInitialPruning) and "(never executed)".
- Partitionwise join (joinrels.c try_partitionwise_join, relnode.c build_joinrel_partition_info /
  build_child_join_rel, `source/backend/optimizer/util/joinrel_part.loup`): equal bounds, and merged bounds
  (advanced partition matching, partbounds.c partition_bounds_merge for list and range:
  `source/backend/partitioning/partbounds_merge.loup`), get_matching_part_pairs for merged joins of joins;
  generate_partitionwise_join_paths. Nested loops between child relations with inner paths parameterized by
  the outer rel's top parent (`source/backend/optimizer/util/pathnode_reparam.loup`:
  reparameterize_path_by_child at create_nestloop_plan, path_is_reparameterizable_by_child in
  try_nestloop_path).
- Partitionwise aggregation, full only (planner.c create_ordinary_grouping_paths,
  create_partitionwise_grouping_paths, group_by_has_partkey in grouping.loup). PARTIAL needs partial
  aggregation (Partial / Finalize Aggregate), which the executor does not have yet: such queries keep the
  non-partitionwise plan.
- Ordered partition scans: build_partition_pathkeys and the Append (not MergeAppend) of partitions in bound
  order in generate_orderedappend_paths, get_singleton_append_subpath; cost_append's sorted branch.
- Child relations in the join planner: unique-ified child rels (create_unique_paths from the top parent's
  unique rel), Memoize over a child outer rel (hash keys from the top parent), nested loops whose inner path
  enforces join clauses (parameterization tests on top-parent relids, paramTestRelids in joinparam.loup),
  curOuterRels with the top parent in create_nestloop_plan.
- The optnodes mutators (and nodeFuncs.flatCopy) make IndexClause nodes, which makeNodeOfTag does not: before,
  translating an IndexPath's indexclauses force-unwrapped None ("panic: reached an `unreachable`
  expression", the server died) on every partitionwise nested loop over an inner index scan.

Native bug found (status/loup-asks/native-var-from-param-reassigned-some.md): `var a = param; ... a =
Some(relabel_of(param))` made the RelabelType its own argument, so every partition with a varchar key
(relabeled to text in its constraint) crashed the server on INSERT or pg_get_partition_constraintdef
(stack overflow). This predates the wave (main has it too) but partition_prune reaches it now that varchar
opclasses resolve. Fixed in partbounds.loup (partKeyOperand); a scan for `var x = <optional param>; ... x = Some(` finds 11 other functions
(finalize_plan, pull_up_subqueries_recurse, bms_add_range, evalNode, ExplainPreScanNode, transformTargetEntry,
transformAssignmentIndirection, concatList, extractRemainingColumns, addTargetToSortList,
addTargetToGroupList), not changed: the corruption needs the new value to hold the parameter's object.

New modules: partinfo.loup, joinrel_part.loup, pathnode_reparam.loup (optimizer/util), allpaths_append.loup
(optimizer/path: add_paths_to_append_rel and its helpers moved out of allpaths.loup to break the import
cycle joinrels -> allpaths), execPartitionPrune.loup (executor), partbounds_merge.loup (partitioning).

Shared planner files touched (kept minimal): relnode.loup (build_simple_rel calls
set_relation_partition_info), joinpath.loup (child joins: PATH_PARAM_BY_PARENT, top-parent relids in
try_nestloop_path and add_paths_to_joinrel), createplan.loup (prune info; the nestloop reparameterization),
plancore.loup (PlannerHooks.appendRelPaths, used by grouping.loup, which cannot import allpaths_append),
planner.loup, setrefs.loup, explain.loup, grouping.loup, allpaths.loup; later costsize.loup (cost_append
sorted branch), joinparam.loup (paramTestRelids), memoize.loup (one line: the top parent's relids for a child
outer rel), uniquepaths.loup (child rels), optnodes.loup / nodeFuncs.loup (IndexClause in the mutators).

## Measurements

regress_each diff lines (before = main 5b7bfdd build, after = this branch's final build; $W/regress-before,
$W/regress-final):

| test | before | after |
|---|---|---|
| partition_prune | 2212 | 770 |
| partition_join | 4167 | 918 |
| partition_aggregate | 1202 | 812 |
| partition_info | 34 | 34 |
| inherit | 769 | 603 |
| join | 6168 (timeout at 900 s) | 7431 (timeout at 900 s, under heavier load); output identical to before's over the part both reached |

join with a 2700 s timeout ($W/regress-final-join): 5281 diff lines, then the server dies (16 GB) on
`delete from xx1 using (select * from int4_tbl where f1 = x1) ss;`, the error-path memory runaway 13d is on.

After merging main 655d75a (13b; unit suite 182 + 50 rerun passed, 0 failed), $W/regress-merged: partition_prune 770, partition_join 918,
partition_aggregate 812, partition_info 34, inherit 556; all 28 wire corpora identical ($W/wire_merged.log).

All wire corpora identical (diff_psql, each corpus with a fresh reference cluster: sharing one reference
cluster across corpora changes the physical order of catalog rows, and partitioning's `ORDER BY 1::text, 2`
trigger listings then differ on ties).

## Left

- Partial partitionwise aggregation (needs AGGSPLIT_INITIAL_SERIAL / FINAL_DESERIAL in nodeAgg): most of
  partition_aggregate's remaining diff (Partial / Finalize Aggregate, Group under Merge Append).
- Whole-row references to inheritance children (ConvertRowtypeExpr in adjust_appendrel_attrs and setrefs):
  partition_join and partition_aggregate queries that use `t1` as a row.
- FULL JOIN clauses against constant equivalence classes (reconsider_full_join_clause, equivclass.loup; join
  planner, left to 13d's area), TABLESAMPLE, eager aggregation, parallel scans.
- Hash partition bound merging (upstream does not merge hash bounds either: only equal ones join).
