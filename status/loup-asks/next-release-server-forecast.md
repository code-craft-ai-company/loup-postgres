# The server built with the coming Loup release (loup main c07685f42f, 2026-12-26)

Asked: two fixes for the last two points; this records what we measured, so that both sides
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
- **Row loops are about 1.5 times slower**, and 1.3 to 1.5 times faster than 1.36.1 with the fix below (ms, second run;
  `specs/performance.md` has the queries):

  | | 1.36.1 | main | main + fix | | 1.36.1 | main | main + fix |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | gen | 325 | 574 | 252 | update | 560 | 954 | 395 |
  | scan1 | 93 | 142 | 61 | join | 280 | 334 | 211 |
  | scan2 | 55 | 92 | 40 | sort | 150 | 232 | 104 |
  | sumcalc | 101 | 171 | 70 | sortall | 342 | 633 | 395 |
  | ins1 | 405 | 706 | 280 | index | 382 | 395 | 222 |

  Cause: an operator was taken to run every operator method of the program (`+` is even rewritten to the call
  `a.op_+(b)` once any type overloads it, as the standard library's `Duration` does). Those methods reach 7,139 field
  names here, so every `p.w[off >> 3]` held its list, and main's holds also mark the readers word (loup#2830), which made
  them dear. The fix: the checker marks an operator between two scalars and a scalar's `to_string()` (`scalop$`), and the
  may-write summary gives those no edge to a user method. It is in both compilers, with a test program.
