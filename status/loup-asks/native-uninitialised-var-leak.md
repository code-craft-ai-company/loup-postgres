# Native: an object assigned to a `var` declared without a value is never freed (Loup 1.36.1)

Not filed. On the libOS lane (`loup build --runtime libos`), `var t: C;` followed by any assignment `t = f();`
keeps the object f returned (and all it holds) for good. The same variable with an initial value is freed, and so is
one bound by `let`.

```loup
@mode(host.native)

class Buf {
    pub var words: list[int];
    pub func constructor(n: int) { self.words = [n, n, n, n]; }
}
class Tup {
    pub let buf: Buf;
    pub var blk: int = 0;
    pub func constructor(n: int) { self.buf = Buf(n); self.blk = n; }
}
func form(n: int): Tup { return Tup(n); }

func viaPlain(n: int): int { var t: Tup; t = form(n); return t.blk; }
func viaIf(n: int): int { var t: Tup; if (n < 0) { t = form(1); } else { t = form(n); } return t.blk; }
func viaInit(n: int): int { var t = form(n); if (n < 0) { t = form(1); } return t.blk; }

func main(): void {
    var s = 0;
    var b = loup_arc_live() as int;
    for (i in 0..1000) { s = s + viaPlain(i); }
    print("plain {(loup_arc_live() as int) - b}\n");
    b = loup_arc_live() as int;
    for (i in 0..1000) { s = s + viaIf(i); }
    print("if {(loup_arc_live() as int) - b}\n");
    b = loup_arc_live() as int;
    for (i in 0..1000) { s = s + viaInit(i); }
    print("init {(loup_arc_live() as int) - b}\n");
}
```

prints `plain 2000`, `if 2000`, `init 0`: two objects per call are left. Assignments in `match` arms and
variables declared inside a loop body leak the same way.

Expected: the variable owns what is assigned to it, as an initialised one does.

In the server: `ModifyTableState.insertRow` chose between two tuples this way, and INSERT (also INSERT ... SELECT)
kept 2.6 KB per row; a million rows took 2.6 GB. The choice is now a helper's return value, and
`tools/lint/uninitialised_vars.py` finds new cases.
