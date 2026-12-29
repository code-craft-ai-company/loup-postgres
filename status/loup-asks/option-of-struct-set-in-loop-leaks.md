# An Option of a struct with lists, set in a loop, leaks the lists

**Where:** native, `loup build --runtime libos`, our toolchain of 2026-12-29 (`tools/toolchain-commit`).

```loup
struct Cand { let oid: int; let args: list[int]; let nums: list[int]; }

func best(rc: list[Cand]): list[int] {
    var b: Option[Cand] = None;
    for (c in rc) { if (c.oid == 1) { b = Some(c); break; } }
    match (b) { None => { return []; } Some(x) => { return x.args; } }
}
```

Every call leaves the copies of `args` and `nums` behind: 245 bytes with lists of two and one elements. Nothing leaks
with the index of the element kept instead of the element, nor when `Cand` is a class.

**Here:** `FuncCandidate` is a class.
