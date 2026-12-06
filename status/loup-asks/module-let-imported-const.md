# Module-level `let` initializer sees an imported `const` as None (Loup 1.36.0, `loup run` / `loup test`)

A module-level `let` whose initializer reads a `const` imported from another module gets `None` for it,
both directly and through a function the initializer calls. A `const` of the same module works.

Repro (LOUPPATH=src):

`src/rp/consts.loup`
```loup
@mode(host.dual)

pub const COUNT: int = 3;
pub const NAMES: list[string] = ["a", "b", "c"];
```

`src/rp/user.loup`
```loup
@mode(host.dual)

from rp.consts import (COUNT, NAMES);

let DIRECT: int = COUNT;
let TABLE: dict[string, int] = build();

func build(): dict[string, int] {
    var d: dict[string, int] = {};
    var i = 0;
    while (i < COUNT) {
        d[NAMES[i]] = i;
        i = i + 1;
    }
    return d;
}

pub func direct(): int { return DIRECT; }
pub func lookup(s: string): int {
    if (TABLE.contains(s)) { return TABLE[s]; }
    return -1;
}
```

`main.lpscr`
```loup
@mode(host.scripted)

from rp.user import (lookup);

println(lookup("b").to_string());
```

`loup run main.lpscr`:
```
Uncaught TypeError: a value of type 'int' and a value of type 'None' have no ordering
  at build (src/rp/user.loup:10:12)
```
Without `TABLE`, `direct()` returns None (prints as the empty string) instead of 3. Moving the `let`
below `build` changes nothing. Expected: 1 (and 3).

Workaround used in `source/common/keywords.loup`: build the table lazily on the first lookup
(a module `var` plus a `built` flag), so the imported constants are read after module initialisation.
