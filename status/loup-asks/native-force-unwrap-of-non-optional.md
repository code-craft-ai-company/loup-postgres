# `!` on a non-optional value is accepted, then ICEs natively on a field store (Loup 1.36.1)

`x!` where `x` is NOT an `Option` (here a class-typed field) passes `loup check` without a diagnostic and
`loup run` runs it (the `!` is a no-op). `loup build --runtime libos` then stops with an internal compiler
error when the bound variable's field is written. Expected: `loup check` rejects `!` on a non-optional
operand (or the native lowering treats it as the identity, like the interpreter).

Found in the server (wave 13c): `var exclRte = ns.p_rte!;` in `transformOnConflictClause`
(source/backend/parser/analyze_dml.loup), where `p_rte: RangeTblEntry` is not optional. Fixed there by
binding `var exclRte: RangeTblEntry = ns.p_rte;`.

Repro (package `ice`, `LOUPPATH=src`): `src/ice/m.loup`

```loup
@mode(host.dual)

pub class Rte {
    pub var relkind: int = 0;
    pub func constructor() { }
}

pub class Item {
    pub var rte: Rte;
    pub func constructor(r: Rte) { self.rte = r; }
}

pub func mark(it: Item): int {
    var r = it.rte!;
    r.relkind = 99;
    return it.rte.relkind;
}
```

`main.lphc`:

```loup
@mode(host.native)

from ice.m import (Rte, Item, mark);

func main(): void {
    println(mark(Item(Rte())).to_string());
}
```

- `loup check src/ice/m.loup`: no errors.
- `loup run` of a script calling `mark(Item(Rte()))`: prints `99`.
- `loup build --runtime libos`:

```
error: [E-BUILD-NATIVE] loup-llvm could not lower 1 construct(s):
  - internal compiler error [E_OWN_UNKNOWN_TYPE]: ownership decision `field-store` on register r15 of unknown
    type in `mark`, block 2 (r15 is defined by `loadlocal r15 slot5002216`)
```

Workaround: do not write `!` on a value that is not an `Option`; bind it with its type written.
