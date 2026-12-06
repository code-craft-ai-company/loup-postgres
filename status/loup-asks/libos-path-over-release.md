# libOS native build frees an object that is still referenced (planner Paths, Loup 1.36.0)

Under `loup build --runtime libos`, the planner frees a `GroupResultPath` while a `ProjectionPath.subpath`
still points to it. The memory is then reused: a later read finds another node's tag, or a fresh
GroupResultPath with `pathtype` 0. `loup run` (the interpreter) gives the right answer for the same code.
The plan runner therefore fails on every table-free SELECT with "plan creation for path type 0". On other
records it prints garbage error text, and after about 840 records it hits `panic: reached an unreachable
expression`.

I could not reduce it to a program without the project modules. Each piece on its own keeps the object alive:
add_path, set_cheapest, a ProjectionPath built over a borrowed parameter, and replacing the path list. The
failure appears only when they are combined as below, with only the GroupResultPath itself built differently.

Repro (package in any folder, `LOUPPATH=<repo>/source`, manifest with `delivery = "native"`):

```loup
@mode(host.native)

from backend.nodes.equalfuncs import (equal);
from backend.nodes.generated.pathnodes import (Path, GroupResultPath, ProjectionPath, PathTarget, RelOptInfo);
from backend.nodes.generated.nodetags import (T_Result, T_ProjectionPath);
from backend.optimizer.util.plancore import (pathCells, pathList, asPath, pathTarget);
from backend.optimizer.util.pathnode import (is_projection_capable_path, listNode, set_cheapest, add_path);

safe func mk(rel: RelOptInfo, target: PathTarget): GroupResultPath {
    var p = GroupResultPath();
    p.pathtype = T_Result;
    p.parent = Some(rel);
    p.pathtarget = Some(target);
    p.rows = 1.0;
    p.total_cost = 0.01;
    return p;
}

safe func proj(rel: RelOptInfo, subpath0: Path, target: PathTarget): ProjectionPath {
    var subpath = subpath0;
    if (subpath.tag == T_ProjectionPath) {
        let spp = subpath as ProjectionPath;
        subpath = asPath(spp.subpath);
    }
    var p = ProjectionPath();
    p.pathtype = T_Result;
    p.parent = Some(rel);
    p.pathtarget = Some(target);
    p.subpath = Some(subpath);
    let oldtarget = pathTarget(subpath);
    if (is_projection_capable_path(subpath) or equal(listNode(oldtarget.exprs), listNode(target.exprs))) {
        p.dummypp = true;
        p.rows = subpath.rows;
    }
    return p;
}

safe func apply(rel: RelOptInfo, target: PathTarget): void {
    var r = rel;
    var out: list[Path] = [];
    for (subpath in pathCells(r.pathlist)) { out.push(proj(r, subpath, target)); }
    r.pathlist = pathList(out);
    set_cheapest(r);
}

safe func show(label: string, rel: RelOptInfo): void {
    var junk: list[GroupResultPath] = [];
    var i = 0;
    while (i < 50) { junk.push(GroupResultPath()); i = i + 1; }
    for (p in pathCells(rel.pathlist)) {
        let pp = p as ProjectionPath;
        let sp = pp.subpath! as Path;
        println(label + " sub pathtype " + sp.pathtype.to_string());
    }
}

safe func run(variant: int): void {
    let t = PathTarget();
    let t2 = PathTarget();
    var rel = RelOptInfo();
    if (variant == 0) {
        rel.pathlist = pathList([mk(rel, t)]);
    } else {
        add_path(rel, mk(rel, t));
    }
    set_cheapest(rel);
    apply(rel, t2);
    show("variant " + variant.to_string(), rel);
}

safe func main(): void {
    run(0);
    run(1);
}
```

```
$ loup build --runtime libos -o nat1 && ./nat1
variant 0 sub pathtype 335
variant 1 sub pathtype 0        <- the subpath was freed and its memory reused (want 335)
```

The only difference between the two variants is whether the GroupResultPath reaches `rel.pathlist` through
`add_path` (source/backend/optimizer/util/pathnode.loup) or through a list literal. When `add_path(rel, p)`
runs alone, followed by dropping the list, the path survives. So the extra release probably happens in
set_cheapest, or in the projection built over a path that add_path stored.

Workaround in loup-postgresql: the plan comparison runs the plan runner under `loup run`
(tests/harness/tools/plan_runner/, about 0.25 s a record). The planner is not wired into the native server yet.
