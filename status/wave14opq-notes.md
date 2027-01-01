# Waves 14o, 14p, 14q and autovacuum (2026-12-31, cloud session)

The three waves that existed only on the lead's machine were written anew here (the user's decision of 2026-12-31) and
are in `main`. If the lead's branches turn up, they are superseded.

## 14o: aggregates
- Ordered-set and hypothetical-set aggregates: `utils/adt/orderedsetaggs.loup`, `executor/orderedSetSort.loup`.
- Combine, serialize and deserialize functions (`numeric_agg`, `array_agg_parallel`, `aggstate`); nodeAgg runs partial,
  combining and finalizing steps.
- Planner: partial grouping for workers and partitions (`plan/partial_agg.loup`), eager aggregation
  (`path/eager_agg.loup`), reordering of GROUP BY keys (`path/group_orderings.loup`), GROUP BY without superfluous columns.
- An `internal` state is a number into a table of its module, given back with `releaseAggInternalState`.

## 14p: COPY
- `commands/copyfrom*.loup`, `copyto.loup`, `copy_options.loup`, `copysource.loup` (client, file, program). The statement
  reads the client's messages itself, as upstream does. Table synchronization and UPLOAD_MANIFEST use the same code.
- `tools/fuzz/diff_fuzz.py --kind copy --filedir DIR` compares it with the reference server.

## 14q: cumulative statistics
- `utils/activity/pgstat.loup` (counters, snapshots, resets, pg_stat/pgstat.stat), `backend_status.loup`,
  `commands/progress.loup`, the SQL functions in `utils/adt/pgstatfuncs*.loup`.
- Open: progress of GIN builds has no subphases 2-6.

## E05.8: autovacuum
- `postmaster/autovacuum*.loup`; the cost-based delay is in `commands/vacuum_delay.loup`, parallel index vacuuming in
  `commands/vacuumparallel.loup`. The launcher is a task, its workers are sessions without a client.
- A session that waits for a worker's lock cancels the worker (`storage/lmgr/deadlock.loup`).
- Open: the launcher's row in pg_stat_activity does not follow a reload that turns autovacuum off or on.

## What the whole parallel schedule showed
Until now the files of the regression suite ran one at a time, without a data directory. Running upstream's
`parallel_schedule` against a cluster with a data directory, with autovacuum on and off, showed faults that only
neighbours cause:
- temporary relations' pages that left the pool were dropped (rows lost beyond `temp_buffers`); they now go to a file;
- settings and identity of a statement are its session's again after every wait;
- rows of pg_statistic stayed after DROP TABLE;
- temporary schemas were named after the process, so every session left two rows in pg_namespace: they are numbered by
  backend, as upstream's, and used again.

The suites of `src/test/modules` showed more: an interrupted btree page deletion, a portal left behind by an error,
VACUUM's context lines, ANALYZE of types without a sort operator, event triggers of LIKE and SET EXPRESSION, and the ACL of
a relation's row type after a change of owner.

## A trap of the compiler
`listOfLists[k][i].regref[0]` makes loup-llvm stop releasing all elements of `ExprState.regref` in the whole program
(`tools/leakcheck/unfreed_types.sh` on the build's log shows it). Ordered-set aggregates keep their expressions in one flat
list with the first index and the number for each call: status/loup-asks/native-list-of-lists-element-field.md.

## Checks of 2027-01-01
- Upstream's parallel_schedule against a cluster with autovacuum on: 243 of 243. The regress suites of src/test/modules:
  70 of 70 without a difference.
- Isolation suite: 136 of 139 before the lock fixes of this day. Isolation specs of src/test/modules and contrib: all pass but
  the ones below.
- Fixed from those specs: REINDEX CONCURRENTLY waits for the users of the table and of its TOAST table in every phase;
  ALTER SCHEMA RENAME locks the schema; login event triggers lock the database's flag; REPACK (CONCURRENTLY) waits for
  the running transactions and locks the TOAST table; logical decoding gives each change the catalogs of its own time, not
  those of the commit.

Known differences:
- injection_points/syscache-update-pruned: it prunes pg_class pages under a syscache entry. Our catalogs are not pages.
- injection_points/repack_dropped: the whole-row value of a table leaves out the data of a dropped column (upstream keeps
  it until the row is rewritten); pg_column_size shows it.
- test_aio and brin/02_wal_consistency test the insides of upstream's AIO and the BRIN WAL records; neither exists here in
  that form.
