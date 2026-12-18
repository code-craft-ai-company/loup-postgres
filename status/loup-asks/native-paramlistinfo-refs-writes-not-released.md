# A list field's element read through an inherited field in a subclass method: every in-place write of that list field stops releasing the element it replaces (Loup 1.36.1, libOS lane)

loup-llvm's whole-program ownership pass (p2) treats a class's `list[<enum>]` field as owning its elements
only if every read of an element is one it understands. If one method of a SUBCLASS reads such an element
through a field the subclass INHERITS, the pass rejects the field: `self.state.pli.refs[i]`, or an untyped
`let prm = self.state.pli;` followed by `prm.refs[i]`. The debug output gives the reason as `handle: handle use`.
From then on, every in-place write `x.refs[k] = v` anywhere in the program is lowered without
`__loup_p2_list_old`, so the element it replaces is never released. The read can be a `match` that returns the
payload, a `let`, a push, or a call to a plain function: all of them are rejected.

The same read is accepted when it:
- goes through a typed local (`let st: E = self.state;`, `let q: Q = self.state.pli;`);
- happens in a method of the base class;
- happens in a free function that is given the field's value (`firstText(self.state)`).

## How it showed up (wave 14k)

`TidScanState.cursorParam` (nodeTidscan.loup, a subclass of ScanState : PlanState) read a refcursor parameter
as `let prm = self.state.es_param_list_info; ... match prm.refs[i] { Datum.Text(t) => { return t; } ... }`.
That made loup-llvm reject `ParamListInfo.refs`:

    [p2] field `ParamListInfo.refs` rejected in TidScanState.cursorParam: handle: handle use

Every PL/pgSQL assignment and FOR-loop step writes that field in place (`p.refs[dno] = ...` in
assignValue, refreshParams, exec_stmt_fori, ...), as do SQL-function arguments and trigger promises. In the
IR the branch had 13 `__loup_p2_list_old` calls against main's 29. Natively each such write leaked the
replaced Datum, about 40 bytes: `FOR i IN 1..5000 LOOP s := s + i` grew 94 bytes an iteration against main's
14. Fixed in 6c83ebf: the read moved into a free function `tidCursorParamValue(estate: EState, paramId)`,
called as `tidCursorParamValue(self.state, paramId)`. With the fix the IR has 29 calls again, and the debug
output lists `ParamListInfo.refs:1` in `elem_fields` with no rejection.

## Repro

Package with this as `src/main.loup`, then `loup build --runtime libos -o repro` and `./repro <n>`. The
generator and runner are `$LOUP_PG_SCRATCH/wave14-cursors/repro-listold/ask.py` and `ask.sh`.

```loup
@mode(host.native)

enum D {
    Word(v: int),
    Text(v: string),
}

class Q {
    pub var refs: list[D] = [];
    pub func constructor() { }
    pub modifier func add(r: D): void { self.refs.push(r); }
}

class E {
    pub var pli: Q;
    pub func constructor(q: Q) { self.pli = q; }
}

class Base {
    pub var state: E;
    pub func constructor(e: E) { self.state = e; }
}

func firstText(e: E): string {
    match e.pli.refs[0] {
        D.Text(t) => { return t; }
        _ => {}
    }
    return "";
}

class Sub : Base {
    pub func constructor(e: E) { super(e); }

    ## An element of Q.refs read through the inherited field `state`.
    pub func name(): string {
        match self.state.pli.refs[0] {          # good: `return firstText(self.state);`
            D.Text(t) => { return t; }
            _ => {}
        }
        return "";
    }
}

## Replaces an element in place: should release the D it replaces.
safe func setq(q0: Q, k: int): void {
    var q = q0;
    q.refs[0] = D.Word(k);
}

func main(): void {
    let n = args()[0].toInt();
    var q = Q();
    safe { q.add(D.Text("c")); }
    let s = Sub(E(q));
    let before = s.name();
    var k = 0;
    while (k < n) { setq(q, k); k = k + 1; }
    println(before);
}
```

| `Sub.name` reads | `__loup_p2_list_old` in setq | max RSS, n = 1,000 | max RSS, n = 1,000,000 | `LOUP_LLVM_P2_DEBUG=fields` |
| --- | ---: | ---: | ---: | --- |
| `self.state.pli.refs[0]` | 0 | 700 KB | 39,740 KB | `Q.refs` rejected in Sub.name: handle: handle use |
| `firstText(self.state)` | 1 | 700 KB | 700 KB | elem_fields=Q.refs:1 |
| `let st: E = self.state; st.pli.refs[0]` | 1 | 700 KB | 700 KB | elem_fields=Q.refs:1 |
| `let q: Q = self.state.pli;` then a push | 1 | 728 KB | 700 KB | elem_fields=Q.refs:1 |

The untyped `let prm = self.state.pli; ... prm.refs[0]` is rejected too: shapes tid1, tid2, tid3, tid4 and tid7 in
`repro-listold/gen.py` (run with `why.sh <shape>`). `LOUP_ARC_LIVE=1` reports `total=0 vobj=0` in both
cases, so the census does not count the leaked elements.

Expected: the inherited-field read is accepted like the typed one, or the rejection stays local to that read
rather than turning off releases for every write of the field.

## Finding the next one

`LOUP_LLVM_P2_DEBUG=fields` (environment of `loup build`, passed through to loup-llvm) prints one
`[p2] field `C.f` rejected in <fn>: <reason>` line per rejected field and, at the end,
`[p2] elem_fields=...`: the list fields whose elements are owned. Diff that line
between main and a branch to see which list fields a change cost. `LOUP_LLVM_P2_DEBUG=<function>` prints that
function's ownership summary. `$LOUP_PG_SCRATCH/wave14-cursors/irbuild.sh <tree> <name>` keeps the build's
`.ll` and counts `__loup_p2_list_old` calls.
