# Performance notes (E17.9)

How the per-row paths are written, and what things cost natively (the table: Loup 1.36.1). Read this before changing an
executor loop. Upstream's behaviour comes first: none of this changes what a client sees.

## What costs time

Per-row work is dominated by allocating and freeing small objects and lists, not by arithmetic.

| Operation (native) | Cost |
|---|---|
| passing an object | 2 ns |
| passing an object's list field (`f(o.values)`) | 19 ns |
| `let v = o.f` of a list | 37 ns (3 elements) to 98 ns (40 elements) |
| a new empty list | 28 ns |
| `let s = o.obj` | 15 ns |
| a `Result` or `Option` returned | 115 to 180 ns |
| pushing one byte onto a list | 11 ns |
| writing one byte into an `io.buffer.Buffer` with the host primitive | 2 ns |

Every class object that is freed goes through the program's one finalizer, which finds the class among some 3000 with a
`switch`. Loup 1.36.1's backend lowered that to one comparison per class, one after the other: 14% of an `UPDATE`'s time.
The toolchain we use now has a binary search there; freeing fewer objects still pays.

So on hot paths: pass the slot and read `slot.values[i]` in place, keep one work object per node, and avoid lists that
live for one row. A `bytes` value takes 8 bytes of memory per byte.

## What is done

- Rows for the client go into packed chunks (`backend/libpq/out_buffer.loup`) and are sent when a chunk is full;
  int4, int8 and text columns are written without a string in between.
- Tuples are formed in place, in the page, the tape or the sort's memory (`heap_form_slot_tuple`, `RowCodec`).
- Index builds sort packed index tuples and write pages from them (`IndexBuildSink`, `BTSpool`).
- Integer operators, sums and counts run without a function call (`execIntOps.loup`); hash joins, grouping and btree
  searches hash and compare integer keys the same way.
- Columns that nobody reads are not decoded (`allowColumnSkipping`).
- Deleting several items from an index page compacts it once.
- A btree scan whose keys are all on the first column checks a page's first and last tuple and, when both pass, takes the
  page as a whole (`allPass`).
- Merge joins compare integer keys without a call; a trimmed tuplestore drops its rows 128 at a time.
- The pins of a backend are kept in eight slots, not in a dictionary.

- Loops over a list's own memory use the processor's vector and hash instructions where it has them, chosen when the
  program starts (`port/simd.loup`, `port/simd_native.loup`): page checksums (5.0 to 0.3 us a page), CRC-32C of WAL
  records (210 to 33 ns for a small one), SHA-256 (3.2 to 0.1 us a block; a SCRAM password 60 to 2.3 ms), TLS's
  AES-GCM (18 to 213 MB/s), and packing the bytes of files. The assembler source is `tools/simd/kernels.s`;
  `tools/simd/gen_simd.py` turns it into `port/simd_sys.loup`, and `tools/simd/check.sh` compares every loop with
  its portable version.
- Pages are read and written in place (`port/list_memory.loup`), and a new page is a copy of an empty one.
- Texts are cut out of pages, compared and put into the other case by vector instructions, and moves within pages use
  them from 32 bytes on. These loops take the `PageData`, not its list (below).
- A heap page's rows can be worked on together (`access/heap/page_batch.loup`): a sequential scan puts a page through
  the conditions of its qual that compare or calculate with integer columns, and count, sum, avg, min and max of such
  expressions over a whole table take a page at a time (`AggState.advanceByPage`). A page with a NULL among the columns,
  or a result out of range, goes row by row as before, so errors come in upstream's order. EXPLAIN ANALYZE goes row by
  row.
- By-value columns before the first one of variable length are read from fixed places (`HeapDesc.addFast`).
- A call site of a SQL function keeps its parsed, analysed and planned body for the session (`sqlfunc_session.loup`), as
  one of a PL/pgSQL function does.
- A one-row SELECT by primary key made 4600 heap objects (build b63), which is where about half of its 0.5 ms went. The
  parser's values, the catalog lookups and the node copies make far fewer now. Count them with
  `tools/leakcheck/alloc_by_function.py`: an object with ten empty list fields is eleven allocations, so an object of
  that kind made for each node or token is worth keeping and clearing (`CopyWalker.reset`), and lists that only some
  users of a class need belong into an object of their own (`GramTree`).
- A numeric, text or other by-reference column of a scanned row is only located at first; its value is made by the first
  step that reads it (`slot_fetchsome`, `slot_fetchref`, `heap_deform_later`). Only the expression interpreter does this:
  everybody else calls `slot_getsomeattrs`, which completes the row. The filters of TPC-H's q6 went from 30 to 10 times
  upstream's time.
- Numerics of up to four digits (base 10000) are compared, added, subtracted, multiplied and summed as one integer, read
  where they stand (`packedMath`, `countFew`). Natively a `Numeric` handed to a function is copied, which takes longer
  than the arithmetic.
- A quicksort of texts first compares seven bytes of each, taken after what all of them have in common (`leadWords`).
- The trees of rules, defaults and constraints are kept by their text (`stringToNode`).
- The statistics of a column are decoded once for each version of its pg_statistic row (`lookupAttStats`), and the
  values of a slot once for that (`slotValues`); before, the cache of parsed values was never emptied.

## Pitfall: making and copying lists (Loup's main of 2026-12-28)

For 1024 elements: `xs + none` 0.5 us, filling with push 1.4 us, `xs.slice(0, n)` 3.5 us. `let t = GLOBAL_LIST;` copies
the list (1.5 us for 2048 elements): index the global itself, or pass it to a function as an argument (2 ns). A function
that returns a `var` list in one place and part of it in another copies the list on the way out: cut in a function of
its own.

Passing, returning or binding a struct copies the lists in it; the same as a class costs 3 to 6 ns. So `ArrayType` and
`CompositeType` are classes. A push through another object's field (`p.x.push(v)`) copies the list: use a method of `p`.

Block loops (`for (b in data by 64) { } tail (r) { }`) copy each block first and are 1.3 to 1.9 times slower than a loop
with an index (status/loup-asks/block-loop-copies-each-block.md). Not on hot paths until that changes.

### Binding a list that something owns (`let t = o.items;`)

Until 1.36.3 the native compilers copied the list at `let t = o.items;` and `let t = TABLE;`: 0.3-3 us for 3000 numbers,
1.3-1.9 us for 100 strings, at every call. Our branch of Loup reads it where it is (12-16 ns) when nothing that the
function runs can write the variable, a field on the path or the global it starts at. It still copies where

- the function, or anything it calls, writes a field of that name or that global. A lazily filled table is the usual case:
  the function that fills it writes the global. Index the global in place there (`TABLE[i]`, 14-20 ns);
- the value is a struct (about 60 ns), the variable is a `var`, or the path goes through a call (`f().items`);
- the list is returned: `func table(): list[int] { return TABLE; }` copies for every caller.

## Idle connections

`tests/native/idle_connections.py PORT PID N...` (2027-01-02, 4 cores):

| Server | Idle sessions | Memory of each | Connecting | `select 1` beside them |
| --- | --- | --- | --- | --- |
| ours | 0 | | | 137 us |
| ours | 1,000 | 43 kB | 1.3 ms | 130 us |
| ours | 10,000 | 40 kB | 1.7 ms | 142 us |
| upstream | 50 | 1,394 kB | 1.9 ms | 44 us |

A session's memory is used again by the next one. What made sessions cost more: buffers made before they were needed,
the coroutine frame of `session` (16 kB; what only the start needs is in functions of its own), and lists of all
sessions that were walked for each one that came or went.

## Growth with size

`tools/scale/scale.py run HOST PORT OUT` times about 75 statements at n and 4n on a server, `compare REFERENCE OURS`
shows which grow faster here than upstream. Of what it found on 2026-12-29 one remains: `xmlagg`, which parses the text
so far again for each value (as upstream does). Arrays built one element at a time in PL/pgSQL (`a := a || x`,
`a[i] := x`) grow in place since then: 8000 steps take 9 ms, upstream 1.3 to 4.9 ms.

Usual causes: `dict.remove` (costs the size of the dict), a list rebuilt to drop one element, `let xs = o.p.list;` in
a function called per element (index `o.p.list[i]` through a `let` of the object instead), insertion sorts.

## Values that are never freed

Small shapes that leave a value behind on every call (repros: status/loup-asks/struct-in-some-or-returned-call-leaks.md,
option-of-struct-set-in-loop-leaks.md). A sweep over all functions of pg_proc on 2026-12-29 found 96 of them:
- `Ok(v) => { fc.setResult(Datum.Bytes(v)); }`: use `fc.setBytes(v)`.
- `Result[Option[T], E]`: return `Option[T]` and throw the error.
- `return f(a)` where `f` answers a heap value and `a` is a local that owns one: `let r = f(a); return r;`.
- `let r = S(..); return Some(r);` of a struct with a list: `return Some(S(..));`.
- `Some(r) => { return Some(r); }` of an `Option[list]`: return the variable that was matched.
- an `Option` of a struct with a list, set in a loop: make the struct a class.
- a list of a module's variable whose objects are replaced (`STATES[i] = s`): a list of slots whose field is replaced.
- a function value that takes or gives a list: a method of a class.
- a function that calls itself and answers a list: split it in two or use a loop.

The compiler releases what `o.xs[i] = v` replaces only when it can prove that the field `xs` is the element's one owner,
and it decides that once for the whole program. One use of a field that it cannot follow keeps every value ever replaced
in that field, in all sessions, for good. The same goes for a class's field of an enum type (`FmgrResult.value`).

For lists of values (`list[Datum]`) every use in the program must be one of `o.xs[i]`, `o.xs[i] = v`, `o.xs.push(v)`,
`.pop()` and `.length()`, and what is stored into the field as a whole a fresh list literal. Not allowed: `let xs = o.xs`,
`f(o.xs)`, `o.xs.slice(..)`, `o.xs = other`. So row slots have `refLane(n)` and `setRefs(refs)`, call frames
`argRefLane(fc)`, and a value's image comes from `refDatumImage(d, ..)`, not from a `match` on the field.

All of this is lost when a release may "write anything". The compiler's summary of what a function may write goes by
names: a field or global named like a method that the standard library calls in an operator or a finalizer (`minus`,
`plus`, `compareTo`, ...) counts as a function value that this method call may run. A field `minus` in format()'s parser
did that to the whole server. `tools/lint/finalizers.py` finds such names.

To see what the compiler decided: `LOUP_LLVM_P2_DEBUG=@ tools/build.sh` prints `elem_fields=` (lists that release) and
`fin_enum_fields`, and for a rejected field the first function that got it rejected.

A text taken out of a `Datum` may be given only to functions that the compiler can follow. One that hands its parameter
to machine code (`asm`), or to a method that is overridden, stops the whole program from freeing the texts and numbers in
any Datum: `rawBytes` did that from 754bd02 to bed2bba, 65 bytes a text and row. It now puts the text into a field first
(`HeldText`). `tools/leakcheck/unfreed_types.sh BUILD_LOG` fails when it happens again; run it for every server build.

A field of the struct inside an exception (`f(e.edata, e.edata.context)`, `let m = e.edata.message`) given to a function
keeps every error that the program ever catches: 900 to 1400 bytes each. Bind the struct first (`let d = e.edata;`);
`tools/lint/edata_fields.py` finds the others. A function that answers `bytes` did not release the objects made for its
arguments (a session's object for each `to_tsvector` and `record_send`): fixed in the compiler after 1.36.3.

More shapes that kept memory, and which of them the compiler now frees: `status/loup-asks/native-small-leaks-of-common-shapes.md`.

## Pitfall: a list given to a function value

In the whole server a call through a function value (`let f = HOOK[0]; f(p.w, ...)`) copies its list arguments, 0.5 us
for a page, and what the function writes goes into the copy. A small program built from the same source may pass the
list itself. Hooks take the object that holds the list.

## Pitfall: buffers under the interpreter

Under `loup test`, once an `io.buffer.Buffer` is held in a module variable every later call costs about 0.4 s. Hold the
raw handle instead, as `heaptuple.loup` does (`TEXT_HANDLE`).

## Measuring

Compare the same statements on this server and on the reference cluster, one after the other on an idle machine. Rows
that EXPLAIN ANALYZE shows as "Storage: Disk" on one side only are a difference of behaviour, not of speed: that is how
the missing tuplestore_trim of merge joins was found.

`tools/scale/tpch_tables.sql` and `tpch_queries.sql` are a small workload like TPC-H's (60000 order lines);
`tools/scale/tpch_compare.py` compares two runs. `tools/scale/scale.py` is for how times grow with size.

## IN lists and comparisons of texts

`= ANY` and `<> ALL` of a constant array of nine or more elements look the value up in a table made at the first
evaluation (`executor/execArrayOps.loup`), as upstream's ExecEvalHashedScalarArrayOp does: integers, dates, timestamps and
texts; other types still compare one by one. Shorter lists, and `=` and `<>` of texts and character(n), compare in place
without a call, when the collation is deterministic. `tools/fuzz/in_lists.sql` compares the results with upstream's.

## Rows copied as they are
`CREATE TABLE AS SELECT *` and REFRESH MATERIALIZED VIEW take a tuple's bytes when its columns are those of the new table
(`access/heap/row_copy.loup`); 60,000 rows of a 16-column table: 340 ms before, 53 ms now, upstream 50 to 60 ms. It applies
to a slot that still holds the access method's tuple (`TupleTableSlot.kept`). Numerics go into tuples without an image of
their bytes (`numericHeader` in heaptuple.loup).

Two ways in which this work made the server stop freeing values, both found by `tools/leakcheck/unfreed_types.sh` on the
build log: a Datum's text handed to `memcmpBytes` (it may call machine code through a function value), and two list elements
passed straight to a function that changes nothing (status/loup-asks/native-two-list-elements-to-pure-call.md).

Build of 7b6ee64 (2027-01-02), milliseconds here / upstream: q1 372/31, q3 30/5.6, q4 34/5, q6 29/3.1, q12 77/8.2,
q18 218/25, LIKE 40/4.2, sort 65/15, window 64/15, bulk insert with update and delete 203/84; pgbench select-only
0.46/0.05, tpcb-like 2.6/0.47, prepared 0.13/0.04 and 0.9/0.38.

Build of df5e3a0 with the compilers of loup's branch `claude/upbeat-fermat-kkbd4s` (one index test for an inline list
access, inlining that counts warm blocks): q1 300, q3 27, q4 24, q6 21, q12 57, q18 191, LIKE 30, sort 59, window 48, bulk
insert with update and delete 184; select-only 0.41, tpcb-like 2.5, prepared 0.12 and 0.89. The binary is 5% smaller and all
243 regression tests pass. The toolchain of CLAUDE.md does not have these changes yet.
With that branch's larger cache of registry leaves as well (build of 3ffd236): q1 275, q12 56, q18 181, sort 55; an update
of all 60,000 rows 702 ms (810 before; upstream about 200), select-only 0.39, tpcb-like 2.4, prepared 0.12 and 0.88.
