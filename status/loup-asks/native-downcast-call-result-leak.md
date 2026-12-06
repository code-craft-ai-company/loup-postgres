# `f()! as Sub` never frees f's result natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), a call result that is force-unwrapped and narrowed in the
same expression (`let x = first(h)! as Sub;`, or `(first(h)! as Sub).v`) is never released: the object the
call returned stays alive after `x` and everything else that held it are gone. Binding the call result to a
local first (`let b = first(h); let x = b! as Sub;`) is freed correctly. (The opposite of
`native-downcast-not-retained.md`, where a narrowed value is released too early.)

It mattered here because grammar helpers did `let first = linitial(list)! as PublicationObjSpec;` and the
like: each such statement leaked its node tree natively. Worked around by binding first
(tools/gram/gen_actions.py's `hoist_call_casts` for the generated actions, and four hand-written helpers in
gram_support.loup).

Repro (package with this as `src/main.loup`; `loup build --runtime libos -o repro`; `./repro <mode> <n>`):

```loup
@mode(host.native)

class Base {
    pub let tag: int;
    pub func constructor(tag: int) { self.tag = tag; }
}

class Sub : Base {
    pub var v: int = 0;
    pub func constructor() { super(1); }
}

class Holder {
    pub var elems: list[Base?] = [];
    pub func constructor() {}
}

func first(h: Holder): Base? {
    return h.elems[0];
}

safe func one(mode: string, i: int): int {
    let h = Holder();
    let s = Sub();
    s.v = i;
    h.elems.push(Some(s));
    if (mode == "let-cast") {
        let x = first(h)! as Sub;
        return x.v;
    }
    if (mode == "read-through") {
        return (first(h)! as Sub).v;
    }
    # bound first, then cast
    let b = first(h);
    let x = b! as Sub;
    return x.v;
}

func main(): void {
    let argv = args();
    let n = argv[1].toInt();
    var i = 0;
    var acc = 0;
    while (i < n) {
        acc = acc + one(argv[0], i);
        i = i + 1;
    }
    println(acc.to_string());
}
```

Maximum RSS (`/usr/bin/time -f %M`) and `LOUP_ARC_LIVE=1`'s census at exit:

| mode | n = 1000 | n = 20000 |
| --- | --- | --- |
| let-cast | 880 KB, total=1000 | 3696 KB, total=20000 |
| read-through | 880 KB, total=1000 | 3696 KB, total=20000 |
| bound | 748 KB, total=0 | 748 KB, total=0 |

Expected: all flat, with `total=0`.
