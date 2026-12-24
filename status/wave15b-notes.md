# Wave 15b: limits, resources, parallel query (2026-12-23, cloud session)

Checked by the front end on the whole server, by unit tests and by comparing plans with the reference; not yet run in a
native server. Waves 14o, 14p and 14q (planner joins and aggregates, COPY, statistics) are still on the lead's machine only,
so partial aggregation, COPY tests and everything that reads `pg_stat_*` are left out here.

## What it contains
- **Transaction ID limits** (E05.1, E05.7): warnings and refusals near wraparound, truncation of the commit log, commit
  timestamps and MultiXacts, VACUUM's failsafe, `xid_wraparound`, `pg_resetwal`'s limits. Autovacuum is not started (14q).
- **GRANT ON PARAMETER, ALTER ROLE / DATABASE SET** at login; lock waits and `log_lock_waits`; deadlock statements in the
  server log; NOT NULL and partition constraints proved from existing constraints; the DDL debug messages.
- **Single-user mode** (`postgres --single`): `source/backend/tcop/single_user.loup`.
- **Temporary files** (E07.13): sorts, hash aggregation, hash joins and tuplestores go to disk past `work_mem` through
  `source/backend/storage/file/{fd,buffile}.loup` and `utils/sort/logtape.loup`; `temp_file_limit`, `log_temp_files`,
  resource owners. The memory accounted is what upstream's memory contexts would count, so EXPLAIN shows the same
  method, passes and kilobytes.
- **EXPLAIN** (E08.10): BUFFERS, WAL, IO, MEMORY, SERIALIZE and the storage lines; pg_stat_statements' block counts.
- **Parallel query** (E07.12, E08.8): the planner's partial paths, Gather, Gather Merge, Parallel Append, parallel hash and
  bitmap scans, `debug_parallel_query`, workers in EXPLAIN ANALYZE, the refusals of parallel mode. One participant does all
  the work: the leader's plan tree runs once and the workers it reports exist only for instrumentation. Results and
  plans are upstream's; a query is not faster.
- **Plan advice** (E15.8): pg_plan_advice, pg_stash_advice, test_plan_advice, pgrowlocks, test_custom_rmgrs.
- **Moving-window aggregates** use their inverse transition functions as upstream does.

## Plan comparison
`tests/harness/tools/diff_plan.py` compares our planner with the reference's over captured queries:
1,200 serial plans and 7,084 parallel plans are the same, except 25 with ctid ranges on system catalogs (ours have no pages).

## To run after a native build
- regress: explain, select_parallel, write_parallel, partition_prune, join_hash, window, tuplesort, privileges, guc, vacuum.
- isolation: deadlock-parallel, rowtypes-alter, partition-concurrent-attach.
- src/test/modules: unsafe_tests, xid_wraparound, commit_ts, test_misc 001, 008, 009; test_plan_advice; contrib suites.
- single-user mode against upstream's output.

## Known gaps
- The use EXPLAIN shows is counted for the whole server: another session's use is included when the measured one waited.
- `current_setting` changes, savepoints and namespace changes are not refused in parallel mode.
- WAL full-page images and "buffers full" are always 0.
