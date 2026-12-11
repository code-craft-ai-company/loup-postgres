# Native: an Option field bound to a `let`, then set to None, is freed under the `let` (not reduced yet)

**Explained (wave 13a, 2026-12-11):** plan_params is declared in the generated PlannerInfo and was read through a
PRoot (its subclass). Natively, a `let` of a reference field that the variable's type inherits takes no
reference at all; see native-release-recursion-param-nestloop.md for the one-file repro. That is why this small
program, whose Root declares plan_params itself, does not reproduce it.

Loup Lite 1.36.0 (also built with 1.36.1), `loup build --runtime libos`. `loup run` is correct.

In the planner's make_subplan (source/backend/optimizer/plan/subselect.loup), upstream's

```c
plan_params = root->plan_params;
root->plan_params = NIL;
...
result = build_subplan(root, plan, ..., plan_params, ...);
```

was first written

```loup
let plan_params = root.plan_params;     # NodeList? field of the PlannerInfo class
var r = root;
r.plan_params = None;
...
build_subplan(root, plan, best_path, subroot, plan_params, ...);   # iterates listCells(plan_params)
```

The native plan runner then segfaulted on every correlated sub-select (the only case where plan_params is not
empty), inside build_subplan's loop over plan_params, e.g. for
`SELECT (array[1,2])[(SELECT g.i)] FROM generate_series(1, 1) g(i);`. Copying the list before clearing the
field fixes it:

```loup
let plan_params = nodeList(listCells(root.plan_params));
```

A small program with the same shape (repro below) does NOT crash, so the trigger needs something more of the
planner's context (the list was built by `r.plan_params = nodeList(items)` in a function reached through a
child PlannerInfo's parentR). Kept here so the pattern is avoided: when a field is cleared after being read,
read a copy.

```loup
# does not reproduce on its own (prints the right total)
safe func makeSubplan(root: Root): int {
    let plan_params = root.plan_params;
    var r = root;
    r.plan_params = None;
    churn();
    return useParams(plan_params);
}
```

The full program is /mnt/data/myron/scratch/loup-postgresql/planner3/repro_fieldlet/main.loup.
