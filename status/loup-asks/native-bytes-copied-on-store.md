# Native: a `bytes` value is copied whenever it is stored, bound, returned or boxed (Loup 1.36.0, libOS lane)

On the libOS lane (`loup build --runtime libos`), a `bytes` value behaves as a value-typed buffer: every one of
these copies all of its bytes (about 3 ns a byte, so 0.3 ms for 100 KB):

- binding a field to a local: `let d = h.data;`
- assigning it to a field: `h.data = b;`
- constructing an object with it: `BoxB(b)` (a class with a `bytes` field)
- constructing an enum value with it: `DD.B(b)`
- returning it from a function, even a parameter: `func f(b: bytes): bytes { return b; }`
- returning it out of a `match` arm: `match d { DD.B(v) => { return v; } ... }` (datum.loup's `datumBytes`)

These are O(1): passing it as an argument (`f(h.data, i)`, `f(v, i)`), indexing it (`b[i]`, `h.data[i]`), and
matching an enum value inline and using the bound payload in the arm (`match d { DD.B(v) => { use(v); } }`).
A class field holding an object (`let b = matchBox(d)` returning a class whose field is the bytes) is not copied
either.

```loup
@mode(host.native)

from system.time import (monotonicNs);

class Holder {
    pub var data: bytes = bytesFromInts([]);
    pub func constructor() {}
}

enum DD { B(v: bytes), W(v: int) }

func byteOfBytes(b: bytes, i: int): int { return b[i] as int; }

func matchOut(d: DD): bytes {
    match d {
        DD.B(v) => { return v; }
        _ => { return bytesFromInts([]); }
    }
}

func viaEnum(d: DD): int {          # 270 ms for 1000 calls on 100 KB: a copy per call
    var t = 0;
    for (var i = 0; i < 1000; i = i + 1) { let b = matchOut(d); t = t + (b[i] as int); }
    return t;
}

func inlineMatch(d: DD): int {      # 0.3 ms: no copy
    var t = 0;
    for (var i = 0; i < 1000; i = i + 1) {
        match d {
            DD.B(v) => { t = t + byteOfBytes(v, i); }
            _ => {}
        }
    }
    return t;
}

func assignField(edits h: Holder, b: bytes): int {   # 297 ms: a copy per assignment
    var t = 0;
    for (var i = 0; i < 1000; i = i + 1) { h.data = b; t = t + (h.data[i] as int); }
    return t;
}

safe func main(): void {
    var l: list[int] = [];
    for (var i = 0; i < 100000; i = i + 1) { l.push(97 + (i % 26)); }
    let b = bytesFromInts(l);
    var t0 = monotonicNs();
    println(viaEnum(DD.B(b)).to_string() + " " + ((monotonicNs() - t0) / 1000).to_string() + " us");
    t0 = monotonicNs();
    println(inlineMatch(DD.B(b)).to_string() + " " + ((monotonicNs() - t0) / 1000).to_string() + " us");
    var h = Holder();
    t0 = monotonicNs();
    println(assignField(edits: h, b).to_string() + " " + ((monotonicNs() - t0) / 1000).to_string() + " us");
}
```

Measured (100,000-byte value, 1000 iterations): `viaEnum` 270 ms, `assignField` 297 ms, constructing a class
holding it 297 ms, returning a parameter 299 ms, building `DD.B(b)` 300 ms; `inlineMatch` 0.3 ms, passing
`h.data` as an argument 0.2 ms for 100,000 calls. A `let d = h.data` per call of a function called 100,000 times
on the same value took 28 s (quadratic).

Expected: `bytes` is immutable, so sharing it (a retain) is enough everywhere.

Effect: the function manager's `datumBytes(fc.argref[i])` (and the generated adapters, which pass it straight
into the call) copies every bytea / jsonb argument once per call. The jsonb code (source/backend/utils/adt/
jsonb_util.loup) never stores a jsonb's bytes: they are passed down as parameters, values (JsonbValue) hold
offsets only, and the json family's adapters bind arguments with an inline `match` (tools/fmgr/gen_fmgrtab.py,
BIND_BYTES_FAMILIES). Scratch repro: /mnt/data/myron/scratch/loup-postgresql/json/micro/main.loup.
