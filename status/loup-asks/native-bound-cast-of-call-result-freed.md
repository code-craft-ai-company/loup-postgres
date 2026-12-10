# Native: `let r = f(); let x: T = r! as T;` frees the object when `x` outlives `r` (Loup 1.36.1, server only)

Not filed. Found by wave 12a (status/wave12a-notes.md). native-downcast-call-result-leak.md says that
`let x = f()! as T;` never frees f's result and that binding the call result first is freed correctly; CLAUDE.md
therefore says to write `let v = f();` first. In the server, rewriting 16 such sites as

```loup
let cpRef = copyObject(arg);
let cp: Const = cpRef! as Const;
con = cp;                      # con is a `var con: Const` the function goes on to return
```

(and the same with `return x`, or `x` stored in a node field) made the object be freed while still referenced:
on the libOS lane, every constant-folded CASE or COALESCE failed with `unrecognized node type: 0` in exprType
(clauses.loup applyRelabelType, eceMutate), every UNION ALL with `unrecognized node type: 6` in
pull_up_union_leaf_queries, and ALTER TABLE / foreign key / rule / trigger / view corpora crashed the backend.
The interpreted unit suite showed no failure with them. Reverting the 16 sites to `let x: T = f()! as T;` (which
leaks, per the other ask) restored the wire corpora (`tests/compat/wire/`, the build of commit d071f37).

The sites (all reverted): optimizer/path/pathkeys.loup (1), plan/initsplan.loup (1), plan/planagg.loup (1),
util/clauses.loup (2), parser/analyze.loup (1), analyze_dml.loup (1), parse_expr.loup (3),
parse_jsontable.loup (1), parse_relation.loup (2), parse_target.loup (1), tcop/simple_query.loup (2).

Not reduced to a small program yet (the parser micro tests of wave 12a show that whole-program verdicts differ
from small programs). The difference between the two forms is that `r` is an `Option` local released at the end
of its scope; the typed `let x: T = r! as T` apparently does not take a reference of its own.

Until this is fixed: do not apply CLAUDE.md's "bind the call result first" rewrite to a cast whose result
escapes the function (returned, assigned to an outer `var`, or stored); the leak is the lesser problem.
