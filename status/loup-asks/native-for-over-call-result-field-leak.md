# `for (t in f().items)` never frees what f returned natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), a `for` loop over a list field read straight off a call
result (`for (t in st.rel(0).rows)`) never releases the object the call returned. That object, the list and
every element stay alive for good. Binding the call result first (`let r = st.rel(0); for (t in r.rows)`)
is freed correctly. A related case is `native-downcast-call-result-leak.md` (`(f()! as T).x`).

It mattered here because catboot.loup walked `st.rel("pg_type").tuples`, `st.rel("pg_opclass").tuples` and
`self.rel("pg_proc").tuples`, so every catalog bootstrap kept those three relations (3,911 CatTuples) alive.
Worked around by binding the relation first.

Repro (package with this as `src/main.loup`; `loup build --runtime libos -o repro`; `./repro <mode> <n>`):

```loup
@mode(host.native)

class Row {
    pub let key: int;
    pub func constructor(key: int) { self.key = key; }
}

class Rel {
    pub let rows: list[Row];
    pub func constructor() { self.rows = []; }
}

class State {
    pub let rels: list[Rel];
    pub func constructor() { self.rels = []; }
    pub func rel(i: int): Rel { return self.rels[i]; }
}

func mkState(): State {
    let st = State();
    let r = Rel();
    for (var i = 0; i < 10; i = i + 1) { r.rows.push(Row(i)); }
    st.rels.push(r);
    return st;
}

func sumThrough(st: State): int {
    var s = 0;
    for (t in st.rel(0).rows) { s = s + t.key; }
    return s;
}

func sumBound(st: State): int {
    var s = 0;
    let r = st.rel(0);
    for (t in r.rows) { s = s + t.key; }
    return s;
}

func main(): void {
    let argv = args();
    let n = argv[1].toInt();
    var acc = 0;
    for (var i = 0; i < n; i = i + 1) {
        let st = mkState();
        if (argv[0] == "through") { acc = acc + sumThrough(st); } else { acc = acc + sumBound(st); }
    }
    println(acc.to_string());
}
```

Maximum RSS (`/usr/bin/time -f %M`) and `LOUP_ARC_LIVE=1`'s census at exit (11 objects per iteration: the
Rel and its 10 Rows):

| mode | n = 1000 | n = 20000 |
| --- | --- | --- |
| through | 1956 KB, total=11000 | 26276 KB, total=220000 |
| bound | 676 KB, total=0 | 676 KB, total=0 |

Expected: both flat, `total=0`.
