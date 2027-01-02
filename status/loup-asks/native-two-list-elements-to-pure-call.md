# Two list elements passed straight to a pure function: the list never releases replaced elements

Found 2027-01-02 on Loup's main of December 2026 (self-hosted loup-llvm), as `ExprState.regref` rejected in
`textOpDone: element borrow across a hazard` (`LOUP_LLVM_P2_DEBUG=@`).

`f(o.xs[i], o.ys[j])`, where the elements are enums with a string payload and `f` writes nothing (so that it is in
`pure_fns`), makes the field `o.xs` fail the element check: every value that a store into `o.xs` replaces, anywhere in
the program, stays allocated.

Why: `p2_check_elem_read` puts the first element into `g.window`, since its only use is a call of a pure function.
`p2_window_violations` then finds it live across the read of the second element, and `p2_is_hazard` counts that read
(a runtime call that writes nothing) as a hazard. When `f` is not pure the element takes a count after the read instead,
and nothing is rejected: making `f` simpler makes the program leak. Calls for which `p2_pure_runtime_call` holds, and the
element reads, should not be hazards.

```loup
enum Dm { Word(v: int), Text(v: string) }
class St { pub var xs: list[Dm]; pub var ys: list[Dm]; ... }
func same(a: Dm, b: Dm): bool { match (a) { Dm.Text(x) => { match (b) { Dm.Text(y) => { return x == y; }
    _ => { return false; } } } _ => { return false; } } }
func step(edits st: St): bool { return same(st.xs[0], st.ys[1]); }    # xs is rejected
```
300,000 rounds of a store into `xs[0]` and a call of `step` keep 63 MB; with `let a = st.xs[0]; let b = st.ys[1];
same(a, b)` 13 MB, and nothing is rejected.

Workaround here: bind each element to a `let` first. `tools/leakcheck/unfreed_types.sh BUILD_LOG` finds the cases.
