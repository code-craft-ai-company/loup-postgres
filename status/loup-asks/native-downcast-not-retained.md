# A value narrowed with `as` and stored in a list is not kept alive natively (Loup 1.36.0)

On the native lanes, a class instance obtained by `x as Sub` (from a base-class-typed or `Any`-typed value)
and then stored (`kids.push(x as Sub)`) is not retained: when the source binding dies, the object is
freed while the list still points to it. The libOS lane (`loup build --runtime libos`) then reads freed
memory (wrong results, or `TypeError: value is not an instance of 'Node'` for an `Any` source); the C
companion lane (`loup build`) segfaults. `loup run` is correct.

Repro (package with this as `src/main.loup`):

```loup
@mode(host.native)

class Val {
    pub func constructor() {}
}

class Node : Val {
    pub let kids: list[Node];

    pub func constructor(kids: list[Node]) {
        super();
        self.kids = kids;
    }
}

func mk(d: int): Val {
    if (d == 0) { return Node([]); }
    let child = mk(d - 1);
    var kids: list[Node] = [];
    kids.push(child as Node);
    return Node(kids);
}

func mkAny(d: int): Any {
    if (d == 0) { return Node([]); }
    var vals: list[Any] = [];
    vals.push(mkAny(d - 1));
    var kids: list[Node] = [];
    for (v in vals) { kids.push(v as Node); }
    return Node(kids);
}

func depth(n: Node): int {
    if (n.kids.length() == 0) { return 0; }
    return 1 + depth(n.kids[0]);
}

func main(): void {
    println("base class: " + depth(mk(5) as Node).to_string());
    println("Any: " + depth(mkAny(5) as Node).to_string());
}
```

| lane | output |
| --- | --- |
| `loup run` (the same file as host.scripted, `main();` appended) | `base class: 5`, `Any: 5` |
| `loup build --runtime libos` | segmentation fault (in a larger program with a `v: int` field in `Node`: `base class: 2`, then `TypeError: value is not an instance of 'Node'`) |
| `loup build` (C companion) | segmentation fault |

Expected: 5 and 5 on every lane. The same pattern with no cast (a generic `Hook[V]` whose methods
return `V`) is correct on every lane.

Workaround used in `source/backend/parser/gram.loup`: the parser is generic over its semantic value type
(`GramParser[V]`, `GramActions[V]`), so values are never held as `Any` or as a base class and narrowed.

## Which forms are affected (libOS lane, measured with the raw-parse actions)

A probe that stores the cast object, drops every other reference, churns the allocator and then reads the object
back (`/mnt/data/myron/scratch/loup-postgresql/actions/castprobe/src/main.loup`, 1000 objects each):

| form | freed early |
| --- | --- |
| `let x = src! as Sub;` (or `var x = ...`, also from a temporary `f()! as Sub`), then `Some(x)` stored | 0 |
| `(src! as Sub).field` read, or `(src! as Sub).field = v` written | 0 |
| `r = src! as Sub;` (assignment to an existing variable), then `Some(r)` stored | 1000 |
| `h.node = Some(src! as Sub);` (the cast stored inline) | 1000 |

In raw_parser, `TableFuncTypeName` had `result = copied! as TypeName;`: the freed TypeName's memory was reused, and
releasing it again during the unwinding of a later syntax error freed the error message ("syntax error at or
near" came out as garbage, e.g. for `CREATE FUNCTION f() RETURNS TABLE(a int) foo`).

Workaround: bind every downcast whose object is kept to a `let` (`tools/gram/gen_actions.py` refuses to emit the
other forms: `check_native_safe`).
