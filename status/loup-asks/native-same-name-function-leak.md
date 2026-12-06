# Two top-level functions with the same name in different modules: callers stop freeing results natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), a top-level function whose name another module's top-level
function also has (the whole-program renamer `rename_colliding_defs` makes one of them `__q<module>_<name>`)
loses the release of what it returns: the caller of `a.app` below never frees the `Obj` it gets back, as
soon as `b.app` is part of the program — even when `b.app` is never called on that path. Renaming either
function (or deleting b.loup) makes it flat. Arguments are affected too: gram_support's
`list_length(l: NodeList?): int`, which has a twin in backend/nodes/list.loup, never freed the list it
was passed when that list was a call's result (`list_length(asList(x))`). That twin returns an `int`. A
small two-module program with an int-returning twin did not reproduce it, so the exact trigger is still
unknown; the name collision is the only thing that removing it changes.

It mattered here because the grammar's helper `gram_support.lappend` (upstream's `lappend` on the parser's
lists) and `backend/nodes/list.loup`'s `lappend` had the same name: every list of two or more elements built
by a grammar action leaked natively (most of raw_parser's ~21 KB per query). Worked around by renaming
(`gram_lappend`; also `catboot.typeTuple` → `bootTypeTuple`, `libm_cr_tan.reduce2` → `tanReduce2`), and by
dropping gram_support's copies of `list_nth` and `list_length` for nodes/list.loup's. About 85 other
top-level names are still defined in more than one module of the server (mostly libm and adt helpers).
`tools/leakcheck/dupfuncs.py` lists them.

Repro (package with `src/a.loup`, `src/b.loup`, `src/main.loup`; `loup build --runtime libos -o repro`):

```loup
# src/a.loup
@mode(host.dual)

pub class Obj {
    pub var kids: list[Obj] = [];
    pub func constructor() {}
}

## Appends x to l (in place) and returns l; a new list for None.
pub func app(l: Obj?, x: Obj): Obj? {
    match (l) {
        Some(y) => {
            let z = y;
            safe { z.kids.push(x); }
            return l;
        }
        None => { return Some(x); }
    }
}
```

```loup
# src/b.loup
@mode(host.dual)

from a import (Obj);

## Another module's function of the same name (not called in mode "a").
pub func app(l: Obj?, x: Obj): Obj {
    return x;
}
```

```loup
# src/main.loup
@mode(host.native)

from a import (Obj, app);
import b;

func one(mode: string): int {
    if (mode == "b") {
        let o = b.app(None, Obj());
        return 0;
    }
    let o = app(Some(Obj()), Obj());
    return 1;
}

func main(): void {
    let argv = args();
    let n = argv[1].toInt();
    var i = 0;
    var acc = 0;
    while (i < n) {
        acc = acc + one(argv[0]);
        i = i + 1;
    }
    println(acc.to_string());
}
```

Maximum RSS (`/usr/bin/time -f %M`) and `LOUP_ARC_LIVE=1`'s census at exit, `./repro <mode> <n>`:

| build | mode | n = 1000 | n = 20000 |
| --- | --- | --- | --- |
| as above | a | 1116 KB, total=2000 | 9436 KB, total=40000 |
| as above | b | 752 KB, total=0 | 752 KB, total=0 |
| b.loup's `app` renamed `appB` | a | 752 KB, total=0 | 752 KB, total=0 |
| b.loup's `app` renamed `appB` | b | 752 KB, total=0 | 752 KB, total=0 |

Expected: flat, and `total=0` (as with b.loup's function renamed).
