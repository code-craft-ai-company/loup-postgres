# Wave 15d: Loup's main as the toolchain (2026-12-28)

- The toolchain is Loup's `main` with three commits of ours (`tools/toolchain-commit`, `tools/build_toolchain.sh`):
  a string from an override of a throwing method is released once
  (status/loup-asks/throwing-base-method-double-release.md), loup-llvm no longer copies whole-program tables for each
  function, and `LOUP_LLBE_MAP` for the profiler.
- SIMD: files are read and written into the lists in place, CRC, SHA-256, page checksums and AES-GCM by the processor's
  instructions (`tools/simd/`, specs/performance.md). Constants for vector code lie in `fixedWords` memory
  (status/loup-asks/global-list-argument-may-be-a-freed-copy.md).
- Block loops copy each block, so they are not used where speed matters
  (status/loup-asks/block-loop-copies-each-block.md).
- Incremental builds: `tools/build.sh --separate`. The server they give is half as fast
  (status/loup-asks/separate-builds-half-as-fast.md), so the normal build stays the whole program.
- Which of the older asks are answered: status/loup-asks/RECHECK-2026-12-29.md.

## After the merge of 62b848f (2026-12-29)
- Faster loops: texts in pages, copies and moves within pages, page-at-a-time filters and aggregates
  (`access/heap/page_batch.loup`, `executor/execBatch.loup`), index descent, index build, PL/pgSQL assignments, sorts.
  How they work and the two traps found on the way (lists given to function values are copied; a class object's header
  is larger in the whole server, so `simd_native.loup` looks for the page field at start): specs/performance.md.
- `byteAt` out of range ends the server and cannot be caught (status/loup-asks/native-byteat-out-of-range-is-fatal.md);
  a string cut in the middle of a character reached it through nondeterministic ICU collations (`utf8Extent`).
- Scoreboard: tests/compat/regress-each-2026-12-29.txt, 232 files, 184 identical, 12,491 diff lines, nearly all in
  waves 14o, 14p and 14q (eager and partial aggregation, COPY, pgstat, psql's info functions).
- rowtypes_alter differs in two places: a SQL function's plan is made anew after ALTER TYPE (upstream reuses it and
  raises), and expanded_record_identity gives a composite value, not an expanded record.
