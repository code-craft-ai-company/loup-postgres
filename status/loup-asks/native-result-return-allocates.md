# Every `Result` / `Option` return heap-allocates natively (Loup 1.36.0)

Not a correctness bug, but a cost: with `loup build --runtime libos`, returning `Ok(v)` / `Some(v)` from a
function allocates even when the payload is an `int` and the caller matches it at once. A plain `int`
return (errors thrown) costs 7 ns per call; the same function returning `Result[int, E]` costs 115-180 ns,
whatever E is. Escape analysis or an unboxed (tag + payload in registers) return for small enums would remove
it. It decides the per-call cost of every SQL function here, since the adt functions return
`Result[T, ErrorData]` for soft errors.

Repro (`main.loup`, any minimal native `.lppkg`; run with `10000000`):

```loup
@mode(host.native)
import system.time;

func addOpt(a: int, b: int): Option[int] {
    let r = a + b;
    if (r > 2147483647) { return None; }
    return Some(r);
}

func addRes(a: int, b: int): Result[int, int] {
    let r = a + b;
    if (r > 2147483647) { return Err(1); }
    return Ok(r);
}

func addPlain(a: int, b: int): int {
    let r = a + b;
    if (r > 2147483647) { throw Exception("integer out of range"); }
    return r;
}

func main(): void {
    let n = args()[0].toInt();
    var t = system.time.monotonicNs();
    var acc = 0;
    for (var i = 0; i < n; i = i + 1) {
        match addOpt(acc, i % 1000) { Some(v) => { acc = v % 999983; } None => { acc = 0; } }
    }
    println("Option[int]      " + ((system.time.monotonicNs() - t) / n).to_string() + " ns/op " + acc.to_string());
    t = system.time.monotonicNs();
    acc = 0;
    for (var i = 0; i < n; i = i + 1) {
        match addRes(acc, i % 1000) { Ok(v) => { acc = v % 999983; } Err(e) => { acc = 0; } }
    }
    println("Result[int, int] " + ((system.time.monotonicNs() - t) / n).to_string() + " ns/op " + acc.to_string());
    t = system.time.monotonicNs();
    acc = 0;
    for (var i = 0; i < n; i = i + 1) { acc = addPlain(acc, i % 1000) % 999983; }
    println("int              " + ((system.time.monotonicNs() - t) / n).to_string() + " ns/op " + acc.to_string());
}
```

Measured (x86-64, libOS lane): Option[int] 114 ns, Result[int, int] 148 ns, Result[int, string] 137 ns,
Result[int, ErrorData] 180 ns, Result[bool, ErrorData] 167 ns, Result[string, ErrorData] 218 ns; int 7 ns.

Workaround in loup-postgresql: functions that need no soft errors can throw `PgError` and return the bare
value (specs/fmgr.md, "Cost"); input functions keep `Result` for InputFunctionCallSafe.
