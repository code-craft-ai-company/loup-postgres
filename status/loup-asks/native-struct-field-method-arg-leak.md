# A struct-typed class field passed straight to a method call: every value stored in it leaks natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), a class field of struct type is freed (on reassignment
and in the finalizer) only if loup-llvm's whole-program analysis (`vb_owned_struct_fields`) proves every read
of it is consumed. Passing the field directly as an argument of a METHOD call (`self.s.err(self.last)`)
fails that proof, so the field falls back to `loup_arc_release`, which does nothing to a value block: every
struct ever stored in the field leaks, not just the one passed. The same field passed to a plain function
(`show(self.last2)`), or bound to a local before the method call (`let t = self.last3; self.s3.err(t)`), is
fine.

It mattered here because the grammar's error reporting did `s.syntaxError(message, self.lastToken)`: every
token the parser shifted (a 192-byte CoreToken stored in `lastToken`) leaked natively. The generated
`QualCost` walkers (`w.qualCostF("...", self.cost, flags)` in `backend/nodes/generated/pathnodes.loup`) had
the same shape. Worked around by binding the field to a local first (gram_support.loup's yyerror;
tools/nodes/gen_node_support.py).

Repro (package with this as `src/main.loup`; `loup build --runtime libos -o repro`; `./repro <mode> <n>`):

```loup
@mode(host.native)

struct Tok {
    pub let token: int;
    pub let str: string = "";
}

class Scanner {
    pub func constructor() {}
    pub func err(t: Tok): int { return t.token; }
}

func show(t: Tok): int { return t.token; }

## The struct field handed straight to a METHOD call.
class CtxMethod {
    pub let s: Scanner;
    pub var last: Tok = Tok(token = 0);
    pub func constructor() { self.s = Scanner(); }
    pub func use(): int { return self.s.err(self.last); }
}

## The same field handed to a plain function.
class CtxFunc {
    pub var last2: Tok = Tok(token = 0);
    pub func constructor() {}
    pub func use(): int { return show(self.last2); }
}

## The field bound to a local before the method call.
class CtxLocal {
    pub let s3: Scanner;
    pub var last3: Tok = Tok(token = 0);
    pub func constructor() { self.s3 = Scanner(); }
    pub func use(): int {
        let t = self.last3;
        return self.s3.err(t);
    }
}

safe func run(mode: string, n: int): int {
    var k = 0;
    if (mode == "method") {
        let c = CtxMethod();
        while (k < n) { c.last = Tok(token = k, str = "abc" + k.to_string()); k = k + 1; }
        return c.use();
    }
    if (mode == "func") {
        let c = CtxFunc();
        while (k < n) { c.last2 = Tok(token = k, str = "abc" + k.to_string()); k = k + 1; }
        return c.use();
    }
    let c = CtxLocal();
    while (k < n) { c.last3 = Tok(token = k, str = "abc" + k.to_string()); k = k + 1; }
    return c.use();
}

func main(): void {
    let argv = args();
    let n = argv[1].toInt();
    var i = 0;
    var acc = 0;
    while (i < n) {
        acc = acc + run(argv[0], 10);
        i = i + 1;
    }
    println(acc.to_string());
}
```

Maximum RSS (`/usr/bin/time -f %M`) and `LOUP_ARC_LIVE=1`'s census at exit (each of the n runs stores 11
Toks):

| mode | n = 1000 | n = 20000 |
| --- | --- | --- |
| method | 1828 KB, vobj=11000 | 23844 KB, vobj=220000 |
| func | 668 KB, vobj=0 | 668 KB, vobj=0 |
| local | 668 KB, vobj=0 | 668 KB, vobj=0 |

Expected: all flat, with `vobj=0`.
