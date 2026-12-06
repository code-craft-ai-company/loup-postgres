# A closure that captures a list of objects keeps it alive for good natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), a `list.sort` comparator that captures a local list of
class instances (`b.sort(func(x: int, y: int) => cmpRows(rows[x], rows[y]))`) leaks that list, every
object in it, and the object the list was read from (`let rows = rel.rows;`). Nothing of them is freed
after the sort or when their owner goes away. A comparator that captures nothing is fine.

It mattered here because catcache.loup sorted each list-search bucket of a key index that way, capturing
the relation's tuples, and syscache.loup sorted overlay results the same way. Every catalog version that
had served a list search (OpernameGetCandidates, FuncnameGetCandidates, ...) stayed in memory: about 4,700
CatTuples and 3 CatRelations per bootstrap in tools/leakcheck.sh's backend check. Worked around with a
closure-free merge sort (catcache.sortPositionsByKeys and sortTuplesByKeys).

Repro (package with this as `src/main.loup`; `loup build --runtime libos -o repro`; `./repro <mode> <n>`):

```loup
@mode(host.native)

class Row {
    pub let key: int;
    pub let text: string;
    pub func constructor(key: int) {
        self.key = key;
        self.text = "row " + key.to_string();
    }
}

class Rel {
    pub let rows: list[Row];
    pub func constructor() { self.rows = []; }
}

func cmpRows(a: Row, b: Row): int { return a.key - b.key; }

func mkRel(n: int): Rel {
    let r = Rel();
    for (var i = 0; i < n; i = i + 1) { r.rows.push(Row((i * 7919) % n)); }
    return r;
}

## Sorts positions with a closure that captures the relation's row list.
func sortCapturing(rel: Rel): int {
    let rows = rel.rows;
    var b: list[int] = [];
    for (var i = 0; i < rows.length(); i = i + 1) { b.push(i); }
    b.sort(func(x: int, y: int) => cmpRows(rows[x], rows[y]));
    return b[0];
}

## The same order with a closure that captures nothing.
func sortPlain(rel: Rel): int {
    var b: list[int] = [];
    for (var i = 0; i < rel.rows.length(); i = i + 1) { b.push(rel.rows[i].key); }
    b.sort(func(x: int, y: int) => x - y);
    return b[0];
}

func main(): void {
    let argv = args();
    let n = argv[1].toInt();
    var acc = 0;
    for (var i = 0; i < n; i = i + 1) {
        let rel = mkRel(10);
        if (argv[0] == "capture") { acc = acc + sortCapturing(rel); } else { acc = acc + sortPlain(rel); }
    }
    println(acc.to_string());
}
```

Maximum RSS (`/usr/bin/time -f %M`) and `LOUP_ARC_LIVE=1`'s census at exit (11 objects per iteration: the
Rel and its 10 Rows):

| mode | n = 1000 | n = 20000 |
| --- | --- | --- |
| capture | 2752 KB, total=11000 | 37056 KB, total=220000 |
| plain | 852 KB, total=0 | 852 KB, total=0 |

Expected: both flat, `total=0`.
