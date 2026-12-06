# Native: constant costs that dominate small per-call work (Loup 1.36.0, libOS lane)

Found while making the regex engine fast (tools/regex/bench.sh). None is wrong; each is a constant cost that
upstream C does not pay, and that adds up when a function runs once per row or once per character. Numbers on
the libOS lane (`loup build --runtime libos`), fastest of several runs on a loaded 8-core machine, from
`/mnt/data/myron/scratch/loup-postgresql/regex-perf/micro/main.loup` (the cases below are cut from it).

```loup
@mode(host.native)

from system.time import (monotonicNs);

class Big {                      # 10 list fields, like the regex matcher's per-call state
    pub var a1: list[int] = [];  # ... a2 .. a10 the same
    pub var n: int = 0;
    pub func constructor() {}
}

class Small {
    pub var n: int = 0;
    pub var m: int = 0;
    pub func constructor() {}
}

class SD {
    pub var str: string = "";
    pub func constructor() {}
}

func strBind(d: SD, i: int): int {
    let s = d.str;               # bind a string field to a local
    return s.byteAt(i);
}

func strField(d: SD, i: int): int { return d.str.byteAt(i); }

safe func main(): void {
    # time 1000 x Big() / Small(); 44000 x strBind / strField; 20 x a 2048-element fill
    var f: list[int] = [];
    for (var j = 0; j < 2048; j = j + 1) { f.push(0); }        # push
    var g: list[int] = [0];
    while (g.length() < 2048) { g = g + g; }                    # doubling
}
```

| construct | cost |
|---|---|
| `Big()` (10 empty `list[int]` fields + 1 int) | 758 ns |
| `Small()` (2 int fields) | 79 ns |
| so: each empty list field of a new object | about 68-150 ns (varies with load) |
| `let s = d.str` (string field to local), per call | +19 ns (27.6 ns a call against 8.4 ns) |
| `let r = v.re` (class field to local), per call | +19 ns (26.6 ns against 7.7 ns) |
| `l.push(x)` filling 2048 elements | 10.7 ns a push (22 us) |
| the same 2048 by `g = g + g` | 10.6 us |

Expected: an empty list field costs no allocation until first pushed (or one allocation for the object); a
`let` binding of a reference-typed field is a retain (a few ns); `push` with amortised growth is ~1-2 ns.

Workarounds used in this repository:
- regexec keeps its per-call matcher state (`ExecVars`, about 30 list fields, and the lazy DFAs) in the
  compiled `Regex` and reuses it (`execVarsFor` in source/backend/regex/regexec.loup): a regexec on a short
  subject went from ~5 us to ~0.1 us of set-up;
- the DFA scan loops bind fields to locals only for long scans (`LONGSCAN` in regexec.loup), so the ~20 ns
  binds are not paid by the ~300k short scans of a backreference match;
- regc_color's `initcm` copies a once-built all-WHITE colormap instead of pushing 2048 elements per compile.
