# Calling a function-typed field on a `!`-unwrapped struct fails to lower natively (Loup 1.36.0)

Core §1-4.4 ("Calling a function held in a field"): `x.f(args)` calls the field's value, however `x` was
bound. With `x` bound from `opt!` (an `Option[S]` force-unwrapped), `loup build --runtime libos`
stops with `E-CODEGEN-UNHANDLED-METHOD`; `loup run` runs it. Bound from a plain call (`let e = make();`)
it builds and runs.

Repro: `src/fc/entries.loup`

```loup
@mode(host.dual)

pub struct Entry {
    pub let name: string;
    pub let invoke: fn(int): int;
}

pub func make(): Entry {
    return Entry(name = "double", invoke = func(x: int) => x * 2);
}

pub func maybe(): Option[Entry] {
    return Some(make());
}
```

`main.lphc` (any minimal `.lppkg` with `entry = "main.lphc"`, `LOUPPATH=src`):

```loup
@mode(host.native)

from fc.entries import (Entry, make, maybe);

func main(): void {
    let e = maybe()!;
    println(e.invoke(21).to_string());
}
```

```
$ loup run main.lphc
42
$ loup build --runtime libos -o fieldcall
error: [E-CODEGEN-UNHANDLED-METHOD] loup-llvm has no lowering for 1 method(s): `invoke  (in main; receiver type C:Entry)`
```

Workaround in loup-postgresql: read the field into a local first (`let g = e.invoke; g(21)`), or use
`callScalar` / `callInput` / `callOutput` from source/backend/utils/fmgr/builtins_int.loup, which do so.

(Since E12.1 the builtins_* tables are gone; `FunctionCallInvoke` in source/backend/utils/fmgr/fmgrapi.loup
reads `flinfo.fn_addr` into a local before calling it, for the same reason.)
