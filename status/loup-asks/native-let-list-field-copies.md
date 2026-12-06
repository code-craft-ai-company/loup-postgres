# Native: `let x = obj.field.listField;` costs O(list size) on every execution (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), binding a list that is a field of a class (reached through
another class) to a local takes time proportional to the list's length, every time the `let` runs. Indexing the
same field directly (`obj.field.listField[i]`) is O(1). A method that runs once per row and binds such a list
makes a loop over the rows quadratic.

```loup
@mode(host.native)

pub class Rows {
    pub var hashes: list[int] = [];
}

pub class Table {
    pub var store: Rows = Rows();
}

pub class Holder {
    pub var ht: Table = Table();

    pub safe modifier func viaLet(i: int): int {
        let ht = self.ht;
        let hashes = ht.store.hashes;      # O(n) per call
        return hashes[i];
    }

    pub safe modifier func direct(i: int): int {
        return self.ht.store.hashes[i];    # O(1)
    }
}

safe func main() {
    let n = 50000;
    let mode = args()[0];
    var h = Holder();
    var t = h.ht;
    var s = t.store;
    for (var i = 0; i < n; i = i + 1) { s.hashes.push(i); }
    var acc = 0;
    for (var i = 0; i < n; i = i + 1) {
        if (mode == "let") { acc = acc + h.viaLet(i); } else { acc = acc + h.direct(i); }
    }
    println(acc.to_string());
}
```

| mode, 50,000 rows | time |
|---|---|
| `let` | 7.47 s |
| `direct` | 0.02 s |

Expected: both O(1) per call (the `let` only reads the list; a copy, if the semantics need one, could be deferred
until a write).

## Effect on loup-postgresql

The hash join's ExecScanHashBucket bound `let hashes = ht.store.hashes;` once per probe: a one-batch hash join
of 100,000 x 100,000 rows took 50.7 s, 200,000 x 200,000 took 201 s. Workaround: index the field directly
(source/backend/executor/nodeHashjoin.loup, scanHashBucket). Hot per-row methods must not bind list fields
to locals; bind them once outside the per-row loop only when the loop runs inside the same call.
