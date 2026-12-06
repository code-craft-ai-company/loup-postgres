# An imported class named `Result` loses to the built-in `Result` in type positions (Loup 1.36.0)

When a module imports a class called `Result`, constructor calls (`Result()`) find the imported class, but
type annotations and casts (`r: Result`, `x as Result`, `): Result`) resolve to the built-in `Result` type.
The imported class's fields then do not exist. Under `loup run` this is reported. Under
`loup build --runtime libos`, a cast such as `let r = plan as Result;` followed by `r.targetlist` type-checks
but fails during lowering:

```
internal compiler error [E_OWN_UNKNOWN_TYPE]: ownership decision `retain` on register r308 of unknown type in
`set_plan_refs`, block 76 (r308 is defined by `getfield r308 r307 "targetlist"`)
```

The generated node class `backend.nodes.generated.plannodes.Result` (upstream's Result plan node) is affected.

Repro (two files in one directory, `LOUPPATH=.`):

`nodes.loup`
```loup
@mode(host.dual)

pub class Result {
    pub var n: int = 0;
}
```

`main.loup`
```loup
@mode(host.scripted)

from nodes import (Result);

func viaParam(r: Result): int {
    return r.n;
}

let r = Result();
println(r.n);
println(viaParam(r));
```

```
$ LOUPPATH=. loup run main.loup
main.loup:10:12: error[E0001]: type 'Result' has no member 'n'
```

Expected: an imported name shadows the built-in, so `r: Result` means `nodes.Result` and the program prints `0` twice.

Workaround in loup-postgresql: import the class under another name with
`from backend.nodes.generated.plannodes import (Result as ResultPlan, ...)`. This is used in
source/backend/optimizer/plan/setrefs.loup and createplan.loup.
