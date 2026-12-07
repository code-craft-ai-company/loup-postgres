# Function manager (E12.1)

How SQL-callable functions are found and called: the one Datum representation, the calling convention
(FmgrInfo / FunctionCallInfo), the generated table from pg_proc OID to Loup function, soft errors and the
value-per-call set-returning protocol.

| Piece | File | Upstream |
|---|---|---|
| Datum, by-value word conversions | `source/backend/utils/fmgr/datum.loup` | `postgres.h` (Datum, `*GetDatum`, `DatumGet*`), `utils/adt/datum.c` |
| FmgrInfo, FunctionCallInfo, ErrorSaveContext, ReturnSetInfo, FuncCallContext; calls through an FmgrInfo; SRF macros | `source/backend/utils/fmgr/fmgrapi.loup` | `fmgr.h`, `funcapi.h`, `nodes/miscnodes.h`, `fmgr.c` (FunctionCallN, InputFunctionCall*, OutputFunctionCall), `funcapi.c` |
| Lookup by OID, by prosrc; Oid*FunctionCall; type I/O info | `source/backend/utils/fmgr/fmgr.loup` | `fmgr.c` (`fmgr_info`, `fmgr_isbuiltin`, `fmgr_internal_function`), `lsyscache.c` (`getTypeInputInfo`, `getTypeOutputInfo`, `getTypeIOParam`) |
| Generated table: built-in rows, adapters per family, bootstrap type I/O rows | `source/backend/utils/fmgr/fmgrtab.loup`, `fmgrtab_<family>.loup` | `utils/fmgrtab.c` (Gen_fmgrtab.pl) |
| `F_*` constants | `source/backend/utils/fmgroids.loup` | `utils/fmgroids.h` |
| Generator | `tools/fmgr/gen_fmgrtab.py` | `src/backend/utils/Gen_fmgrtab.pl` |
| Tests | `tests/unit/fmgr/fmgr_test.lpscr`; every `tests/unit/adt/generated_*_test.lpscr` calls through fmgr | — |

## Datum

- A by-value datum is one Loup `int`, with upstream's word semantics: int2/int4/int8/oid their value, bool 0/1,
  `"char"` its byte, float8 its IEEE bit pattern (`Float8GetDatum` / `DatumGetFloat8`), float4 the 32-bit
  pattern. Comparisons and copies are integer operations; no allocation.
- A by-reference value is `enum Datum { Word, Text, Bytes, Array, Numeric, ... }`. It is also the
  stand-alone form of any datum, by-value ones as `Datum.Word`. `Array` carries an `ArrayType` (datum.loup):
  ndim, dims, lower bounds, element type, and the elements already deconstructed into one lane (`words` for a
  by-value element type, Datums otherwise, boxed in `refLane` and read by `arrayRefs(a)`: a struct's
  `list[Datum]` field loses its elements natively, status/loup-asks/native-struct-copy-enum-list.md) plus NULL
  flags (empty when there are none); int2vector and
  oidvector are arrays with lower bound 0. arrayfuncs.loup looks up an element type's I/O, equality, comparison
  and hash functions through `typcache.loup` (generated `fmgrtypes.loup`) and `fmgrapi.fmgrLookup`. `Numeric` carries numeric.loup's packed value,
  a struct (sign, weight, dscale, NBASE digits): an enum whose payload is a class cannot be a struct field
  (E_STRUCT_CLASS_FIELD on `FmgrResult.value`). money is by value (its int8 word).
- NULL is never a Datum: it is a separate flag (`argnull`, `isnull`, `FmgrResult.isnull`), as upstream.
- There is no `as` downcast anywhere (the native downcast-not-retained bug), and the call frame holds only
  monomorphic lists (`list[int]`, `list[bool]`, `list[Datum]`), not generic containers of boxed values.

Measured natively (`loup build --runtime libos`, 10M values, build / pass through a function / compare / RSS):

| Representation | Build | Pass | Compare | RSS |
|---|---|---|---|---|
| `int` word (chosen for by-value) | 528 ms | 114 ms | 84 ms | 210 MB |
| one enum for every value | 1582 ms | 1231 ms | 105 ms | 1.48 GB |
| struct {int, string} | 1047 ms | 2008 ms | 487 ms | 1.75 GB |
| struct + enum reference | 1316 ms | 1860 ms | 454 ms | 686 MB |
| class | 1649 ms | 2038 ms | 99 ms | 1.2 GB |

A call through a function table: 205 ms for 10M with the word lanes, 2775 ms with an enum per argument, 4247 ms
with the struct.

## Calling convention

`PGFunction = fn(edits FunctionCallInfo): int`. The function reads `fc.args[i]` (words), `fc.argref[i]`
(by-reference values), `fc.argnull[i]`, `fc.fncollation`, `fc.flinfo` (fn_oid, fn_nargs, fn_strict, fn_retset,
fn_extra, the call site's argument types), and returns its result word; a by-reference result goes in
`fc.result` (`setResult`), a NULL result sets `fc.isnull`. Hard errors are thrown as `PgError`. A function that
supports soft errors calls `fmgrError(fc, e)`: with an `ErrorSaveContext` in `fc.escontext` the error is saved
(details only when `details_wanted`) and the function returns; without one it is thrown.

Strictness is the caller's job, as upstream: `FunctionCallInvoke` never checks for NULL arguments.
`FunctionCallColl` / `FunctionCall` / `DirectFunctionCall` / `OidFunctionCall` build a frame from stand-alone
Datums; `FunctionCall` raises upstream's `function %u returned NULL`. `InputFunctionCall` passes (cstring,
typioparam, typmod) and returns NULL for a NULL input to a strict input function without calling it;
`InputFunctionCallSafe` returns `ok = false` when the error was saved. `OutputFunctionCall` takes a word,
`OutputFunctionCallDatum` a stand-alone Datum.

The executor keeps one FunctionCallInfo per call site and refills its lanes per row (`setArg`, `setArgRef`,
`setArgNull`), so a by-value call allocates nothing.

## Set-returning functions (value per call)

`ReturnSetInfo` (allowedModes, returnMode, isDone) is passed in `fc.resultinfo`. The function uses
`SRF_IS_FIRSTCALL`, `SRF_FIRSTCALL_INIT` (which raises upstream's `set-valued function called in context that
cannot accept a set` when there is no ReturnSetInfo), `SRF_PERCALL_SETUP`, `SRF_RETURN_NEXT[_REF|_NULL]` and
`SRF_RETURN_DONE`; its state lives in the `FuncCallContext` (`state: list[int]`, `stateRef: list[Datum]`,
call_cntr, max_calls) kept in `flinfo.fn_extra`. `shutdown_MultiFuncCall` clears it (a rescan restarts the
function). `generate_series_int4`, `generate_series_step_int4`, `generate_series_int8` and
`generate_series_step_int8` are written in this form (int.loup, int8.loup).

## The table

`tools/fmgr/gen_fmgrtab.py` reads pg_proc.dat and pg_type.dat (through tools/catalog/catalog_model) and the
`pub func` signatures of the adt modules of each family (int: bool, int, int8, oid; float: float; text: varlena,
varchar, name, char, oracle_compat, quote, cryptohashfuncs; numeric: numeric, cash). For every internal-language, non-aggregate pg_proc
entry (3149, as upstream's fmgr_builtins) whose prosrc has a Loup function with a compatible signature, it writes
one adapter `fmgr_<prosrc>(edits fc: FunctionCallInfo): int` that reads the lanes, calls the function, and
stores the result; `Result` errors go through `fmgrError` (soft for input functions, hard otherwise), an
`Option` result of None sets NULL, an `Option[int]` / `Option[Numeric]` parameter receives a possibly-NULL
argument of a non-strict function (`argOptWord`, `argOptNumeric`; int8_sum), a `collid` parameter receives `fc.fncollation`, a trailing
`list[Option[string]]` receives the VARIADIC "any" arguments converted by their types' output functions, and a
`buf: bytes` parameter for an SQL `internal` argument receives a binary receive function's message (upstream's
StringInfo) as `Datum.Bytes` (geo_ops.loup's `*_recv`; the caller checks that the whole message was read). The
geometric types are `Datum.Bytes` holding upstream's struct without the varlena header (geo_decls.loup).
A function already written as `(edits fc: FunctionCallInfo): int` is used as it is. `fmgrtab.loup` holds the
rows (foid, nargs, strict, retset, prosrc, VARIADIC "any"), `fmgr_last_builtin_oid`, and the bootstrap pg_type
I/O rows; `fmgroids.loup` the `F_*` constants, named as upstream's (`--verify-fmgroids` compares them with the
reference build's fmgroids.h: 3415 names, identical).

`fmgr_info` builds an OID index on first use (once per process; the table never changes and is shared by all
sessions). An OID that is not a built-in raises `cache lookup failed for function %u`; a built-in with no Loup
function yet raises FEATURE_NOT_SUPPORTED `internal function "%s" is not implemented yet`.

```
python3 -I tools/fmgr/gen_fmgrtab.py                    # rewrite the generated modules
python3 -I tools/fmgr/gen_fmgrtab.py --check            # exit 1 if they are out of date
python3 -I tools/fmgr/gen_fmgrtab.py --report --missing # implemented / missing by type, prosrcs with no function
python3 -I tools/fmgr/gen_fmgrtab.py --verify-fmgroids  # compare F_* with the reference fmgroids.h
```

## Cost

All in ns per call, natively (libOS lane, 10M calls):

| Call | ns | Note |
|---|---|---|
| `int4pl` direct (returns `Result[int, ErrorData]`) | 149 | |
| `int4pl` through fmgr (one FunctionCallInfo reused, `setArg` ×2, `FunctionCallInvoke`) | 187 | +38 ns; RSS flat |
| `texteq` direct | 291 | |
| `texteq` through fmgr (two `Datum.Text` refs) | 405 | |
| `generate_series(1, 10M)` int8, per row | 187 | state updated in place, no per-row allocation |
| plain `int` function, thrown errors (bench) | 7 | what a non-`Result` adt function would cost |

Measured on a shared 4-core machine (load average about 7), so absolute numbers are high and noisy; an
earlier, quieter run of the same pattern gave 138 ns direct and 157 ns through fmgr. `texteq` (direct or
through fmgr alike) grows RSS by about 64 bytes a call natively: `pg_newlocale_from_collation` leaks its
`Result[PgLocale, ErrorData]` (630 MB for 10M calls; `collationIsSupported` alone does not). Copies of the
function outside the tree did not reproduce it, so there is no minimal repro yet.

The per-call cost above the bare call comes from the adt functions' `Result` return, not from the convention:
in Loup 1.36.0 every `Result` / `Option` return allocates (Result[int, ErrorData] 180 ns, Option[int] 114 ns,
against 7 ns for a plain `int` return that throws on error). Functions that are not input functions do not need
soft errors, so they can throw `PgError` and return the bare value; the generator then calls them directly
(any function whose return type is not a Result is wrapped without `fmgrError`).

### Regex and LIKE (tools/regex/bench.sh)

Each case evaluates one operator REPS times on a 44,000-byte ASCII subject (`alt`: 2,000 bytes; `compile`: a
new pattern each time, a 19-byte subject), natively in tools/regex/check against the reference server per row
(fastest of 3 runs, shared 8-core machine, load ~3-5). "Before" is the engine as first ported, measured the
same way.

| case | reps | before ms | ratio | after ms | reference ms | ratio |
|---|---|---|---|---|---|---|
| literal `~ 'lazy cat'` | 200 | 299 | 6.2 | 151 | 48 | 3.1 |
| class `~ '[a-z]+@[a-z]+\.com'` | 200 | 302 | 6.4 | 180 | 49 | 3.7 |
| backref `~ '(\w+) fox \1'` | 20 | 1793 | 5.7 | 1570 | 313 | 5.0 |
| alt `~ '^(a\|b)*c$'` | 200 | 15 | 4.9 | 7.5 | 3.1 | 2.4 |
| icase `~ '(?i)DOG $'` | 200 | 298 | 5.7 | 143 | 49 | 2.9 |
| compile (email pattern) | 2000 | 455 | 16.4 | 364 | 26 | 14.3 |
| replace `regexp_replace(t, 'o', '0', 'g')` | 20 | 1892 | 31.9 | 86 | 52 | 1.7 |
| like `like '%lazy cat%'` | 200 | 127 | 7.5 | 56 | 17 | 3.3 |

(like's "before" is a first in-place version that still stepped over characters with a call per byte; the
original list-based matcher, which first copied the text into a list at ~15 ns a byte, was not benchmarked.) What made the difference:
- per regexec, the matcher state (`ExecVars`, ~30 list fields) and its lazy DFAs were allocated anew: they are
  now kept in the `Regex` and reused (an object's empty list fields cost ~100 ns each natively; DFA
  transitions depend only on the NFA, so they stay valid across subjects). regexp_replace runs a regexec per
  match: its set-up went from 1.75 us to under 0.1 us;
- an all-ASCII subject (`s.length() == s.byteLength()`) is read in place with `byteAt` instead of being
  decoded into a chr list (~15 ns a byte); LIKE matches the string in place for the same reason;
- the DFA scan loops: lastseen is written when the scan leaves a state set rather than at every chr, the
  POSTSTATE end is tracked as the scan goes, `initialize` starts a lastseen epoch instead of clearing every
  set, and fields are bound to locals (~20 ns a bind) only for scans longer than 32 chrs, so the ~300k short
  scans of a backreference dissection do not pay the binds.

Compile stays ~14x: its 180 us a pattern is spread over the whole compiler (profile, us per compile: parse
50, subre-tree NFAs 71 of which optimize 47 and dupnfa 17, main optimize 48, colormap set-up 5, compact 6),
every step a handful of `v.list[i]` reads and writes through `RegVars` at ~5-10 ns each plus pushes
(~11 ns), against upstream's pointer walks. No single hot spot is left; the compiled-regex cache (32
entries) means it is paid once per distinct pattern.

Profiling method: there is no native profiler, so a script
(`/mnt/data/myron/scratch/loup-postgresql/regex-perf/prof/mkprof.py`, kept outside the tree) copies the regex
modules into an overlay, wraps chosen functions in `monotonicNs()` timers and counters, and builds
tools/regex/check against the overlay; `check --bench=NAME,REPS` then prints calls, total and ns a call per
wrapped function. Constructs were costed in isolation with a micro-benchmark
(status/loup-asks/native-per-call-object-costs.md).

## Not yet

- Non-internal languages (SQL functions, PL/pgSQL), and pg_proc rows created by CREATE FUNCTION: they need the
  executor and the catalog (`fmgr_info` reads only the built-in table).
- Materialize-mode SRFs (`SFRM_Materialize`, tuplestores) and functions returning composites.
- `fn_expr` as a node: the call site's argument types are given to `fmgr_info_expr` instead.
- The catalog store's own column-value enum (`catstore.loup`) predates this Datum and is not yet migrated.
