# Nine common shapes that kept memory natively (found on 1.36.3, fixed on the loup branch of this project)

Each one leaked 30 to 350 bytes per statement of the server. All were found by `lk1`-style runs (3,000 executions of one
statement, growth of the resident size) and then made again in a program of ten lines.

| Shape | What stayed | Stage0 | loup-llvm |
|---|---|---|---|
| `return Some(build(k))` where `build` lends the list it returns to an `edits` parameter first | the list | fixed | fixed |
| `match f() { Text(s) => ..., Bytes(b) => { return g(b); } }` where `g` returns a list built from `b` | every payload of that enum | fixed | fixed |
| `match f() { Ok(v) => { return Ok(g(v)); } }` where `g` copies by `v.slice(..)` | the list | fixed | fixed |
| `a == mk()`, `a != mk()`, `mk() != a` for a class, an interface or an `Option` of a class | the object of `mk()` | fixed | fixed |
| `g(o!)` where `o` is a `var o: string?` assigned in an inner block | the string | fixed (loup#4936) | fixed |
| `match mk() { Some(b) => { ... b[0] ... } }` over an `Option[list]` | the list | open | was never affected |
| `return Row(v = f1(v0))` where the answer comes up a chain of more than three functions, each written before the one it calls | the enum `v0` and all it holds | fixed | fixed (test `memory/answer_long_chain`) |
| an answer built of the bytes `b[i]` of an enum's `bytes` payload (`match d { Bytes(b) => ... }`) | the enum | fixed | fixed (test `memory/bytes_payload_answer`) |
| `es.cur = Some(e)` where `cur` is a class field of type `S?` and `S` a struct with strings; a class field of type `S` | the struct and its strings, at each write and at the object's end | open | open |

Without the fix: bind the value first (`let q = mk(); if (a == q)`, `let s = o!; g(s)`), and
keep a struct in a `list[S]` field with one element instead of an `S?` field (PL/pgSQL's `cur_error`).
