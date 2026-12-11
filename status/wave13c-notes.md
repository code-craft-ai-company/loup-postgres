# Wave 13c: partitioning part 2 (DML on partitioned tables, ON CONFLICT, COPY routing, cloned triggers and FKs)

Branch `worktree-agent-a7e6deee93a3a2afe`, on lead-integrate-12de (74a6f55, merged in b6bf5fc), then main
(a3faffd, merged in 35ee33e). Scratch: `$LOUP_PG_SCRATCH/wave13-partition-dml/` ($S below).

## State

Written:
- UPDATE / DELETE on partitioned and inherited tables: ROWID_VAR row identity (appendinfo_rowid.loup), one
  result relation per leaf in ModifyTable (rootRelation, resultRelations, per-leaf projections and the junk
  `tableoid`), plan-time pruning of the result relations, row movement (cross-partition UPDATE: delete, then
  routed insert, with its errors), statement and row triggers on the leaves.
- INSERT ... ON CONFLICT, the whole feature: parse analysis (EXCLUDED, arbiter inference with
  infer_arbiter_indexes in plancat_arbiter.loup, ON CONSTRAINT), setrefs' EXCLUDED Vars as INNER_VAR,
  executor DO NOTHING / DO UPDATE / DO SELECT with WHERE, "cannot affect row a second time", EXPLAIN's
  Conflict Resolution / Arbiter Indexes / Conflict Filter lines and counts, routed rows with per-leaf arbiters,
  "invalid ON UPDATE specification" when DO UPDATE would move the row (routed or on a partition named
  directly). There is no speculative insertion: the arbiter indexes are checked with a dirty snapshot before
  the insert.
- COPY FROM into a partitioned table (routing, BEFORE triggers of the leaf, partition constraint errors).
- Row triggers cloned to partitions on CREATE ... PARTITION OF and ATTACH (tgparentid, internal
  dependencies), dropped on DETACH.
- Foreign keys of and to partitioned tables (tablecmds_fkey.loup: addFkRecurseReferenced /
  addFkRecurseReferencing, CloneForeignKeyConstraints for CREATE ... PARTITION OF and ATTACH,
  tryAttachPartitionForeignKey, DETACH with ATDetachCheckNoForeignKeyRefs and RI_PartitionRemove_Check, the
  action and check triggers with parents, VALIDATE CONSTRAINT recursing as QueueFKConstraintValidation).
- Planner: inherited relations in pulled-up subqueries (the refusal in pullup.loup is gone); child relations in
  the equivalence-class code (generate_implied_equalities_for_column, generate_join_implied_equalities[_for_ecs]
  with the nominal parent relids, child clauses sharing the parent clause's rinfo_serial); parameterized
  Appends (get_param_path_clause_serials of an Append, reparameterize_path for seq, index and bitmap scans,
  get_appendrel_parampathinfo); a MergeAppend refuses run-time pruning only under a partitioned parent, as
  Append does.
- Fixed on the way: DROP of several tables with dependents reports dependency.c:1172 (was 1164).

New modules: `source/backend/optimizer/util/appendinfo_rowid.loup` (row identity Vars),
`source/backend/optimizer/util/plancat_arbiter.loup` (infer_arbiter_indexes).

Changed (main ones): nodeModifyTable.loup (several result relations, routing of moved rows, ON CONFLICT,
updateRow), modifytable.loup / planner.loup / inherit.loup / appendinfo.loup / setrefs.loup (inherited result
relations, the partitioned branch of apply_scanjoin_target_to_paths), analyze_dml.loup / parse_clause.loup
(ON CONFLICT), heapam / nbtinsert / nbtree / execIndexing (ExecCheckIndexConstraints, heap_hot_search_tid),
copy.loup, trigger.loup / trigger_exec.loup (clones), tablecmds_fkey.loup / tablecmds_alter.loup / utility.loup /
ri_triggers.loup / ruleutils.loup (partitioned FKs), equivclass.loup / allpaths.loup / joinparam.loup /
pathnode_append.loup / pullup.loup / createplan.loup (planner), tablecmds.loup (the DROP location).

Loup:
- `!` on a non-optional value passes `loup check` and the interpreter but ICEs in loup-llvm on a field store
  (status/loup-asks/native-force-unwrap-of-non-optional.md, new; worked around in transformOnConflictClause).
- A stored cast of a bound call result (`let adj = f(); x.f = adj as NodeList?;`) was freed natively
  (status/loup-asks/native-bound-cast-of-call-result-freed.md, known): with a sub-partitioned table the next
  level adjusted the reused memory and recursed without end in adjust_appendrel_attrs_mutator (a stack
  overflow of the native server on any query of a multi-level partitioned table; found with gdb on the
  stripped binary: the faulting function's strings name it). Five sites of the wave rewritten (e8baa5f).

## Not done

- Run-time partition pruning (PartitionPruneInfo, exec-time steps, EXPLAIN "Subplans Removed"): not started.
  `part_scheme` is still never set on RelOptInfo.
- Partitionwise join and partitionwise aggregate: not started.
- Speculative insertion for ON CONFLICT (concurrent inserters); ON CONFLICT on a view.
- MERGE (not implemented at all; partition_prune and triggers reach it).
- COPY (query) TO.
- Known plan difference: for `... WHERE EXISTS (SELECT 1 FROM part WHERE part.a = o.x AND part.b = o.x)` the
  semi join's Join Filter prints `(part.a = o.x)` where upstream prints `(o.x = part.a)` (the order in which the
  equivalence-class clause is first built). Not in the corpus.
- Remaining planner gaps the partition tests reach: FULL JOIN clauses against constant equivalence classes,
  eager aggregation, whole-row references to inheritance children, parallel scans, MULTIEXPR sub-selects,
  child_append_relid_sets with a range-table offset, several EXPLAIN variants.

## Verification

Native build6 is commit 6491d94's source (main merged), `$S/postgres-build6` (build log `$S/build6.log`).
- `loup check source/backend/main/main.lphc`: rc 0, no errors (`$S/check-final.log`). error_locations --check,
  import_cycles and dupfuncs show nothing new.
- Unit suite (`JOBS=2 tools/test.sh`, `$S/unit-all.log`): 188 passed, 0 failed, 43 timeouts under load; the 43
  rerun with `loup test --strict --jobs 2 --timeout 2400` all pass (`$S/unit-rerun.log`); the files changed
  afterwards rerun on the final tree (`$S/unit-final.log`). New unit tests (tests/unit/partitioning/
  partition_dml_test.lpscr: on_conflict, partitioned_foreign_keys, partitioned_join_params, ...) expect
  output checked against a 19.0 reference cluster.
- Wire corpora on build6 (`$S/wire-build6/summary.txt`, ports 55920/55921): all 27 identical, including
  partitioning.cases (485 cases; sections wpd/wpi, woc/wocp, wfpk/wffk/wfp, wpu, wpj, wsp added this wave).
- pg_regress one test at a time (regress_each.sh, port 55910 before / 55930 after). Before: the lead's
  4b8d66e binary (`$S/regress-before/`); after: build6 (`$S/regress-final/`). Diff lines:

  | test | before | wave 13c |
  |---|---|---|
  | insert | 396 | 391 |
  | update | 628 | 316 |
  | delete | 7 | 7 |
  | insert_conflict | 1100 | 473 |
  | copy | 498 | 465 |
  | copy2 | 1007 | 1007 |
  | triggers | 1562 | 1185 |
  | foreign_key | 2241 | 857 |
  | partition_prune | 2708 | 2212 |
  | partition_join | 4804 | 4167 |
  | partition_aggregate | 1304 | 1202 |
  | partition_info | 34 | 34 |
  | inherit | 1772 | 769 |
  | alter_table | 1768 | 1768 |

  All runs end `ok` (no OOM / DEAD / TIMEOUT). copy2's remaining diffs are COPY options (csv, on_error,
  WHERE, default); alter_table's are CREATE TABLE LIKE, COMMENT, record_in and eager aggregation.
  partition_join gained 20 lines from build4 to build6: queries that failed on parameterized Appends now run
  with upstream's rows but a non-partitionwise plan.
