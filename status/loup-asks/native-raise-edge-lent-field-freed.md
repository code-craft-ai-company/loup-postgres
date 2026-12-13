# libOS native build: a list field lent to a call that raises is freed twice on the raise edge (Loup 1.36.1)

Status: KNOWN UPSTREAM, not filed: this is loup#2648 ("Use-after-free (sh.llvm, loup-build): a field lent to a
raising borrowing call is list_free'd on the raise edge after the binding's release already freed it", open,
Release 1.36.2). Reproduced here on the libOS lane (wave 13d, 2026-12-11). Worked around in loup-postgresql.

## The bug

`let b = mk(); f(b.items);` where `f` raises: the call lends `b.items` a count (`__loup_runtime_list_retain`).
On the raise edge the emitter releases the frame's bindings FIRST (`loup_arc_release(b)`; at zero b's finalizer
`__loup_runtime_value_drop`s the list field, which frees it whatever its count says) and only THEN releases the
lent count (`__loup_runtime_list_free(b.items)`): a decrement written into a freed block. The allocator's free
list is corrupted; a later allocation segfaults or hands out a live block. The normal path is correct (the lent
count goes right after the call, the binding at scope exit). `loup run` is correct.

It needs: a binding the frame owns (a call's or constructor's result) that holds the last count of its object; a
list (or dict) field of it passed straight as an argument; the callee raising. A parameter or a field read of
another object is not released to zero there, so it is safe.

## Repro (one file)

`main.loup` in a package with `entry = "main.loup"`, `delivery = "native"`; `loup build --runtime libos -o r3`.
`loup run main.loup` prints `caught 2000 bad 0`; the native build segfaults (exit 139) within the first rounds.
($LOUP_PG_SCRATCH/wave13-error-runaway/r3/; r4/ there is the fixed form, `caught 2000 bad 0`, census 0.)

```loup
@mode(host.native)

class Obj {
    pub var v: int;
    pub func constructor(v: int) { self.v = v; }
}

class Box {
    pub var items: list[Obj];
    pub func constructor(items: list[Obj]) { self.items = items; }
}

class Boom : Exception {
    pub func constructor() { super("boom"); }
}

func boom(a: list[Obj]): void {
    if (a.length() > 0) { throw Boom(); }
}

func mkBox(n: int): Box {
    var l: list[Obj] = [];
    var k = 0;
    while (k < n) {
        l.push(Obj(k));
        k = k + 1;
    }
    return Box(l);
}

# the frame owns `b` (a call's result); `b.items` is passed straight
func step(n: int): void {
    let b = mkBox(n);
    boom(b.items);
}

func churn(n: int): int {
    var keep: list[list[Obj]] = [];
    var k = 0;
    while (k < 20) {
        var l: list[Obj] = [];
        l.push(Obj(n));
        keep.push(l);
        k = k + 1;
    }
    var s = 0;
    for (l in keep) { s = s + l[0].v + l.length(); }
    return s;
}

func main(): void {
    var i = 0;
    var caught = 0;
    var bad = 0;
    while (i < 2000) {
        try {
            step(1 + i % 3);
        } catch (Boom as e) {
            caught = caught + 1;
        }
        if (churn(i) != 20 * i + 20) { bad = bad + 1; }
        i = i + 1;
    }
    print("caught " + caught.to_string() + " bad " + bad.to_string() + "\n");
}
```

The IR of `step`'s raise edge (`loup-llvm`, libOS lane):

```
eh_uw_1:
  %t22 = call i64 @loup_arc_release(i64 %t21)          ; b: finalizer value_drop-frees b.items
  %t24 = call i64 @__loup_runtime_list_free(i64 %t23)  ; the lent count of b.items: use after free
```

## Workarounds (both verified natively, r4)

- Read the field into a local first: `let l = b.items; boom(l);` (natively a copy, `__loup_runtime_value_copy`).
- Make the call in a helper that takes the object as a parameter: `func boomBox(b: Box) { boom(b.items); }`.

## In loup-postgresql

`select * from t, t;` raised "table name specified more than once" from `checkNameSpaceConflicts(pstate,
ps.p_namespace, item.nspace)` in transformFromClause (`item` = transformFromClauseItem's FromItem): the next
statement on any connection segfaulted in the allocator, and in the join regress test (more statements in
between) the corrupted heap ran the server to its 16 GB cap. `tools/leakcheck/uw_scan.py IR.ll` lists the
raise edges of this shape in a build's IR (`LOUP_DUMP_LLVM_IR=1`).
