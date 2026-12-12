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
  order in generate_orderedappend_paths, get_singleton_append_subpath.

New modules: partinfo.loup, joinrel_part.loup, pathnode_reparam.loup (optimizer/util), allpaths_append.loup
(optimizer/path: add_paths_to_append_rel and its helpers moved out of allpaths.loup to break the import
cycle joinrels -> allpaths), execPartitionPrune.loup (executor), partbounds_merge.loup (partitioning).

Shared planner files touched (kept minimal): relnode.loup (build_simple_rel calls
set_relation_partition_info), joinpath.loup (child joins: PATH_PARAM_BY_PARENT, top-parent relids in
try_nestloop_path and add_paths_to_joinrel), createplan.loup (prune info; the nestloop reparameterization),
plancore.loup (PlannerHooks.appendRelPaths, used by grouping.loup, which cannot import allpaths_append),
planner.loup, setrefs.loup, explain.loup, grouping.loup, allpaths.loup.

## Measurements

See the report table (regress_each before = main 5b7bfdd build, after = this branch).

## Left

- Partial partitionwise aggregation (needs AGGSPLIT_INITIAL_SERIAL / FINAL_DESERIAL in nodeAgg).
- Hash partition bound merging (upstream does not merge hash bounds either: only equal ones join).
