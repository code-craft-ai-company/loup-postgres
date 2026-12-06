# A list literal passed to a returned call is never freed natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), a list literal passed directly as an argument of the call
a function returns (`return find(t, [key1]);`) is never freed when that call returns a heap value
(`Option[Row]`, a list). The same literal bound to a local first (`let keys = [key1]; return find(t, keys);`)
is freed, and so is the literal when the returned call yields an `int`.

It mattered here because syscache's one-to-four-key wrappers (`SearchSysCache1` .. `4`,
`SearchSysCacheList1` .. `3`) were written that way: every catalog lookup leaked 40 bytes (get_typlen,
get_opcode, get_func_name and the rest of lsyscache go through them). Worked around by binding the key list.

Repro (package with this as `src/main.loup`; `loup build --runtime libos -o repro`; `./repro <mode> <n>`):

```loup
@mode(host.native)

class Row {
    pub let key: int;
    pub func constructor(key: int) { self.key = key; }
}

class Table {
    pub let rows: list[Row];
    pub func constructor() {
        self.rows = [];
        for (var i = 0; i < 10; i = i + 1) { self.rows.push(Row(i)); }
    }
}

enum Key {
    Int(int),
    Text(string),
}

func keyInt(k: Key): int {
    match k {
        Key.Int(v) => { return v; }
        Key.Text(s) => { return s.byteLength(); }
    }
}

## A lookup by a list of keys (as syscache's SearchSysCache).
func find(t: Table, keys: list[Key]): Option[Row] {
    let k = keyInt(keys[0]);
    if (k < 0 or k >= t.rows.length()) { return None; }
    return Some(t.rows[k]);
}

func findCount(t: Table, keys: list[Key]): int {
    match find(t, keys) {
        Some(r) => { return r.key; }
        None => { return -1; }
    }
}

## The one-key forms: a list literal handed straight to the call being returned.
func find1(t: Table, key1: Key): Option[Row] {
    return find(t, [key1]);
}

func find1Bound(t: Table, key1: Key): Option[Row] {
    let keys = [key1];
    return find(t, keys);
}

func count1(t: Table, key1: Key): int {
    return findCount(t, [key1]);
}

func main(): void {
    let argv = args();
    let n = argv[1].toInt();
    let t = Table();
    var acc = 0;
    for (var i = 0; i < n; i = i + 1) {
        if (argv[0] == "returned") {
            match find1(t, Key.Int(i % 10)) { Some(r) => { acc = acc + r.key; } None => {} }
        } else if (argv[0] == "bound") {
            match find1Bound(t, Key.Int(i % 10)) { Some(r) => { acc = acc + r.key; } None => {} }
        } else {
            acc = acc + count1(t, Key.Int(i % 10));
        }
    }
    println(acc.to_string());
}
```

Maximum RSS (`/usr/bin/time -f %M`; `LOUP_ARC_LIVE=1` reports `total=0 vobj=0` in every mode: the leaked
blocks are list buffers, which it does not count):

| mode | n = 10000 | n = 200000 |
| --- | --- | --- |
| returned | 1208 KB | 8632 KB |
| bound | 832 KB | 832 KB |
| int (`return findCount(t, [key1])`) | 824 KB | 824 KB |

Expected: all flat.
