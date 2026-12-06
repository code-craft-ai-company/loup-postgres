# A user class named `List` (or `Array`, `Dict`, `Tuple`, `Map`) is miscompiled natively (Loup 1.36.0)

`loup check` and `loup run` accept a user class called `List` and run it correctly. The native lanes appear to
treat a value whose static type is that class (a parameter `l: List`, a binding `let l = n as List`) as the
built-in collection, and its release then frees memory the wrong way:

- the C companion lane (`loup build`) gives wrong values in the repro below (`( 0 1 3 )` instead of `( 0 1 2 )`).
  In the node-support round-trip program it aborted in `__loup_runtime_list_free` called from
  `__loup_runtime_value_drop` ("free(): invalid pointer" under `GLIBC_TUNABLES=glibc.malloc.check=3`).
- the libOS lane (`loup build --runtime libos`) prints the right answer for this small repro. In the larger
  program it segfaulted inside the runtime's free routine, or printed freed memory (Const datum bytes such as
  `7814998171547023648`, which is the ASCII text " 9constl").

The same program with the class renamed (`Lst`, `NodeList`, ...) is correct on every lane. Names tried as the
container class in this repro: `List`, `Array`, `Dict` and `Tuple` give `( 0 1 3 )`, and `Map` crashes.
`Set`, `Option`, `Result`, `Node`, `String`, `Integer`, `Float`, `Boolean`, `Value`, `Expr`, `Plan`, `Query`,
`Param`, `Var`, `Join`, `Sort`, `Agg`, `Const`, `Path` and `Bitmapset` are fine. Expected: a compile error
for the clashing names, or correct code.

Repro (`main.loup` in a minimal `.lppkg`: `entry = "main.loup"`, `delivery = "native"`):

```loup
@mode(host.native)

class Val {
    pub let tag: int;
    pub func constructor(tag: int) { self.tag = tag; }
}

class Leaf : Val {
    pub var ival: int = 0;
    pub var bytes: list[int] = [];
    pub func constructor() { super(2); }
}

class List : Val {
    pub var elems: list[Val?] = [];
    pub func constructor() { super(1); }
}

func readList(): Val? {
    var es: list[Val?] = [];
    var i = 0;
    while (i < 3) {
        let v = Leaf();
        safe { v.ival = i; }
        es.push(Some(v));
        i = i + 1;
    }
    let l = List();
    safe { l.elems = es; }
    return Some(l);
}

class Out {
    var parts: list[string] = [];
    pub func constructor() { }

    modifier func custom(n: Val): void {
        let c = n as Leaf;
        self.parts.push(c.ival.to_string());
    }

    modifier func outList(l: List): void {
        self.parts.push("(");
        for (e in l.elems) { self.outNode(e); }
        self.parts.push(")");
    }

    pub modifier func outNode(obj: Val?): void {
        match (obj) {
            None => { self.parts.push("<>"); }
            Some(n) => {
                if (n.tag == 1) {
                    let l = n as List;
                    self.outList(l);
                } else {
                    self.custom(n);
                }
            }
        }
    }

    pub func text(): string { return self.parts.join(" "); }
}

func show(v: Val?): string {
    var o = Out();
    safe { o.outNode(v); }
    return o.text();
}

func main(): void {
    var k = 0;
    var last = "";
    while (k < 5) {
        let v = readList();
        last = show(v);
        k = k + 1;
    }
    println(last);
}
```

| lane | output |
| --- | --- |
| `loup run` (as host.scripted with `main();` appended) | `( 0 1 2 )` |
| `loup build` (C companion) | `( 0 1 3 )` |
| `loup build` with `List` renamed to `Lst` | `( 0 1 2 )` |

Workaround in loup-postgresql (E02.6 node support): upstream's `List` node is the Loup class `NodeList`
(source/backend/nodes/nodes.loup). Its tag is still `T_List` and its name in `nodeTagName` is still "List".

Related, seen while finding this one, and already filed: a cast used directly as a stored value is not
retained (native-downcast-not-retained.md). The node code binds every `x as T` to a `let` before using it.
