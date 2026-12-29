# `byteAt` out of range ends the process natively (1.36.x, pinned toolchain ef5be986ad)

`s.byteAt(k)` with `k` outside the string throws a catchable `IndexError` under `loup test` / `loup run`. Natively the
runtime (`__loup_runtime_str_byte_at`, `source/runtime/libos/libos_core.loup`) writes the message and exits with 1,
although a list index out of range is catchable there.

```loup
func at(s: string, k: int): string {
    try { return s.byteAt(k).to_string(); } catch (Exception as x) { return "caught " + x.message; }
}
func main(): void { println(at("ab", 5)); }   # loup run: caught ...; native: the process ends
```

For a server this turns every such mistake into the loss of all sessions, where a list index gives one failed
statement ("internal error: ..."). Seen with `strpos` under a nondeterministic ICU collation, whose text ended within a
character (`source/port/icu/coll_data.loup`, `utf8Extent`; fixed there).

Wanted: `byteAt`, `scalarAt` and the scalar index raise natively as a list index does.
