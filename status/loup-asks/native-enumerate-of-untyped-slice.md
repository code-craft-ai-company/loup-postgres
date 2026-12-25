# Native: `enumerate()` of an untyped local holding a slice has no lowering

Found on Loup 1.36.1 (2026-12-25), libOS lane.

```loup
@mode(host.native)
func t(r: list[int]): int {
    var n = 0;
    let b = r.slice(0, 2);
    for ((i, c) in b.enumerate()) { if (c == 58) { n = n + i + 1; } }
    return n;
}
```

`loup build --runtime libos` stops with `E-CODEGEN-UNHANDLED-METHOD: loup-llvm has no lowering for 1 method(s):
enumerate (in t; receiver type L(i))`. `loup check` and `loup test` accept the code. With `let b: list[int] = ...`, or
over the parameter itself, it builds and runs correctly.

Asked for: a lowering for the untyped local too, or the refusal from `loup check`.

Here: `tools/lint/slice_enumerate.py` finds such loops.
