# One `Ok(a != b)` anywhere turns off the release of every `Result` payload natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), loup-llvm frees the payload of a `Result` block (a string,
a struct's value block) with the block only if a whole-program analysis accepts `Result` as a deep type
(`p2_compute_vb_deep` and the `obj_deep` pass in `loup_llvm/enum_store_release.loup`). One construction it
cannot prove fresh anywhere in the program rejects `Result` for the whole program. Every `Result` is then
dropped with `__loup_p2_enum_drop`, which frees the 16-byte block and leaks its payload. The verdicts
(`LOUP_LLVM_P2_DEBUG=@`):

```
[p3o] `Result` rejected in differ: construction payload r11: no count (0 of 1)
[p3v] `Result` rejected in differ: construction payload r11: not a fresh block
```

The payload it rejects is a plain `bool`, which needs no release at all. Constructions found to trigger
it:
- `Ok(a != b)` on strings.
- `Ok(not q)`.
- `let r: bool = a != b; return Ok(r);`
- A match arm that returns two comparisons on different paths:
  `Ok(c) => { if (op == 0) { return Ok(c < 0); } return Ok(c > 0); }`

These are accepted: `Ok(a == b)`, `Ok(n != 3)` on ints, a single `return Ok(c != 0)` in an arm, and
`if (a == b) { return Ok(false); } return Ok(true);`. Debug output names only the first rejection per type,
so the full extent in a large program is unknown.

A payload that is extracted and then kept also rejects the type for the whole program. It is a real
escape, but real code does it all the time. tests/native/numeric/main.loup has
`match numeric_in(v, 0, -1) { Ok(n) => { setArgRef(edits: fc, i, Datum.Numeric(n)); } ... }`, and the
server's fmgr adapters have the same shape:

```
[p3v] `Result` rejected in setEncodedArg: payload r26: use b5.5
[p3o] `Result` rejected in setEncodedArg: payload r26: unpaired store b5.5
[p3v] `Datum` rejected in setEncodedArg: construction payload r29: not a fresh block
[p3o] `Datum` rejected in setEncodedArg: construction payload r29: no count (0 of 1)
```

The date/time checker (tools/datetime/check/main.loup) is rejected inside the server's own code:

```
[p3v] `Result` rejected in in_range_timestamp_interval: construction payload r68: not a fresh block
[p3v] `Datum` rejected in fmgr_interval_in: construction payload r28: not a fresh block
```

So `Result` payloads are not freed, and neither are the payloads of fmgr's `Datum` enum. Leak-checked
natively (tools/leakcheck.sh), the numeric corpus grows 68 MB per pass of 27,700 cases (about 2.4 KB a
case). The values left alive are only value blocks: 385,000 of 64 bytes (the `Numeric` / `NumericVar`
structs) and 42,000 of 32 bytes after two passes, and no class instances. The date/time corpus grows 96 MB
per pass.

A per-type, per-program verdict cannot work for a program this size. The release has to be decided per
construction and extraction site. One way: retain an escaping payload, or copy a struct payload, where it
escapes. Then one escape no longer costs every other site its release.

Here, the server and every native checker contain such functions (for example varlena.loup's
`textne` (`Ok(arg1 != arg2)`) and `cmpTest`, and the `Ok(not less)` of the adt comparison helpers), so no
`Result` payload is ever freed natively:
- Each SQL text function that returns `Result[string, ErrorData]` leaks its result string. Natively,
  `lower()` grows by about 74 bytes per call.
- `pg_newlocale_from_collation` returned a new `PgLocale` struct in a `Result`, so `texteq` and every other
  collation-aware function leaked 48 bytes per call. Fixed on our side with upstream's per-collation cache
  (a class held in `collationCache`, no allocation per call). Rewriting every trigger is not practical: a
  single one left in any module turns the release off again.

Repro (package with this as `src/main.loup`, grant `fs`). Build it twice: once as it is (`repro-eq`), and
once with `differ`'s body changed to `return Ok(a != b);` (`repro-ne`). `differ` runs once; the loop does
not touch it.

```loup
@mode(host.native)

struct Pair {
    pub let a: int;
    pub let b: int;
}

## The hot path: a Result with a string payload and one with a struct payload, matched at once.
func text(i: int): Result[string, string] {
    if (i < 0) { return Err("negative"); }
    return Ok("value " + i.to_string());
}

func pair(i: int): Result[Pair, string] {
    if (i < 0) { return Err("negative"); }
    return Ok(Pair(a = i, b = i + 1));
}

## Called once. Its body is the only difference between the two builds:
##   EQ:  return Ok(a == b);
##   NE:  return Ok(a != b);
func differ(a: string, b: string): Result[bool, string] {
    return Ok(a == b);
}

func main(): void {
    let argv = args();
    let n = argv[0].toInt();
    var acc = 0;
    match differ("x", "y") { Ok(v) => { if (v) { acc = 1; } } Err(e) => {} }
    for (var i = 0; i < n; i = i + 1) {
        match text(i) { Ok(s) => { acc = acc + s.byteLength(); } Err(e) => {} }
        match pair(i) { Ok(p) => { acc = acc + p.b; } Err(e) => {} }
    }
    println(acc.to_string());
}
```

Maximum RSS (`/usr/bin/time -f %M`, `./repro-<build> <n>`):

| build | n = 10000 | n = 200000 |
| --- | --- | --- |
| repro-eq | 704 KB | 704 KB |
| repro-ne | 1856 KB | 24896 KB |

Expected: both builds flat. Better still, make the verdict per construction site or per function rather
than per program. At least, do not count a `bool` (or any scalar) payload as a value block.
