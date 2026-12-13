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
  (QTW_DONT_COPY_QUERY), exclRelTlist saved/restored, REPLACE_WRAP_ALL under grouping sets; RETURNING OLD/NEW
  of a virtual column (ReturningExpr wrapping, SetVarReturningType).
- COPY: generated columns excluded from the default column list; naming one is the upstream error. COPY FROM
  ... WHERE (copy.c transformCopyWhere: system/generated column errors, ExecQual per row).
- Restrictions: virtual column types checked through composites, ranges, multiranges and arrays
  (CheckAttributeType's domain/user-type errors); whole-row partition keys refuse generated columns;
  identity columns on partitions refused (parse_utilcmd.c:846); BEFORE ROW triggers (plpgsql) see NULL in NEW's
  stored generated columns (pl_exec.c); generation expressions inline SQL functions in the mutability check.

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
- Inheritance/partitioned targets (router for "p", mergeRoot for every root so a pruned root still takes
  INSERTs and fires its statement triggers), EXPLAIN ANALYZE "Tuples:", pulled-up sources.
- RETURNING OLD/NEW (EEOP_RETURNING_VAR / EEOP_RETURNINGEXPR, ExprContext old/new tuples); merge_action() and
  OLD/NEW inside RETURNING sublinks become outer params (paramassign replace_outer_merge_support /
  replace_outer_returning).
- Statement triggers: ResultRelTriggers keeps a bitmask of fired event kinds, so MERGE fires each action kind's
  BEFORE/AFTER STATEMENT triggers (and ON CONFLICT DO UPDATE fires INSERT and UPDATE ones), as upstream.
- Executor extras needed by the tests: ConvertRowtypeExpr (appendinfo translates a parent whole-row Var of an
  inheritance child; EEOP_CONVERT_ROWTYPE; ruleutils), row-valued IS [NOT] NULL, whole-row Vars over CTE scans,
  function-scan row marks (wholeRowVar of the function's rowtype).
- Fixed on the way: ALTER ... SET EXPRESSION pass ran ATPostAlterTypeCleanup twice ("cache lookup failed for
  constraint" in inherit).
- Row marks on inheritance trees (inherit.c: each child of a marked UPDATE/DELETE/MERGE source gets a
  PlanRowMark, tableoid<N> junk column); PlaceHolderVars of the subplan in RETURNING / MERGE actions (setrefs).
- Not yet (left in the regress diffs): updatable views and RLS as MERGE targets (14c), transition tables
  (triggers), whole-row join Vars with nullingrels ("no relation entry for relid 4", needs the PHV path of
  flatten_join_alias_vars), FULL JOIN against constant ECs, MULTIEXPR sub-selects, COPY (query) TO, COPY
  json, typed tables, CREATE STATISTICS, information_schema, record_in / cstring_out, pg_relation_filenode,
  function EXECUTE privileges (gf1), materialized views, DECLARE CURSOR, ALTER ... SET EXPRESSION re-checking
  a whole-row CHECK constraint.

## Measurements (regress_each; before = main at the start of the wave, after = 83bad6a-equivalent b7/b8)

Diff lines / peak MB / seconds (seconds under heavy machine load: 3 agents' builds and tests).

| test | before | after (b8 = 83bad6a) |
|---|---|---|
| generated_stored | 2426 / 1441 / 7 | 85 / 2003 / 46 |
| generated_virtual | 2524 / 1441 / 7 | 137 / 1899 / 43 |
| merge | 2456 / 1314 / 6 | 309 / 1450 / 20 |
| with | 455 / 1460 / 7 | 221 / 1478 / 23 |
| insert | 194 / 1633 / 13 | 162 / 1647 / 46 |
| update | 316 / 1409 / 8 | 303 / 1421 / 28 |
| triggers | 1048 / 1520 / 21 | 1050 / 1537 / 69 (MERGE now runs into missing transition tables) |
| partition_prune | 774 / 1496 / 17 | 650 / 1524 / 56 |
| inherit | 556 / 2438 / 35 | 516 / 2454 / 99 |
| copy2 | 979 / 1324 / 6 | 928 / 1335 / 13 |

Logs: $LOUP_PG_SCRATCH/wave14-generated-merge/regress-before, regress-b8 (summary.txt each). Wire corpus
tests/compat/wire/generated-merge.cases (111 cases) is identical to the 19.0 reference.

## Shared files touched (minimal)

nodeModifyTable.loup (generated hooks, MERGE executor), rewriteHandler.loup (attrDefaultText moved to
rewriteGenerated.loup; MERGE action rewrite), analyze.loup (MERGE dispatch), planner.loup, pullup.loup,
modifytable.loup, copy.loup, trigger_exec.loup (WHEN expansion), tablecmds*.loup, relcache/heaptuple/tableam
(attgenerated in the descriptors); later: trigger_exec.loup (statement-trigger bitmask), execExpr/execExprInterp
(RETURNING OLD/NEW, ConvertRowtypeExpr, row NullTest), execnodes (TupleDesc.attstored, ExprContext old/new),
subselect/paramassign (outer MERGE/RETURNING params), appendinfo, ruleutils, tablecmds_alter, pl_exec_stmts,
utility.loup (BeginCopy gets the source text), optimizer/util/inherit.loup (row marks), rewriteGenerated
(whole-row expansion).
