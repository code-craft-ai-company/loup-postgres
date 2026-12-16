# Native: planning a BEGIN ATOMIC body's UNION ALL straight from stringToNode reads a freed node

Loup Lite 1.36.1, `loup build --runtime libos` (server built from 2ab5f34, wave 14j). `loup test` (interpreted)
runs the same statements correctly, so this is a native memory problem, not a logic one. Not yet reduced to
a Loup-only program: the SQL repro and what is known follow.

```sql
CREATE FUNCTION u9() RETURNS SETOF int LANGUAGE sql BEGIN ATOMIC SELECT 2 UNION ALL SELECT 1; END;
SELECT * FROM u9();
-- ERROR:  XX000: unrecognized node type: 6
-- CONTEXT:  SQL function "u9" statement 1
-- LOCATION:  pull_up_union_leaf_queries, prepjointree.c:1932
CREATE FUNCTION u8() RETURNS SETOF int LANGUAGE sql AS $$ SELECT 2 UNION ALL SELECT 1 $$;
SELECT * FROM u8();   -- fine: the same query analysed from prosrc
```

- The stored body is `stringToNode(prosqlbody)` (tcop/sqlfunc_session.loup `sqlFunctionBody`); its Query was
  handed to `standard_planner` as read. `is_simple_union_all_recurse` sees the SetOperationStmt's `larg`/`rarg`
  as RangeTblRef nodes; by the time `flatten_simple_union_all` (optimizer/prep/pullup.loup) has set
  `parse.setOperations = None` and walks `topop` (`let topop: SetOperationStmt = parse.setOperations! as
  SetOperationStmt;`), a leaf reads as a Var (tag 6): the memory was freed and reused.
- Views, which read their rule action with stringToNode too, are not affected: the rewriter plans a
  `copyObject` of the action.
- Every BEGIN ATOMIC body with a UNION ALL fails this way (stats_import's `pg_statistic_get_difference`).

Workaround (wave 14j): `sqlFunctionStatement` plans `copyObject` of the stored Query, as upstream plans from
its CachedPlanSource's copy.
