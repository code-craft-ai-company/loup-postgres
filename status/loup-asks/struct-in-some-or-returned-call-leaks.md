# Two ways to lose a struct that holds a list

**Where:** native, `loup build --runtime libos`, our toolchain of 2026-12-29 (`tools/toolchain-commit`).

```loup
struct Num { let sign: int; let digits: list[int]; }
struct Er { let a: string; let b: int; }

# 1. a variable wrapped in Some and returned: 148 bytes a call
func one(n: int): Option[Num] { let r = Num(sign = 1, digits = [n, 1, 2]); return Some(r); }

# 2. a call returned whole whose argument is an owned Result: 190 bytes a call
func make(n: int): Result[Num, Er] { return Ok(Num(sign = 1, digits = [n, 1, 2])); }
func value(r: Result[Num, Er]): Num {
    match r { Ok(v) => { return v; } Err(e) => { return Num(sign = e.b, digits = []); } }
}
func two(n: int): Num { let r = make(n); return value(r); }
```

1. The copy that `Some(r)` makes is new and has one reference; the `loup_arc_retain` in front of the return adds a second
   one that nobody gives back. `return Some(Num(...))` has no such retain.
2. `two` never releases `r`: the value that `value` returns may point into it for all the caller knows, although it is a
   fresh copy. `let x = value(make(n)); return x;` releases it.

A third, smaller one: an `Option` inside a `Result` (`Result[Option[int], E]`) leaves the inner `Option` behind, 42 bytes a
call. And a `Result`'s list or bytes that is put into an enum in the `match` itself (`Ok(v) => { f.set(D.Bytes(v)); }`)
keeps the whole `Result`; passing `v` to a function that does the wrapping does not.

A fourth: the list that a function returns which calls ITSELF (`func f(a: int, b: int): list[int] { if (b > 5) { return
f(a, b - 1); } return [a, b]; }`) is never freed by any caller, 48 bytes and up a call. `returns_owned_fixpoint`
(codegen_llvm.loup, value_free.rs) is a least fixpoint, so a direct call of the function itself is never one of its own
owned producers. A call of itself can be taken as owned: the answer is one of the other returns'.

**Here:** `ExecChooseHashTableSize` in two functions; `FunctionCallInfo.setBytes`, `jsonbOrThrow`, the functions that return `Option` and throw their error, and
`numeric_to_number`'s last line.
