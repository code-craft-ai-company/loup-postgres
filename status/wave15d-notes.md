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
