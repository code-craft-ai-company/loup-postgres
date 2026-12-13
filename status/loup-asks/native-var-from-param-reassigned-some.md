# Native: `var a = param; ... a = Some(x)` (x built from `param`) makes a self-referencing node

Loup Lite 1.36.1, `loup build --runtime libos` (native). `loup run` is correct.

Found in `make_partition_op_expr` (source/backend/partitioning/partbounds.loup, wave 13e): the key operand
was `var a1 = arg1;` and, when the key needs a RelabelType, `a1 = Some(relabel_of(arg1))`. Natively the
RelabelType ended up as its own `arg` (a cycle), so every walker over the partition constraint recursed until
the stack overflowed: any INSERT into, or `pg_get_partition_constraintdef` of, a partition with a `varchar`
key (relabeled to `text`) killed the server, which made `partition_prune` and `partition_join` die in pg_regress.

## Repro

`main.loup` in a package with `entry = "main.loup"`, `delivery = "native"`:

```loup
@mode(host.native)

class Node {
    pub var tag: int = 0;
    pub func constructor() {}
}

class Var : Node {
    pub var attno: int = 0;
    pub func constructor(a: int) { super(); self.tag = 1; self.attno = a; }
}

class Relabel : Node {
    pub var arg: Node? = None;
    pub func constructor() { super(); self.tag = 2; }
}

class OpExpr : Node {
    pub var args: list[Node?] = [];
    pub func constructor() { super(); self.tag = 3; }
}

safe func mkRelabel(arg: Node?): Relabel {
    let r = Relabel();
    r.arg = arg;
    return r;
}

safe func mkOp(a: Node?, b: Node?): OpExpr {
    let o = OpExpr();
    o.args = [a, b];
    return o;
}

safe func opExpr(arg1: Node?, arg2: Node?, relabel: bool): Node? {
    var a1 = arg1;
    if (a1 != None and a1!.tag != 9 and relabel) {
        let rl = mkRelabel(arg1);
        let rn: Node = rl;
        a1 = Some(rn);
    }
    let op = mkOp(a1, arg2);
    let on: Node = op;
    return Some(on);
}

safe func opExprNoUnwrap(arg1: Node?, arg2: Node?, relabel: bool): Node? {
    var a1 = arg1;
    if (arg1 != None and relabel) {
        let rl = mkRelabel(arg1);
        let rn: Node = rl;
        a1 = Some(rn);
    }
    let op = mkOp(a1, arg2);
    let on: Node = op;
    return Some(on);
}

safe func operand(arg1: Node?, relabel: bool): Node? {
    match (arg1) {
        Some(a) => {
            if (a.tag == 9 or not relabel) { return arg1; }
            let rl = mkRelabel(arg1);
            let rn: Node = rl;
            return Some(rn);
        }
        None => { return None; }
    }
}

safe func opExprFixed(arg1: Node?, arg2: Node?, relabel: bool): Node? {
    let a1 = operand(arg1, relabel);
    let op = mkOp(a1, arg2);
    let on: Node = op;
    return Some(on);
}

func depth(n: Node?, d: int): int {
    if (d > 50) { return d; }
    match (n) {
        Some(x) => {
            if (x.tag == 2) { let r = x as Relabel; return depth(r.arg, d + 1); }
            if (x.tag == 3) {
                let o = x as OpExpr;
                var m = d;
                for (a in o.args) { let k = depth(a, d + 1); if (k > m) { m = k; } }
                return m;
            }
            return d;
        }
        None => { return d; }
    }
}

func quals(mode: int): list[Node?] {
    let v = Var(1);
    let vn: Node = v;
    let keyCol: Node? = Some(vn);
    var out: list[Node?] = [];
    if (mode == 2) {
        out.push(opExprFixed(keyCol, None, true));
        out.push(opExprFixed(keyCol, None, true));
    } else if (mode == 1) {
        out.push(opExprNoUnwrap(keyCol, None, true));
        out.push(opExprNoUnwrap(keyCol, None, true));
    } else {
        out.push(opExpr(keyCol, None, true));
        out.push(opExpr(keyCol, None, true));
    }
    return out;
}

func run(mode: int): void {
    var all: list[list[Node?]] = [];
    for (var i = 0; i < 5; i = i + 1) {
        let q = quals(mode);
        all.push(q);
        var junk: list[Node] = [];
        for (var j = 0; j < 50; j = j + 1) { let o = OpExpr(); let jn: Node = o; junk.push(jn); }
    }
    var line = "";
    for (q in all) { for (e in q) { line = line + depth(e, 0).to_string() + " "; } }
    print(line + "\n");
}

# Each opExpr is OpExpr(Relabel(Var), None): depth 2. Prints three lines of ten 2s.
func main(): void {
    run(0);
    run(1);
    run(2);
}
```

```
$ loup build --runtime libos -o min && ./min
51 51 51 51 51 51 51 51 51 51
51 51 51 51 51 51 51 51 51 51
2 2 2 2 2 2 2 2 2 2
$ loup run main.loup
2 2 2 2 2 2 2 2 2 2
2 2 2 2 2 2 2 2 2 2
2 2 2 2 2 2 2 2 2 2
```

51 is the depth cap of `depth`: the Relabel reaches itself. Modes 0 and 1 (with or without `a1!` in the
condition) both break; the variable initialised from the parameter and then reassigned with `Some(...)` is
enough (presumably the reassignment releases the parameter's object, which the `var` never retained, and the
Relabel is then allocated where it was).

## Workaround

No `var` initialised from a parameter and reassigned: compute the value in a helper that returns it
(`operand` above, `partKeyOperand` in partbounds.loup), and bind it with `let`.

## Update (wave 14a, 2026-12-13): what actually triggers it

The new value does NOT need to hold the parameter's object. The trigger is: a `var` initialised from an
OPTIONAL parameter (`var a1 = arg1;`), reassigned INSIDE AN INNER BLOCK to `Some(x)` where `x` is a `let` of that
block that holds the only reference to a new object. Natively `a1` does not retain `x`, so `x` is freed when the
block ends and its memory is reused (in the repro by the next `OpExpr`, which then appears as its own argument).
Shapes measured (program below; `loup run` prints sane trees for every mode):

| mode | shape | native |
|---|---|---|
| 0 (A) | the ask's: `a1 = Some(rn)`, `rn` a block `let` of `mkRelabel(arg1)` | broken |
| 1 (B) | same, but the new node does not hold `arg1` | broken |
| 5 (F) | parameter `Relabel?`, `a1 = Some(rl)` with no upcast | broken |
| 2, 3 (C, D) | the block `let` is the parameter's own object (lappend / bms_add_member style) | ok |
| 4 (E) | `var a1: Node? = None` (not from a parameter) | ok |
| 6 (G) | the new node's `let` at function scope, only the assignment in the block | ok |
| 7, 10 (H, K) | `a1 = Some(call())` directly, unconditional or in a block | ok |
| 8, 9 (I, J) | non-optional parameter and `var`, `a1 = rn` in a block | ok |
| 11 (L) | `b = Some(v)`, `v` a block `let` downcast of the parameter (the caller owns it) | ok |
| 12, 13 (M, N) | `a1 = o`, `o` a block `let` of type `Node?` (no `Some(...)` at the assignment) | ok |

The wave 13e scan listed 11 functions by the narrower description; of them only transformAssignmentIndirection
(analyze_dml.loup: `basenode = Some(ctest)`, a fresh CaseTestExpr) has the shape. A scan of the whole tree for
`var X = <param>;` ... `X = Some(<block let>)` found one more, coerce_type's ConvertRowtypeExpr branch
(parse_coerce.loup: `arg = Some(up_arg)`). Both rewritten (helper / direct field store) in wave 14a.

```loup
@mode(host.native)

class Node {
    pub var tag: int = 0;
    pub func constructor() {}
}

class Var : Node {
    pub var attno: int = 0;
    pub func constructor(a: int) { super(); self.tag = 1; self.attno = a; }
}

class Relabel : Node {
    pub var arg: Node? = None;
    pub func constructor() { super(); self.tag = 2; }
}

class OpExpr : Node {
    pub var args: list[Node?] = [];
    pub func constructor() { super(); self.tag = 3; }
}

class Bag : Node {
    pub var items: list[int] = [];
    pub func constructor() { super(); self.tag = 4; }
}

safe func mkRelabel(arg: Node?): Relabel {
    let r = Relabel();
    r.arg = arg;
    return r;
}

safe func mkOp(a: Node?, b: Node?): OpExpr {
    let o = OpExpr();
    o.args = [a, b];
    return o;
}

# A: the ask's shape (new value holds the parameter)
safe func shapeA(arg1: Node?, relabel: bool): Node? {
    var a1 = arg1;
    if (arg1 != None and relabel) {
        let rl = mkRelabel(arg1);
        let rn: Node = rl;
        a1 = Some(rn);
    }
    let op = mkOp(a1, None);
    let on: Node = op;
    return Some(on);
}

# B: the new value does not hold the parameter
safe func shapeB(arg1: Node?, relabel: bool): Node? {
    var a1 = arg1;
    if (arg1 != None and relabel) {
        let rl = mkRelabel(None);
        let rn: Node = rl;
        a1 = Some(rn);
    }
    let op = mkOp(a1, arg1);
    let on: Node = op;
    return Some(on);
}

# C: the same object returned (lappend / bms_add_member style), reassigned in a loop
safe func addTo(n: Node?, v: int): Bag {
    match (n) {
        Some(x) => {
            let b = x as Bag;
            var bb = b;
            bb.items.push(v);
            return b;
        }
        None => {
            let r = Bag();
            r.items.push(v);
            return r;
        }
    }
}

safe func shapeC(arg1: Node?): Node? {
    var a1 = arg1;
    for (var i = 0; i < 3; i = i + 1) {
        let b = addTo(a1, i);
        let bn: Node = b;
        a1 = Some(bn);
    }
    let op = mkOp(a1, None);
    let on: Node = op;
    return Some(on);
}

# D: the same object, `a1 = Some(f(a1))` directly
safe func shapeD(arg1: Node?): Node? {
    var a1 = arg1;
    for (var i = 0; i < 3; i = i + 1) { a1 = Some(addTo(a1, i)); }
    let op = mkOp(a1, None);
    let on: Node = op;
    return Some(on);
}


# E: var not from a parameter
safe func shapeE(arg1: Node?, relabel: bool): Node? {
    var a1: Node? = None;
    if (relabel) {
        let rl = mkRelabel(None);
        let rn: Node = rl;
        a1 = Some(rn);
    }
    let op = mkOp(a1, arg1);
    let on: Node = op;
    return Some(on);
}

# F: from a parameter, new value without upcast (Relabel? param type)
safe func shapeF(arg1: Relabel?, relabel: bool): Node? {
    var a1 = arg1;
    if (relabel) {
        let rl = mkRelabel(None);
        a1 = Some(rl);
    }
    var x: Node? = None;
    match (a1) { Some(r) => { let rn: Node = r; x = Some(rn); } None => {} }
    let op = mkOp(x, None);
    let on: Node = op;
    return Some(on);
}

# G: from a parameter, new value bound at function scope
safe func shapeG(arg1: Node?, relabel: bool): Node? {
    var a1 = arg1;
    let rl = mkRelabel(None);
    let rn: Node = rl;
    if (relabel) {
        a1 = Some(rn);
    }
    let op = mkOp(a1, arg1);
    let on: Node = op;
    return Some(on);
}

# H: from a parameter, unconditional reassignment in the same scope from a call
safe func shapeH(arg1: Node?): Node? {
    var a1 = arg1;
    a1 = Some(mkRelabel(None));
    let op = mkOp(a1, arg1);
    let on: Node = op;
    return Some(on);
}


# I: non-optional parameter, new object from an inner let
safe func shapeI(arg1: Node, relabel: bool): Node {
    var a1 = arg1;
    if (relabel) {
        let rl = mkRelabel(None);
        let rn: Node = rl;
        a1 = rn;
    }
    let op = mkOp(Some(a1), Some(arg1));
    let on: Node = op;
    return on;
}

# J: non-optional, same class, inner let from a call, no upcast
safe func shapeJ(arg1: Relabel, relabel: bool): Node {
    var a1 = arg1;
    if (relabel) {
        let rl = mkRelabel(None);
        a1 = rl;
    }
    let an: Node = a1;
    let op = mkOp(Some(an), None);
    let on: Node = op;
    return on;
}


# K: from a parameter, inner block, direct call result (a new object)
safe func shapeK(arg1: Node?, relabel: bool): Node? {
    var a1 = arg1;
    if (relabel) {
        a1 = Some(mkRelabel(None));
    }
    let op = mkOp(a1, arg1);
    let on: Node = op;
    return Some(on);
}

# L: from a parameter, inner block, downcast of the parameter (object owned by the caller)
safe func shapeL(arg1: Node?, relabel: bool): Node? {
    var a1: Node? = None;
    var b = arg1;
    if (relabel) {
        let v: Var = arg1! as Var;
        b = Some(v);
    }
    let op = mkOp(b, None);
    let on: Node = op;
    return Some(on);
}


# M: optional parameter var, inner optional let holding a new object
safe func shapeM(arg1: Node?, relabel: bool): Node? {
    var a1 = arg1;
    if (relabel) {
        let rl = mkRelabel(None);
        let rn: Node = rl;
        let o: Node? = Some(rn);
        a1 = o;
    }
    let op = mkOp(a1, arg1);
    let on: Node = op;
    return Some(on);
}

# N: optional parameter var, inner let of a call returning an optional new object
safe func mkOpt(): Node? { let r = mkRelabel(None); let n: Node = r; return Some(n); }
safe func shapeN(arg1: Node?, relabel: bool): Node? {
    var a1 = arg1;
    if (relabel) {
        let o = mkOpt();
        a1 = o;
    }
    let op = mkOp(a1, arg1);
    let on: Node = op;
    return Some(on);
}



func depth(n: Node?, d: int): string {
    if (d > 3) { return "CYCLE"; }
    match (n) {
        Some(x) => {
            if (x.tag == 2) { let r = x as Relabel; return "R(" + depth(r.arg, d + 1) + ")"; }
            if (x.tag == 3) {
                let o = x as OpExpr;
                var s = "Op(";
                for (a in o.args) { s = s + depth(a, d + 1) + ","; }
                return s + ")";
            }
            if (x.tag == 4) { let b = x as Bag; return "Bag" + b.items.length().to_string(); }
            if (x.tag == 1) { return "Var"; }
            return "?" + x.tag.to_string();
        }
        None => { return "-"; }
    }
}

func run(mode: int): void {
    var keep: list[Node?] = [];
    var outs: list[Node?] = [];
    for (var i = 0; i < 4; i = i + 1) {
        var kn: Node? = None;
        if (mode >= 2 and mode <= 3) {
            let b = Bag();
            let bn: Node = b;
            kn = Some(bn);
        } else {
            let v = Var(1);
            let vn: Node = v;
            kn = Some(vn);
        }
        keep.push(kn);
        if (mode == 0) { outs.push(shapeA(kn, true)); }
        if (mode == 1) { outs.push(shapeB(kn, true)); }
        if (mode == 2) { outs.push(shapeC(kn)); }
        if (mode == 3) { outs.push(shapeD(kn)); }
        if (mode == 4) { outs.push(shapeE(kn, true)); }
        if (mode == 5) { let rr = Relabel(); let ro: Relabel? = Some(rr); outs.push(shapeF(ro, true)); }
        if (mode == 6) { outs.push(shapeG(kn, true)); }
        if (mode == 7) { outs.push(shapeH(kn)); }
        if (mode == 8) { let kk: Node = kn!; let r8 = shapeI(kk, true); outs.push(Some(r8)); }
        if (mode == 10) { outs.push(shapeK(kn, true)); }
        if (mode == 11) { outs.push(shapeL(kn, true)); }
        if (mode == 12) { outs.push(shapeM(kn, true)); }
        if (mode == 13) { outs.push(shapeN(kn, true)); }
        if (mode == 9) { let rr = Relabel(); let r9 = shapeJ(rr, true); outs.push(Some(r9)); }
        var junk: list[Node] = [];
        for (var j = 0; j < 50; j = j + 1) { let o = Relabel(); let jn: Node = o; junk.push(jn); }
    }
    var line = "mode " + mode.to_string() + ":";
    for (k in keep) { line = line + " " + depth(k, 0); }
    line = line + " |";
    for (o in outs) { line = line + " " + depth(o, 0); }
    print(line + "\n");
}

func main(): void {
    run(0);
    run(1);
    run(2);
    run(3);
    run(4);
    run(5);
    run(6);
    run(7);
    run(8);
    run(9);
    run(10);
    run(11);
    run(12);
    run(13);
}
```
