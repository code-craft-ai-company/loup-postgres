# libOS native build: a value taken with `x!` (or a cast) and stored in an Option field is not retained (Loup 1.36.0)

Under `loup build --runtime libos`, an object reached through a force-unwrap `x!` (alone, or followed by a
cast `x! as T`), or a cast assigned to an existing variable (`v = p as T;`), is stored in an `Option` field
(`o.f = Some(...)`) without a retain. When the other owners release it, it is freed while the field still
points to it; the memory is reused and later reads see another object (or the release of the field frees it a
second time). `loup run` is correct.

In loup-postgresql this broke the planner: set_cheapest ended with
`rel.cheapest_total_path = Some(cheapest_total!);`. The next set_cheapest on the same rel overwrote the field and
released the GroupResultPath once too often, while a ProjectionPath.subpath still pointed to it. The plan runner
then failed every table-free SELECT with "plan creation for path type 0", printed garbage error text on other
records, and after about 840 records hit `panic: reached an unreachable expression`.

## Minimal repro (no project modules)

`main.loup` in a package with `entry = "main.loup"`, `delivery = "native"`:

```loup
@mode(host.native)

class Obj {
    pub var v: int = 0;
    pub func constructor(v: int) { self.v = v; }
}

class Sub : Obj {
    pub func constructor(v: int) { super(v); }
}

class Holder {
    pub var item: Obj? = None;
    pub func constructor() {}
}

# stores `Some(po!)`: the unwrapped object is not retained
safe func inlineUnwrap(h0: Holder, po: Obj?): void {
    var h = h0;
    h.item = Some(po!);
}

# the same through an unannotated let
safe func letUnwrap(h0: Holder, po: Obj?): void {
    var h = h0;
    let c = po!;
    h.item = Some(c);
}

# the same with the type written out: correct
safe func typedLetUnwrap(h0: Holder, po: Obj?): void {
    var h = h0;
    let c: Obj = po!;
    h.item = Some(c);
}

# unwrap + downcast in one unannotated let
safe func letUnwrapCast(h0: Holder, po: Obj?): void {
    var h = h0;
    let s = po! as Sub;
    h.item = Some(s);
}

# a downcast assigned to an existing variable
safe func assignCast(h0: Holder, p: Obj): void {
    var h = h0;
    var x: Obj = Obj(1);
    x = p as Sub;
    h.item = Some(x);
}

# the unwrapped value read by match: correct
safe func matchUnwrap(h0: Holder, po: Obj?): void {
    var h = h0;
    match (po) {
        Some(c) => { h.item = Some(c); }
        None => { }
    }
}

safe func trial(kind: int): int {
    let keep: Obj = Sub(335);
    let h = Holder();
    if (kind == 0) { inlineUnwrap(h, Some(keep)); }
    if (kind == 1) { letUnwrap(h, Some(keep)); }
    if (kind == 2) { typedLetUnwrap(h, Some(keep)); }
    if (kind == 3) { letUnwrapCast(h, Some(keep)); }
    if (kind == 4) { assignCast(h, keep); }
    if (kind == 5) { matchUnwrap(h, Some(keep)); }
    # `keep` is still referenced by the local; dropping the stored copy must not free it
    h.item = None;
    var junk: list[Obj] = [];
    var i = 0;
    while (i < 100) { junk.push(Obj(-1)); i = i + 1; }
    return keep.v;
}

func main(): void {
    let names = ["h.item = Some(po!)", "let c = po!; h.item = Some(c)", "let c: Obj = po!; h.item = Some(c)",
        "let s = po! as Sub; h.item = Some(s)", "x = p as Sub; h.item = Some(x)", "match (po) { Some(c) => h.item = Some(c) }"];
    var k = 0;
    while (k < 6) {
        println(trial(k).to_string() + "  " + names[k]);
        k = k + 1;
    }
}
```

```
$ loup build --runtime libos -o min && ./min
-1  h.item = Some(po!)                             <- freed and reused (want 335)
-1  let c = po!; h.item = Some(c)                  <- freed
335  let c: Obj = po!; h.item = Some(c)
-1  let s = po! as Sub; h.item = Some(s)           <- freed
-1  x = p as Sub; h.item = Some(x)                 <- freed
335  match (po) { Some(c) => h.item = Some(c) }
```

`loup run` of the same file (as host.scripted with `main();` appended) prints 335 on every line.
Expected: 335 on every line on every lane.

## Which forms are affected (libOS lane, 100 objects each)

Measured with a wider probe (`$LOUP_PG_SCRATCH/planner-native/p2/main.loup`): one object owned by a local, the
form under test stores it, the stored reference is dropped, the allocator is churned, the object is read back.

| form (`po: Obj?` parameter unless noted) | freed early |
| --- | --- |
| `h.item = Some(po!)`; also `Some(opt!)` for a local `var`/`let` Option, and `Some(other.item!)` | 100 |
| `let c = po!;` (or `var c = po!;`, or `let d = c;` after it), then `h.item = Some(c)` | 100 |
| `let s = po! as Sub;` or `po! as Obj`, then `h.item = Some(s)`; `h.item = Some(po! as Sub)` | 100 |
| `x = p as Sub;` (existing variable), then `h.item = Some(x)` | 100 |
| `let c: Obj = po!;` / `var c: Obj = po!;` / `let s: Sub = po! as Sub;`, then stored | 0 |
| `let n = po!; let s = n as Sub;` then `Some(s)` stored; `let s = p as Sub` from a parameter | 0 |
| `let c = po!;` then `h.obj = c` (non-Option field), `l.push(Some(c))`, `let o: Obj? = Some(c); h.item = o` | 0 |
| `match (po) { Some(c) => ... }`; `return po!` or `let p = po! as Sub; return p;` in a helper, stored by the caller | 0 |
| `x = po!` into a typed `var x: Obj`; `x = s` where `s` is a typed `let` | 0 |

So the missing retain is on `Some(v)` stored directly into an Option field when `v` is the unwrap / cast
expression itself or an unannotated binding of it. Writing the type on the binding avoids it.

## Workaround in loup-postgresql

Every `x!` / `x! as T` binding in source/backend/optimizer/ carries its type (`let c: T = x!;`,
`let s: Sub = x! as Sub;`); `Some(x!)` stored inline is hoisted into a typed `let`; casts are never assigned to an
existing variable. With that, the native plan runner gives the interpreter's results (CLAUDE.md pitfalls).

Related: native-downcast-not-retained.md (the `r = x! as T;` and inline `Some(x! as T)` forms, found in the
raw-parse actions; its "a `let` is enough" finding does not hold for an unannotated `let s = po! as Sub` whose
source is a parameter Option).
