# A field named like a standard library method makes every release "write anything"

**Where:** loup's `main` of 2026-12-28 (our toolchain, `tools/toolchain-commit`); the may-write summary,
`source/runtime/compiler/ir/may_write.loup` and its twin `source/bootstrap/loup-compiler/src/ir/lower_mir/may_write.rs`.

**What happens.** For a call `x.m(...)` the summary adds the methods named `m`, the functions named `m` and, when any
class or struct of the program has a field `m` (or there is a global `m`), every function that is used as a value.
It adds the last two also when the checker has resolved `m` to a method of `x`'s type, where no field can be meant.

So a program with a struct field named `minus` gives `core.time`'s `Duration.operator -`, which calls
`this.minus(other)`, the effects of all function values. `net.tcp`'s finalizers use it, and every release may run a
finalizer: every release may write anything. In our server that

- held or copied list arguments around most calls that release something, and
- took 18 list fields out of `elem_fields`: what `o.xs[i] = v` replaces was never released.

**Repro:** a program that imports `net.tcp`, uses one function as a value that writes a list, and has
`struct S { let minus: bool; }`; `LOUP_MAYWRITE_DUMP=<any function that releases an object>` shows the world. Rename the
field: it is gone.

**Ask:** where `recv_method` has an entry for the receiver (the checker resolved the method), add neither the edge to
functions of the name nor the one to function values.

**The same with methods (2027-01-01):** a method of the program with the name is added as well when the receiver is a
built-in type. The Python runtime's `toInt` (which can run any Python code) was taken for the string's `toInt` in
`finalize -> toString -> encodeComponent -> toInt`, and eight `list[Datum]` fields were never released again.
`LOUP_MAYWRITE_PATH="M:finalize,V"` (on our branch of loup) prints such a way.

**Here:** the field is renamed, and `tools/lint/finalizers.py` looks for such names.
