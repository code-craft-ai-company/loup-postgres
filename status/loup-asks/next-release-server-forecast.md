# The server built with the coming Loup release (loup main c07685f42f, 2026-12-26)

Asked: nothing to change before the release except the last point; this records what we measured, so that both sides
know what to expect. Compared: 1.36.1 (build b37) and loup's `main` at c07685f42f, both building this repository
(1,487 modules) with `loup build --runtime libos`.

## Better

- Memory that a statement leaves behind (bytes a statement, resident size, second run of each):

  | Statement | 1.36.1 | main |
  | --- | --- | --- |
  | `select 1` | 28,952 | 2,031 |
  | `select count(*), max(b), sum(n) from t where b like '%9%'` (20,000 rows) | 21,555,097 | 4,168,294 |
  | `update t set n = n + 1 where a < 2000` (numeric) | 6,810,009 | 2,068,480 |

- The executable is 76 MB instead of 116 MB.
- 18 regression files pass as they do with 1.36.1.

## Needs changes in our sources (done, both compilers accept the result)

No binding named `box`, no `\{` in a string, no name imported twice, `@unsafe("reason")` on functions with `asm`.

## Worse

- **Compile time of a large program**: `en_program_may_write` iterates over every call edge until nothing changes; the
  build had not got past it after 30 minutes. Fixed on loup's branch `claude/upbeat-fermat-kkbd4s` (311ca35dc2: one summary
  per strongly connected component, callees first; same output on 557 programs of tests/programs).
- **Row loops are about 1.5 times slower** (ms, second run; `specs/performance.md` has the queries):

  | | 1.36.1 | main | | 1.36.1 | main |
  | --- | --- | --- | --- | --- | --- |
  | gen | 322 | 574 | update | 546 | 954 |
  | scan1 | 93 | 142 | join | 254 | 334 |
  | scan2 | 53 | 92 | sort | 143 | 232 |
  | sumcalc | 98 | 171 | sortall | 333 | 633 |
  | ins1 | 392 | 706 | index | 332 | 395 |

  The largest single function in the profile (13% self) is `__loup_runtime_rd_mark`: the marks of the readers word for
  the collections that a call holds (loup#2830, loup#2061). Small programs are faster with main, not slower.
