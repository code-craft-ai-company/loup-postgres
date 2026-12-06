# Native: `let t = n! as Sub;` then `r = Some(t);` into an outer variable is not retained

Loup Lite 1.36.0, `loup build --runtime libos`. `loup run` is correct. Related to
native-downcast-not-retained.md, whose table lists `let x = src! as Sub;` + `Some(x)` stored as safe: it is not
when the `Some(x)` is *assigned to an existing Option variable* declared outside the `let`'s scope.

```loup
@mode(host.native)

class Node {
    pub var tag: int = 0;
    pub func constructor() {}
}

class Str : Node {
    pub var s: string = "";
    pub var ref: int = 0;
    pub func constructor(s: string) { super(); self.s = s; }
}

class Holder {
    pub var items: list[Node?] = [];
    pub func constructor() {}
}

func find(h: Holder, name: string): Str {
    var result: Str? = None;
    for (n in h.items) {
        let t = n! as Str;                    # untyped let of a downcast
        if (t.s == name) { result = Some(t); }
    }
    if (result != None) { return result!; }
    return Str("missing");
}

safe func use(t0: Str, n: int): void {
    var t = t0;
    t.ref = n;
}

func churn(): int {
    var junk: list[Str] = [];
    var j = 0;
    while (j < 200) {
        junk.push(Str("junk" + j.to_string()));
        j = j + 1;
    }
    return junk.length();
}

func main(): void {
    let h = Holder();
    safe {
        var hh = h;
        hh.items.push(Some(Str("a")));
        hh.items.push(Some(Str("b")));
        hh.items.push(Some(Str("c")));
    }
    let keys = ["a", "b", "c"];
    var i = 0;
    for (k in keys) {
        let tle = find(h, k);
        i = i + 1;
        use(tle, i);
        churn();
    }
    churn();
    for (n in h.items) {
        let t = n! as Str;
        println(t.s + " " + t.ref.to_string());
    }
}
```

| lane | output |
| --- | --- |
| `loup run` | `a 1`, `b 2`, `c 3` |
| `loup build --runtime libos` | garbage names and refs (`X…  0`, `p 0`, …): the list's objects were freed |

Correct natively (same program, one line changed):

- `let t: Str = n! as Str;` (the same let with a type annotation), or
- `let t0 = n! as Str; let t: Str = t0;`, or
- returning `t` directly instead of going through `result`.

In parse analysis this freed TargetEntries during `ORDER BY a, b` (parse_clause findTargetlistEntrySQL92), and
the next walk over the target list read a freed object (segfault reading tag of pointer 0x1).

Workaround (source/backend/parser and the analysis helpers): every `let x = e as T;` is written
`let x: T = e as T;` (a mechanical rewrite in the commit that added this note).
