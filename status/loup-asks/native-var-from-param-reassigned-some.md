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
