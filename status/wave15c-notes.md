# Wave 15c: replication and recovery against upstream's TAP suites (2026-12-24, cloud session)

Roadmap E17.3. The suites run against a native Loup server (`initdb`, `postgres`, `psql`, `pg_controldata`, `pg_waldump`,
`pg_rewind`, ... are ours; the remaining tools are upstream's).

## src/test/subscription (native build of fb94287)
- Pass: 004, 005 (databases in other encodings), 006, 007, 009, 012, 017, 019, 021, 025 (but for its last check, below),
  027, 031, 033, 036, 037; on the later build of 2026-12-24 also 002, 003, 013, 020, 029, 030, 034.
- Fixed since, to be verified: 001 (COPY into a table without columns), 002, 003, 013, 035 (two NULLs in a replicated row
  crashed the server), 010 (two sessions got one replication origin ID), 020 (a message's LSN), 029, 030
  (`track_commit_timestamp` had no effect with a data directory), 034 (temporal keys: the equality strategy of GiST).
- Wait for wave 14p (binary COPY, COPY (query) TO, identity columns in COPY): 008, 011, 014, 028.
- Wait for wave 14q (pg_stat_*): 015, 016, 018, 022, 023, 024, 032, 038, 100 from its 24th check on.
- 025's last check found that a walsender which is behind used the publications of the present for older rows. Fixed
  since (`historicCatalogs` in `catalog/catxact.loup`), to be verified.
- To run them before 14q, `wait_for_catchup` has to look at `pg_replication_slots.confirmed_flush_lsn`.

## src/test/recovery
- Pass: 002, 003, 005, 008, 009, 010, 014, 015, 016, 018, 021, 032, 033, 034, 036, 037, 044, 045, 052,
  053, 054, 056, 060.
- Fixed since, to be verified: 026 (a record cut off at a segment's end), 031 (aborts reach the standby). 035 stops at its
  last scenario, which needs the injection point `promotion-after-wal-segment-cleanup` and pg_stat_activity.
- Wait for wave 14q: 001, 004, 006, 007, 012, 017, 019, 020, 023, 024, 025, 028, 029, 030, 038, 041, 042, 046-051, 055, 057,
  059; 027 in part.
- Not applicable by design: 013 and 022 (they kill one backend process: here every session lives in one process), 039 and
  043 (they read or damage upstream's WAL page headers; the WAL format is ours).

## What changed
- **Catalog uniqueness between sessions**: `catalog/catxact.loup` looks for a row with the same unique key by a running
  transaction, waits for its end and raises the unique violation (`catalog_unique_test`). The DETAIL is always shown;
  upstream hides the key from a role without SELECT on the catalog.
- **Startup** (`postmaster/standby_tasks.loup` `settingsInForce`): changed settings are logged to WAL, commit timestamps
  begin and the transaction ID limits are set in every kind of start.
- **Slot synchronization**, exported snapshots as files, `pg_subtrans` files, recovery conflicts with locks, buffer pins,
  snapshots, tablespaces and databases, logical decoding switched on and off at run time.
- **Log lines of walsenders** (`replication/walsender_log.loup`): slots acquired and released, the steps to a consistent
  point, exported snapshots.

- **Authentication**: LDAP (`port/ldap`, written from the RFCs), ident, host names in pg_hba.conf, `log_hostname`.
- **WAL**: transaction aborts are logged when a standby may need them; OVERWRITE_CONTRECORD marks a record that a crash cut
  off.

## contrib suites (native build of d7c972f)
- Wait for wave 14o: parts of postgres_fdw (FULL JOIN against constants, eager and partial aggregation, ordered-set
  aggregates, GROUP BY reordering). For 14p: COPY of foreign tables, COPY FREEZE (pg_visibility). For 14q: amcheck/check_heap,
  earthdistance, pageinspect/oldextversions, postgres_fdw's connection checks.
- On a cluster with a data directory (native build of c5753b8): auto_explain, basic_archive, pg_walinspect and
  pg_stash_advice are identical. pg_stat_statements: utility and level_tracking wait for COPY (query) TO, extended and
  oldextversions for wave 14q; `parallel` differs because one participant does all the work, and one nested statement has
  `plans` 0 (below). test_decoding: `prepared` crashed the server and took the later tests with it; run on their own,
  replorigin, time, messages, repack, spill, truncate and rowtypes_alter are identical. ddl, toast, slot, stream and
  twophase_stream are fixed since, to be verified; stats waits for 14q; rewrite asks for the size of a system
  catalog's TOAST table, which has no pages here.
- Fixed since, to be verified: dblink (IntervalStyle set within a statement), intarray (compressed GiST keys), pg_trgm
  (distance operators that return real), pg_visibility (the scan of an UPDATE's own table), postgres_fdw (asynchronous scans
  below INSERT, row marks of foreign children), seg/security (search_path in CREATE SCHEMA's elements), pg_plan_advice and
  pg_stash_advice (the server ran out of memory).
- **Foreign keys** probe the parent's index directly (`ri_FastPathCheck`, `utils/adt/ri_constraint_cache.loup`), as upstream;
  the queries of all other cases keep their plan (`tcop/spi_saved.loup`). Before, each row parsed and planned a query: 1.5 ms
  and 170 KB that was never freed.

## Encodings
- Databases in every server encoding (specs/encodings.md); 13 of them compared with a reference that has ICU.

## Known gap: plans of statements in functions
- Statements in SQL and PL/pgSQL functions get a generic plan at once. Upstream plans the first five calls for their
  arguments and then compares costs (GetCachedPlan). It shows in pg_stat_statements' `plans` and in auto_explain. Do it
  when a Loup release frees the memory of a plan: until then each custom plan would leak.

## Sessions (E01.3, E01.5)
- The server crashed at the end of a session after some 40 had come and gone, in every build so far: a compiler bug that
  only a program of this size shows (status/loup-asks/native-loop-push-struct-freed.md, `tools/lint/struct_loop_push.py`).
- `tests/native/session_failure.py`: 14 ways to lose a session in the middle of its work; the others go on, with the
  output of upstream (native build of 40a2fcd).
- `tests/native/idle_connections.py`, same build: 640-700 kB per idle session (upstream 1.3 MB). Connecting got slower
  with the open sessions (3 ms at first, 41 ms beside 1000): fixed since, to be verified. `select 1` takes 450 us
  (upstream 50 us) and leaves about 20 kB that is never freed.

## Next
- Build natively, then the suites above that are "fixed since"; recovery 040 without its pg_stat_* checks.

## Build b27 (a9cd07b)

- The crash at the end of a session is gone; connecting takes 11-16 ms with up to 1800 sessions (was 41 ms and rising).
- test_decoding: only rewrite (8, by design), stats (pgstat) and stream (4, fixed after the build) differ;
  postgres_fdw and dblink show only gaps of waves 14o, 14p and 14q; recovery 035 passes.
- Found on it and fixed after: index locks of scans and ANALYZE as pg_locks shows them, a batch of rows for a foreign
  table is sent before another node's BEFORE ROW trigger runs, the record of a multi-row insert is streamed whole, the
  statement that PL/pgSQL names for a timeout, SQLSTATE and LOCATION of pg_hba.conf errors, StartTLS over ldaps.

## After b28 (7abf690)

- Rows go to the client while the query runs; before, a result was kept whole until the end and copied again and again.
- CREATE INDEX sorts with `Tuplesort`, whose order and duplicate errors are upstream's (ties by TID).
- indcheckxmin and transient plans; a snapshot's horizon counts prepared transactions after a restart; a closed session
  frees its memory (object cycles are never freed: a session must not be reachable from what it owns).
- Settings: every enum value and check hook compared with upstream. `SET seed`, `quote_all_identifiers`, `array_nulls`,
  `debug_print_*`, `external_pid_file`, `checkpoint_warning` and `log_lock_failures` had no effect before.
- `tests/harness/tools/diff_locations.py` over upstream's regression files (b28): some 10,000 messages compared,
  6 with another source location, all fixed since.
- Still without effect: `log_startup_progress_interval`, `trace_notify` and `syslog_*`.

## After b29 (87a3ef5): node trees

- `tests/harness/tools/diff_trees.py` compared the parse, rewritten and plan trees of 210 of upstream's regression files.
  Found and fixed: temporary tables were planned as parallel-safe; rules ignored `session_replication_role`; a stored rule
  took no locks on its tables; MERGE's actions named the wrong side; a PL/pgSQL record field had its type's collation, not
  its column's; the body of a new SQL function was not rewritten, so that errors came at the first call only; a cursor
  over a statement that rules turn into another opened. `tcp_*` settings now show and set the socket's own values.
- Differences left on purpose: `pg_ndistinct`, `pg_dependencies` and `pg_mcv_list` keep a layout of our own, which a cast
  to bytea shows.

## Builds of 2026-12-26 (4e1c96d, 5a7077f, a736925)

- Speed: specs/performance.md has what costs time natively, the benchmark and the two rounds so far (most queries of the
  benchmark take 40-70% of what they took; upstream is still 5 to 30 times faster).
- REFRESH MATERIALIZED VIEW CONCURRENTLY merges with SQL as upstream does; RETURN NEXT checks row types and typmods; a
  row's column keeps its collation.
- Materialize under a merge join drops the rows before the mark (before, it kept them all).
- Configuration files: a scanner after guc-file.l; every report compared with upstream on a file with 40 kinds of
  mistakes (`tests/unit/utils/guc_reload_test.lpscr`). `include_dir` names its context lines in pg_hba.conf, too.
- Start and recovery: 111 broken starts compared with upstream, message, SQLSTATE and LOCATION. A server on a data
  directory refuses to run as root. `postgres --check` works; `--boot` reads its options, then ends with an error (a new
  cluster is made by `postgres --initdb`).
- `log_parser_stats` and its three relatives report; VACUUM VERBOSE, REINDEX and REPACK show CPU time and WAL.
- 5a7077f must not be used by itself: an insert into a table with a GiST index fails there.

## Builds b34, b35 (a9c1491, 763f1f2) and what they showed

- Regress, each file on a fresh database (`tests/compat/regress-each-2026-12-26.txt`): 183 of 232 files without a
  difference. What is left in the others belongs to waves 14o, 14p and 14q, except setup-only differences.
- TAP: src/test/subscription passes but for the files that read pg_stat_* (14q) or COPY what 14p adds; initdb 001,
  pg_dump 010, amcheck 001/002, postgres_fdw 001/010, pg_resetwal and pg_rewind 001-007, 009-011 pass.
- **A server whose template1 was dropped lost every catalog change at the next connection**: `ensureCatalogStores` took
  the missing template1 for a new cluster. Found by pg_dump's 011_restore.
- The WAL summarizer stopped for good after a segment switch that left more than 8 MB behind.
- A fast shutdown of a standby did not record how far it had replayed, so pg_rewind saw nothing to rewind.
- A session that ended while its work waited could be resumed after it was gone: `session_failure.py` runs that.
- Text that is not valid in the database encoding passes through text functions byte for byte (`rawText`,
  `byteSub`); an interpreted string cannot hold it, so only native tests can show it.
- Notices held back until the statement flushes go out before `client_min_messages` changes: upstream decides when
  the message is raised.
- The waits of pg_rewind 007/008 need pg_stat_replication: they were run with a Cluster.pm that sleeps instead.

## Builds b36, b37 (49a440a, aad8906)

- **A walsender that waited for `synchronized_standby_slots` stopped every read of every connection**: its loop slept
  for nothing, `sleep(0)` returns at once, and the event loop only looks at the sockets when nobody can run. After a
  minute `wal_sender_timeout` ended all replication. Loops that give way must sleep for at least 1 ns.
- Catalog files are packed, and databases that share their catalogs share the file (specs/persistence.md).
- src/test/recovery: every file that still fails stops at a pg_stat_* function (wave 14q).

## The next Loup release (tried from loup's main, 40808f3c49)

Its front end refuses what 1.36.1 lets pass: a binding named `box`, `\{` in a string, a name imported twice, an `asm`
block in a function without `@unsafe("reason")`. The sources are free of these; `tools/lint/double_imports.py` keeps
the imports so. Its check of what each function may write grows with the square of the program: loup-llvm needs a fix
for it to build this server in reasonable time.
