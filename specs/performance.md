# Performance notes (E17.9)

How the per-row paths are written, and what things cost natively on Loup 1.36.1. Read this before changing an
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
`switch`. Loup 1.36.1's backend lowers that to one comparison per class, one after the other: 14% of an `UPDATE`'s time.
Loup's main has a binary search there (c8e3e39345, after 1.36.1); nothing to do here but wait for the release, and to
free fewer objects.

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

## Pitfall: buffers under the interpreter

Under `loup test`, once an `io.buffer.Buffer` is held in a module variable every later call costs about 0.4 s. Hold the
raw handle instead, as `heaptuple.loup` does (`TEXT_HANDLE`).

## Measuring

Compare the same statements on this server and on the reference cluster, one after the other on an idle machine. Rows
that EXPLAIN ANALYZE shows as "Storage: Disk" on one side only are a difference of behaviour, not of speed: that is how
the missing tuplestore_trim of merge joins was found.
