# `loup check` accepts a variant the enum does not have; natively the build fails late

Loup Lite 1.36.1. Found while adding a syscache lookup in `source/backend/executor/execExpr.loup`: the module
imports fmgr's `Datum` (no `Int` variant) and passed `Datum.Int(userid)` to `SearchSysCache1`, which takes the
catalog `Datum` (catstore). `loup check` and `loup test` on the unit files said nothing; the full native build
stopped after ~20 minutes in loup-llvm. The fix was `CatDatum.Int(...)` (`Datum as CatDatum` import).

## Repro

`src/cat.loup`:

```loup
@mode(host.dual)

pub enum Datum {
    Null,
    Int(v: int),
    Text(v: string),
}

pub func lookup(key: Datum): int {
    match (key) {
        Datum.Int(v) => { return v; }
        _ => { return -1; }
    }
}
```

`src/fm.loup`:

```loup
@mode(host.dual)

pub enum Datum {
    Word(v: int),
    Text(v: string),
}
```

`src/main.loup`:

```loup
@mode(host.dual)

from cat import (lookup)
from fm import (Datum)

func main(): void {
    # fm.Datum has no Int variant, and lookup wants cat.Datum.
    println(lookup(Datum.Int(42)));
}
```

## What happens

```
$ loup check src/main.loup
(no output, rc=0)
$ loup run src/main.loup
Uncaught TypeError: no method 'Int' on a value of type 'None'
  at main (src/main.loup:8:20)
$ loup build --runtime libos
error: [E-CODEGEN-UNHANDLED-METHOD] loup-llvm has no lowering for 1 method(s): `Int  (in main; receiver type ?)`
```

## Expected

`loup check` rejects `Datum.Int` (no such variant on `fm.Datum`) and, with a variant that does exist on both,
the argument type mismatch (`fm.Datum` passed where `cat.Datum` is wanted).

## Workaround here

Import the catalog enum as `Datum as CatDatum` in every module that also uses fmgr's `Datum` (already the
project convention); a slip is only caught by the interpreter at run time or by the native build.
