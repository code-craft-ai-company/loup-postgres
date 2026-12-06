# Native: a `list[Datum]` field of a struct loses its elements when the struct is returned (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), a struct with a `list[E]` field (E an enum whose variants
carry strings, lists and structs) is returned from a function. The struct then still has the right `length()`,
but its elements have been freed: the next allocations reuse their memory, and reading an element gives a
different variant. Below, every element reads as `Numeric` once 3000 small `list[int]`s `[4, 4, 4, q]` have
been allocated (the junk's first word is read as the tag). `loup run` is correct. The `list[int]` and
`list[bool]` fields of the same struct are fine. native-struct-arg-copies-list.md says that passing such a
struct copies its list buffers; a copied `list[E]` apparently does not retain its elements.

The bug depends on the surrounding code:
- Adding `let at = ...; <allocations>; return at;` made it go away.
- Removing an unrelated `throw` from the caller made it go away.
- Small stand-alone programs with the same shapes did not reproduce it. Those shapes were a struct of lists
  inside an enum variant, a recursive decode, and a separate types module.

The program below reproduces it every time inside this repository. It imports the server's Datum and execnodes
modules (LOUPPATH=source). The bug also appeared in the real execute_runner for every by-reference array:
text[], numeric[], array_agg, string_to_array, and unnest of a constant.

Expected (and what `loup run` prints):
```
const Text
const after junk Text
```
Native (libOS):
```
const Text
const after junk Numeric
```

Workaround used (backend/utils/fmgr/datum.loup): the struct holds the by-reference lane boxed in an enum,
`refLane: RefLane` with `enum RefLane { Lane(v: list[Datum]) }`, read through `arrayRefs(a)`. Copying the
struct then shares the box instead of copying the list. With only that change, the same program prints `Text`.

Repro (`main.loup`, package `delivery = "native"`, `loup build --runtime libos` with `LOUPPATH=<repo>/source`):

```loup
@mode(host.native)

from backend.utils.fmgr.datum import (Datum, ArrayType, noRef, emptyArrayType);
from backend.utils.adt.numeric import (Numeric, NUMERIC_POS, NUMERIC_NEG, NUMERIC_NAN, NUMERIC_PINF, NUMERIC_NINF);
from backend.utils.adt.datetypes import (Interval, TimeTzADT);
from backend.executor.execnodes import (execError, execNotSupported);

let NUMERICOID = 1700;
let BYTEAOID = 17;
let INTERVALOID = 1186;
let TIMETZOID = 1266;

pub struct AT {
    pub let ndim: int;
    pub let dims: list[int];
    pub let lbound: list[int];
    pub let elemtype: int;
    pub let elembyval: bool;
    pub let words: list[int];
    pub let refs: list[Datum];
    pub let nulls: list[bool];
}

func le(bytes: list[int], off: int, n: int): int {
    var v = 0;
    var i = n - 1;
    while (i >= 0) {
        v = (v << 8) | (bytes[off + i] & 255);
        i = i - 1;
    }
    return v;
}

func signExtend(v: int, bits: int): int {
    let m = 1 << (bits - 1);
    if ((v & m) != 0) { return v - (m << 1); }
    return v;
}

func sliceBytes(b: list[int], lo: int, hi: int): list[int] {
    var out: list[int] = [];
    for (var i = lo; i < hi; i = i + 1) { out.push(b[i] & 255); }
    return out;
}

func varlenaPayload(b: list[int]): list[int] {
    if (b.length() == 0) { return []; }
    let first = b[0] & 255;
    if ((first & 1) == 1) {
        if (first == 1) { throw execError("unsupported TOAST pointer in a constant", "execExpr.c", 0, "constDatum"); }
        let len = first >> 1;
        return sliceBytes(b, 1, len);
    }
    if ((first & 3) == 2) {
        throw execError("unsupported compressed datum in a constant", "execExpr.c", 0, "constDatum");
    }
    let len = le(b, 0, 4) >> 2;
    return sliceBytes(b, 4, len);
}

func utf8Text(b: list[int]): string { return bytesFromInts(b).toString(); }

func numericFromPayload(p: list[int]): Numeric {
    let header = le(p, 0, 2);
    if ((header & 49152) == 49152) {
        var sign = NUMERIC_NAN;
        if ((header & 61440) == NUMERIC_PINF) { sign = NUMERIC_PINF; }
        if ((header & 61440) == NUMERIC_NINF) { sign = NUMERIC_NINF; }
        return Numeric(sign = sign, weight = 0, dscale = 0, digits = []);
    }
    var sign = NUMERIC_POS;
    var weight = 0;
    var dscale = 0;
    var off = 0;
    if ((header & 32768) != 0) {
        if ((header & 8192) != 0) { sign = NUMERIC_NEG; }
        dscale = (header & 8064) >> 7;
        weight = header & 63;
        if ((header & 64) != 0) { weight = weight - 64; }
        off = 2;
    } else {
        sign = header & 49152;
        dscale = header & 16383;
        weight = signExtend(le(p, 2, 2), 16);
        off = 4;
    }
    var digits: list[int] = [];
    var i = off;
    while (i + 1 < p.length()) {
        digits.push(le(p, i, 2));
        i = i + 2;
    }
    return Numeric(sign = sign, weight = weight, dscale = dscale, digits = digits);
}

func refFromImage(typid: int, typlen: int, b0: list[int], start: int, end: int): Datum {
    var b = b0;
    if (start != 0 or end != b0.length()) { b = sliceBytes(b0, start, end); }
    if (typlen == -1) {
        let p = varlenaPayload(b);
        if (typid == NUMERICOID) { return Datum.Numeric(numericFromPayload(p)); }
        if (typid == BYTEAOID) { return Datum.Bytes(bytesFromInts(p)); }
        if (typid == 1009) {
            let dbga = arrayFromPayload(typid, p);
            println("const " + dbga.refs[0].kind());
            var dj: list[list[int]] = [];
            for (var q = 0; q < 3000; q = q + 1) { dj.push([4, 4, 4, q]); }
            println("const after junk " + dbga.refs[0].kind());
            return noRef();
        }
        return Datum.Text(utf8Text(p));
    }
    if (typlen == -2) {
        var n = 0;
        while (n < b.length() and b[n] != 0) { n = n + 1; }
        return Datum.Text(utf8Text(sliceBytes(b, 0, n)));
    }
    if (typid == INTERVALOID) {
        return Datum.Interval(Interval(time = le(b, 0, 8), day = signExtend(le(b, 8, 4), 32),
            month = signExtend(le(b, 12, 4), 32)));
    }
    if (typid == TIMETZOID) {
        return Datum.TimeTz(TimeTzADT(time = le(b, 0, 8), zone = signExtend(le(b, 8, 4), 32)));
    }
    if (typlen == 64) {
        var n = 0;
        while (n < b.length() and b[n] != 0) { n = n + 1; }
        return Datum.Text(utf8Text(sliceBytes(b, 0, n)));
    }
    throw execNotSupported("a constant of type " + typid.to_string());
}

func alignOf(typalign: string): int {
    if (typalign == "c") { return 1; }
    if (typalign == "s") { return 2; }
    if (typalign == "d") { return 8; }
    return 4;
}

func alignUp(off: int, a: int): int { return (off + a - 1) / a * a; }

func elemWord(typid: int, typlen: int, b: list[int], off: int): int {
    let v = le(b, off, typlen);
    if (typlen == 8) { return v; }
    if (typlen == 2) { return signExtend(v, 16); }
    if (typlen == 4) {
        if (typid == 700 or typid == 26 or typid == 28 or typid == 29) { return v; }
        return signExtend(v, 32);
    }
    return v;
}

func varlenaSize(b: list[int], off: int): int {
    let first = b[off] & 255;
    if ((first & 1) == 1) { return first >> 1; }
    return le(b, off, 4) >> 2;
}

func arrayFromPayload(arraytype: int, p: list[int]): AT {
    let ndim = le(p, 0, 4);
    let dataoffset = le(p, 4, 4);
    let elemtype = le(p, 8, 4);
    let byval = false;
    var dims: list[int] = [];
    var lbs: list[int] = [];
    var nitems = 1;
    for (var i = 0; i < ndim; i = i + 1) {
        let d = signExtend(le(p, 12 + 4 * i, 4), 32);
        dims.push(d);
        nitems = nitems * d;
    }
    for (var i = 0; i < ndim; i = i + 1) { lbs.push(signExtend(le(p, 12 + 4 * ndim + 4 * i, 4), 32)); }
    let bitmapAt = 16 + 8 * ndim - 4;
    var off = alignUp(16 + 8 * ndim, 8) - 4;
    let hasnulls = dataoffset != 0;
    if (hasnulls) { off = dataoffset - 4; }
    let align = 4;
    let typlen = -1;
    var words: list[int] = [];
    var refs: list[Datum] = [];
    var nulls: list[bool] = [];
    for (var k = 0; k < nitems; k = k + 1) {
        var isnull = false;
        if (hasnulls) { isnull = ((p[bitmapAt + k / 8] >> (k % 8)) & 1) == 0; }
        nulls.push(isnull);
        if (isnull) {
            if (byval) { words.push(0); } else { refs.push(noRef()); }
            continue;
        }
        off = alignUp(off + 4, align) - 4;
        var size = typlen;
        if (typlen == -1) {
            size = varlenaSize(p, off);
        } else if (typlen == -2) {
            size = 0;
            while (p[off + size] != 0) { size = size + 1; }
            size = size + 1;
        }
        if (byval) {
            words.push(elemWord(elemtype, typlen, p, off));
        } else {
            refs.push(refFromImage(elemtype, typlen, p, off, off + size));
        }
        off = off + size;
    }
    if (not hasnulls) { nulls = []; }
    if (byval) {
        return AT(ndim = ndim, dims = dims, lbound = lbs, elemtype = elemtype, elembyval = true, words = words,
            refs = [], nulls = nulls);
    }
    return AT(ndim = ndim, dims = dims, lbound = lbs, elemtype = elemtype, elembyval = false, words = [],
        refs = refs, nulls = nulls);
}

func main() {
    let img = [-64, 0, 0, 0, 1, 0, 0, 0, 32, 0, 0, 0, 25, 0, 0, 0, 3, 0, 0, 0, 1, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0,
        20, 0, 0, 0, 97, 0, 0, 0, 20, 0, 0, 0, 98, 0, 0, 0];
    let d = refFromImage(1009, -1, img, 0, img.length());
}
```
