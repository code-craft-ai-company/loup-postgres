# Wave 14b: generated columns and MERGE (agent 14b)

Branch `worktree-agent-a4bbdec4a26896b5c`. Scratch: `$LOUP_PG_SCRATCH/wave14-generated-merge`.

## Generated columns (STORED and VIRTUAL)

- Catalog: `ColumnSpec.generated` → `pg_attribute.attgenerated`; `catalog/heap_generated.loup` holds
  cookGenerationExpr (heap.c cookDefault's generated branch: nested-generated, whole-row, immutability,
  virtual-column user function/type checks, coercion) and StoreGenerationExpr (pg_attrdef + INTERNAL dependency
  on the column + NORMAL dependencies on what the expression uses).
- DDL: parse_utilcmd generation-clause errors; tablecmds MergeAttributes inheritance/partition rules;
  ALTER TABLE ADD COLUMN ... GENERATED, SET EXPRESSION, DROP EXPRESSION (tablecmds_alter: ATExecSetExpression,
  ATPrepDropExpression, ATExecDropExpression; RememberAllDependentForRebuilding takes `alterType` so SET
  EXPRESSION rebuilds indexes/constraints without the ALTER TYPE refusals); ATTACH/INHERIT "different kind".
- Relcache: `HeapDesc.attgenerated` / `hasGeneratedStored` / `hasGeneratedVirtual`; `TupleDesc.attvirtual`
  (ExecBuildSlotValueDescription prints "virtual").
- Executor (`executor/execGenerated.loup`): ExecInitGenerated / ExecComputeStoredGenerated, called after BEFORE
  ROW triggers in execInsert, execInsertRouted (leaf's own expressions), updateRow (UPDATE OF triggers see the
  generated columns an update reaches), COPY FROM (both paths) and ALTER TABLE rewrites (newvalGenerated:
  generation expressions are evaluated on the new row, after the other new values). Virtual NOT NULL is checked
  by evaluating the expression (ExecRelGenVirtualNotNull); CHECK constraints and trigger WHEN quals get
  expand_generated_columns_in_expr.
- Planner: `pullup.loup` expand_virtual_generated_columns inside preprocess_relation_rtes (planner.loup now
  calls preprocess_relation_rtes_for_pullup): pullup_replace_vars machinery, in place
  (QTW_DONT_COPY_QUERY), exclRelTlist saved/restored, REPLACE_WRAP_ALL under grouping sets. RETURNING OLD/NEW
  of a virtual column is notYet (the executor has no RETURNING OLD/NEW yet).
- COPY: generated columns excluded from the default column list; naming one is the upstream error.

## MERGE

- Parser: `parser/parse_merge.loup` (transformMergeStmt; analyze.loup dispatches T_MergeStmt to it).
- Rewriter: rewriteTargetListIU per INSERT/UPDATE action.
- Planner: `optimizer/prep/prepmerge.loup` transform_MERGE_to_join; action quals/targetlists preprocessed;
  preprocess_dml_targetlist expands INSERT actions, sets UPDATE actions' updateColnos, adds row identity and the
  junk Vars the actions and the join condition need; ModifyTable gets mergeActionLists / mergeJoinConditions;
  setrefs uses mergeFixer (fix_join_expr: subplan Vars → OUTER_VAR, the target's Vars stay as scan Vars).
- Executor: `executor/execMerge.loup` (MergeActionState; merge_action() in RETURNING resolved per action kind
  into a text Const, three RETURNING projections) and ModifyTableState.initMerge / execMerge /
  mergeStatementTriggers in nodeModifyTable.loup. "MERGE command cannot affect row a second time".
- Not yet: MERGE into inheritance trees / partitioned tables (notYet), updatable views as MERGE targets,
  EXPLAIN ANALYZE's "Tuples:" line.

## Shared files touched (minimal)

nodeModifyTable.loup (generated hooks, MERGE executor), rewriteHandler.loup (attrDefaultText moved to
rewriteGenerated.loup; MERGE action rewrite), analyze.loup (MERGE dispatch), planner.loup, pullup.loup,
modifytable.loup, copy.loup, trigger_exec.loup (WHEN expansion), tablecmds*.loup, relcache/heaptuple/tableam
(attgenerated in the descriptors).
