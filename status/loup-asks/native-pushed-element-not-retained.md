# Native: an element of a local list pushed straight into another list is not retained

- **Loup:** 1.36.1, libOS lane (`loup build --runtime libos`). Right under `loup test`.
- **Seen in:** `source/backend/partitioning/partbounds.loup`, `get_qual_for_range` for a DEFAULT partition with one
  sibling: `or_expr_args` held one node, and the code pushed that element into the result list
  (`result.push(orArgs[0])`) instead of wrapping it in a BoolExpr.
- **Effect:** the node was freed with the local list while the result still pointed at it. Its memory was used again, and
  the next reader failed with `unrecognized node type: 0` (regress foreign_key and isolation
  partition-concurrent-attach).
- **Not yet done:** a reduced repro outside the server.
- **Workaround:** return the element from a helper function (`oneOrBool`) and push what the helper returns.
