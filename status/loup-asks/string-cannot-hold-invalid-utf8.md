# A `string` cannot hold bytes that are not valid UTF-8

Loup 1.36.1. `bytesFromInts([99, 195]).toString()` and `"café".substring(0, 4)` replace the cut character by U+FFFD
(the result has 4 and 5 bytes, not 2 and 4), and no unchecked conversion was found.

PostgreSQL stores such text when an extension function hands it over, and reports it later
(`invalid byte sequence for encoding "UTF8": 0xc3`). The `truncated` and `truncated_with_nul` columns of upstream's
`encoding` regression test need it. A SQL_ASCII database would need it too.

Ask: an unchecked `bytes` -> `string` conversion that keeps the bytes, with `byteLength`/`byteAt`/`substring`/`==`
working on them unchanged.

2026-12-26: natively `host_buffer_to_text` (what `BufferView.toText` calls) keeps the bytes, and `byteLength`, `byteAt`,
`+`, `==`, `substring` and `join` work on such strings. `source/common/rawtext.loup` uses it. The interpreter still
replaces them, and std offers no documented way to say it.
