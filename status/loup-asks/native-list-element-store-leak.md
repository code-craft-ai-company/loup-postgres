# Storing into a list element never releases the element it replaces natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), `z.elems[i] = x` on a `list[Node?]` field keeps the old
element alive: the object that was at `i` is never freed, even after the list and everything else that held
it are gone. Building a new list with the replacement (`z.elems = e`) is freed correctly.

It mattered here because gram.y's `linitial($$) = ...` (gram_support.list_set) does that in
`opt_interval: DAY_P TO interval_second` and friends: one A_Const leaked per `interval '...' day to second`.
Worked around by rebuilding the element list in list_set.

Repro (package with this as `src/main.loup`; `loup build --runtime libos -o repro`; `./repro <mode> <n>`):

```loup
@mode(host.native)

class Node {
    pub let tag: int;
    pub func constructor(tag: int) { self.tag = tag; }
}

class NList : Node {
    pub var elems: list[Node?] = [];
    pub func constructor() { super(1); }
}

class Leaf : Node {
    pub var v: int = 0;
    pub func constructor() { super(2); }
}

func mk2(): NList {
    let l = NList();
    safe {
        l.elems.push(Some(Leaf()));
        l.elems.push(Some(Leaf()));
    }
    return l;
}

func setElem(l: NList?, i: int, x: Node?): void {
    let z = l!;
    safe { z.elems[i] = x; }
}

func setRebuild(l: NList?, i: int, x: Node?): void {
    let z = l!;
    var e: list[Node?] = [];
    for (var k = 0; k < z.elems.length(); k = k + 1) {
        if (k == i) { e.push(x); } else { e.push(z.elems[k]); }
    }
    safe { z.elems = e; }
}

safe func one(mode: string): int {
    let y: NList? = Some(mk2());
    if (mode == "set") {
        setElem(y, 0, Some(Leaf()));
        return 1;
    }
    setRebuild(y, 0, Some(Leaf()));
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

Maximum RSS (`/usr/bin/time -f %M`) and `LOUP_ARC_LIVE=1`'s census at exit:

| mode | n = 1000 | n = 20000 |
| --- | --- | --- |
| set | 904 KB, total=1000 | 3848 KB, total=20000 |
| rebuild | 776 KB, total=0 | 776 KB, total=0 |

Expected: both flat, `total=0`.
