# libOS native build: E_OWN_UNKNOWN_TYPE on a loop-carried class variable reassigned from calls (Loup 1.36.0)

`loup build --runtime libos` of the plan runner (tests/harness/tools/plan_runner) stopped with

```
error: [E-BUILD-NATIVE] loup-llvm could not lower 1 construct(s):
  - internal compiler error [E_OWN_UNKNOWN_TYPE]: ownership decision `retain` on register r62 of unknown type in
    `adjust_paths_for_srfs`, block 15 (r62 is defined by `loadlocal r62 slot5133220`)
```

The function (source/backend/optimizer/plan/planner.loup, before the workaround) had this shape:

```loup
for (subpath in pathCells(r.pathlist)) {          # pathCells(NodeList?): list[Path]
    var newpath: Path = subpath;
    var k = 0;
    while (k < targets.targets.length()) {
        let thistarget = targets.targets[k];
        if (targets.contain_srfs[k]) {
            newpath = create_set_projection_path(root, r, newpath, thistarget);   # returns a Path subclass as Path
        } else {
            newpath = apply_projection_to_path(root, r, newpath, thistarget);
        }
        k = k + 1;
    }
    out.push(newpath);
    if (sameOptNode(r.cheapest_startup_path, subpath)) { r.cheapest_startup_path = Some(newpath); }
    ...
}
```

The same function had built natively at commit 523951a. The build failed only after unrelated imports were added to
planner.loup (the module grew past ~3000 lines and many new imports). A standalone copy of the same shape
(scratch: classes Node > Path > ProjPath, the same loop, `for` over a call result) builds and runs correctly, so the
trigger depends on context that has not been isolated yet. `loup run` / `loup test` are unaffected.

## Workaround

Do not reassign the loop-carried variable. Thread it through a recursive helper that binds each result to a typed
`let`:

```loup
safe func srfPathChain(root: PRoot, rel: RelOptInfo, path: Path, targets: SplitTargets, k: int): Path {
    if (k >= targets.targets.length()) { return path; }
    let thistarget = targets.targets[k];
    if (targets.contain_srfs[k]) {
        let p1: Path = create_set_projection_path(root, rel, path, thistarget);
        return srfPathChain(root, rel, p1, targets, k + 1);
    }
    let p2: Path = apply_projection_to_path(root, rel, path, thistarget);
    return srfPathChain(root, rel, p2, targets, k + 1);
}
```

## Again on Loup 1.36.1 (2026-12-06)

The same E_OWN_UNKNOWN_TYPE stopped the plan runner build in `build_setop_child_paths`
(source/backend/optimizer/prep/prepunion.loup): `var subpath = sp;` (sp from `for (sp in pathCells(...))`,
type inferred) later reassigned from `let s = create_sort_path(...)` (a SortPath) and
`let s = create_incremental_sort_path(...)`, then `subpath.pathkeys` read (`getfield ... "pathkeys"` of unknown
type). Writing the types (`var subpath: Path = sp;`, `let s: Path = create_sort_path(...)`) did not help: the
build stopped with the same four errors. Workaround applied: the sorted path comes from a helper that returns it
(`setop_child_sorted_path`), bound to a typed `let`, so no path variable is reassigned in the loop.

## More shapes that stop the server build (Loup 1.36.1, 2026-12-22)

One build of the whole server reported fourteen of these errors in six functions, each of which had passed `loup check`:

| function | shape | workaround |
|---|---|---|
| `create_ordered_paths` | `var p: Path = x;` in a loop, reassigned from calls | a helper returns the path |
| `generate_union_paths` | `var path: Path = apath; if (..) { let s = f(..); path = s; }` | the same |
| `copyJoinPath` | `var out: JoinPath? = None; if (..) { out = Some(sub); }` | a helper that returns `Some(up)`, `let up: JoinPath = sub;` |
| `get_useful_pathkeys_for_relation` | `let l = o.f ?? [];` in a loop (`f: list[int]?`) | a helper with `match` |
| `initForeignTarget`, `routedStatement` | `let l = g(..) as NodeList?; o.f = l;` | a helper with `match` that casts `x as NodeList` |

The compiler finds them only after 100 minutes, when it lowers the whole program: please report them from `loup check`.
