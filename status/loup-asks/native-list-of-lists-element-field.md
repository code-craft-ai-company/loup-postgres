# Reading a field of an element of a list of lists stops the release of that field everywhere (loup-llvm)

`class ExprState { pub var regref: list[Node?] = [None]; }`, and somewhere in the program

```
let states: list[list[ExprState]] = agg.directArgs;
let r = states[k][i].regref[0];
```

With that one expression in the program, `LOUP_LLVM_P2_DEBUG=fields` names `ExprState.regref` as rejected, and values that
in-place writes of `regref` replace are never freed, in all other functions too. The server grew by the size of every
value an expression computed.

Without the expression (a flat `list[ExprState]` with the first index and the count per call, element bound with
`let st = states[first + i];`) the field is accepted and the values are freed.

Wanted: an element read through a borrowed inner list is a borrow as well, as it is for a list of one level.
