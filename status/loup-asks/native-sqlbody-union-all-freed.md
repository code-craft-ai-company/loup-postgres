# Native: a typed `let` of a downcast field holds no reference once the field is cleared

Loup Lite 1.36.1, `loup build --runtime libos` (wave 14j). `loup test` (interpreted) runs the same statements
correctly. Not yet reduced to a Loup-only program: the SQL repro and what is known follow.

```sql
CREATE FUNCTION u9() RETURNS SETOF int LANGUAGE sql BEGIN ATOMIC SELECT 2 UNION ALL SELECT 1; END;
SELECT * FROM u9();
-- ERROR:  XX000: unrecognized node type: 6
-- CONTEXT:  SQL function "u9" statement 1
-- LOCATION:  pull_up_union_leaf_queries, prepjointree.c:1932
CREATE FUNCTION u8() RETURNS SETOF int LANGUAGE sql AS $$ SELECT 2 UNION ALL SELECT 1 $$;
SELECT * FROM u8();   -- fine: the same query analysed from prosrc
CREATE FUNCTION u11() RETURNS SETOF int LANGUAGE sql
  BEGIN ATOMIC SELECT * FROM (SELECT 2 UNION ALL SELECT 1) s; END;
SELECT * FROM u11();  -- fine: pull_up_simple_union_all, not flatten_simple_union_all
```

The code (optimizer/prep/pullup.loup `flatten_simple_union_all`, before the workaround):

```loup
var parse = root.q;
let topop: SetOperationStmt = parse.setOperations! as SetOperationStmt;
...
parse.setOperations = None;
let tn: Node = topop;
pull_up_union_leaf_queries(tn, root, leftmostRTI, parse, 0);   # walks topop.larg / rarg: freed, reused by a Var
```

- The stored body is `stringToNode(prosqlbody)`; its Query's `setOperations` field is the tree's only owner.
  A query analysed from text works: the analyser keeps other references to the SetOperationStmt, so the field
  being cleared does not free it.
- Planning a `copyObject` of the stored Query does not help (the copy's field is again the only owner).
- So `let topop: SetOperationStmt = parse.setOperations! as SetOperationStmt;` behaves as a borrow, like the
  inherited-field case in CLAUDE.md (native-release-recursion-param-nestloop.md), although `setOperations` is
  declared on Query itself.

Workaround (wave 14j): `flatten_simple_union_all` walks `copyObject(parse.setOperations)` (taken before the field
is cleared, after the leftmost leaf is renumbered), which only this function owns. Hypothesis until a native
build confirms it (see status/wave14j-notes.md).
