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

- From the recovery TAP suite: a promoted standby lost rows when it crashed before its first checkpoint (the lengths of
  relations learned in recovery were written as truncations); sequences on a standby are ahead as upstream's; table
  synchronization of logical replication had stopped working with the new COPY; a new logical slot could miss a
  transaction that was committing; a standby checks the settings that must not be lower than the primary's.
- VACUUM leaves pages that others have pinned (lazy_scan_noprune), waits for them when it must freeze, and scans
  eagerly (vacuum_max_eager_freeze_failure_rate).

Known differences:
- src/test/recovery: 013 and 022 (SIGKILL or SIGQUIT to one backend: the sessions share a process), 017 (shared memory of
  a process tree), the part of 019 that stops a walsender with SIGSTOP, 039 and 043 (bytes of WAL records), 042 (a backup
  without backup_label starts with upstream's pg_control), 041 (when a restartpoint is made).
- VACUUM VERBOSE: upstream's read-ahead has one more page pinned than ours, so "tuples missed" can count fewer.
- injection_points/syscache-update-pruned: it prunes pg_class pages under a syscache entry. Our catalogs are not pages.
- injection_points/repack_dropped: the whole-row value of a table leaves out the data of a dropped column (upstream keeps
  it until the row is rewritten); pg_column_size shows it.
- test_aio and brin/02_wal_consistency test the insides of upstream's AIO and the BRIN WAL records; neither exists here in
  that form.

- pg_basebackup 012_incremental_progress test 5 ("incremental backup estimate is much smaller"): accepted. Our catalogs are
  state files under `pg_catalog/` (5.4 MB a database, sent whole), not heap files; on an almost empty cluster they are half
  of any backup.

## TAP suites (E17.3), 2027-01-01
- With upstream's client programs against our server: everything in recovery, subscription, pg_basebackup,
  authentication, ssl, ldap, interfaces, src/bin and contrib passes, except for the tests below. Most of the client
  suites pass with our own programs too (`tools/build_tools.sh`; only ecpg and the OAuth hook client are missing).
- Differences that come from the design (one process; own format of files and WAL) and stay:
  - recovery 013, 017, 022, 041 and part of 019 and 046: they kill a backend, look at shared memory, stop a
    walsender or the checkpointer as a process, or expect a restartpoint that takes time.
  - recovery 039, 042, 043 and pg_waldump 001 (4 tests): they write WAL pages themselves or expect upstream's records.
  - amcheck 005 and pg_visibility 002: they damage or read the visibility map's file; ours is in the state file.
  - pg_basebackup 012 test 5: see above.
- A TAP run needs: a working directory of its own for the tests that read files next to them (recovery 027, pg_upgrade
  002, test_plan_advice 001), `OPENSSL=openssl` for ssl 001, and a `pg_config.h` with HAVE_LIBZ for our own programs,
  because the tests read from it that archives are compressed by default.
- The programs take arguments in any encoding (`commandArguments`, common/escaped_text.loup).
- VACUUM counts the memory of dead items as upstream's TidStore does (`access/common/tidstore_memory.loup`), so that the
  number of index passes and "memory usage" in VERBOSE are upstream's.
- Every src/bin, ssl and ldap suite passes with our own programs too (pg_waldump 001: see above; psql 010 needs readline).
- pg_upgrade: our pg_dump copies large objects in binary upgrade mode (their rows are catalog rows here).
- A database has its own default tablespace (`catalog/dbspace.loup`): CREATE DATABASE ... TABLESPACE and ALTER DATABASE ...
  SET TABLESPACE place the relations and the catalogs' files there; DROP DATABASE removes the whole directory.
- SQL functions are inlined in expressions that the planner does not see: constraints, defaults, index and partition key
  expressions (`installPlannerEnvSource`). Unit tests without it evaluate the function instead.
- Left as it is: `EXECUTE` of a prepared SAVEPOINT outside a transaction block ends upstream's session with FATAL
  ("DefineSavepoint: unexpected state STARTED"); ours reports that SAVEPOINT needs a transaction block.
