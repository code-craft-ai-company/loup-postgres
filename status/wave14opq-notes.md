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
