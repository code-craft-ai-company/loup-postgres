# Inherited field of a class imported under an alias has no type on the libOS lane

Loup Lite 1.36.0, `loup build --runtime libos`. Reading a field a class inherits from its base class, through
a value cast to the class imported with `as` (`from m import (Result as ResultPlan)`), stops the native build:

```
internal compiler error [E_OWN_UNKNOWN_TYPE]: ownership decision `retain` on register r29 of unknown type in
`ExecInitResult`, block 0 (r29 is defined by `getfield r29 r28 "lefttree"`)
loup-build: loup-llvm failed (--runtime libos)
```

`loup check` and `loup run` accept the program. The alias is needed because the plan node class is named
`Result`, which clashes with the built-in `Result[T, E]`.

## Repro

`src/nodes.loup`:

```loup
@mode(host.dual)

pub class Node {
    pub let tag: int;
    pub func constructor(tag: int) { self.tag = tag; }
}

pub abstract class Plan : Node {
    pub var lefttree: Node? = None;
    pub func constructor(tag: int) { super(tag); }
}

pub class Result : Plan {
    pub var extra: int = 0;
    pub func constructor() { super(1); }
}
```

`src/main.loup`:

```loup
@mode(host.native)

from nodes import (Node, Plan);
from nodes import (Result as ResultPlan);

func childTag(n: Node): int {
    let r = n as ResultPlan;
    match r.lefttree {
        Some(c) => { return c.tag; }
        None => { return -1; }
    }
}

func main(): void {
    let r = ResultPlan();
    r.lefttree = Some(Node(7));
    println(childTag(r).to_string());
}
```

Expected: prints 7 (as `loup run` does).

## Workaround

Read the inherited field through the base class: `let p = n as Plan; match p.lefttree { ... }`
(source/backend/executor/nodeResult.loup, ExecInitResult).
