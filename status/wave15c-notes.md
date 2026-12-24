# Wave 15c: replication and recovery against upstream's TAP suites (2026-12-24, cloud session)

Roadmap E17.3. The suites run against a native Loup server (`initdb`, `postgres`, `psql`, `pg_controldata`, `pg_waldump`,
`pg_rewind`, ... are ours; the remaining tools are upstream's).

## src/test/subscription (native build of fb94287)
- Pass: 004, 006, 007, 009, 017, 019, 021, 025, 027, 031, 033, 036, 037.
- Fixed since, to be verified: 001 (COPY into a table without columns), 002, 003, 013, 035 (two NULLs in a replicated row
  crashed the server), 010 (two sessions got one replication origin ID), 020 (a message's LSN), 029, 030
  (`track_commit_timestamp` had no effect with a data directory), 034 (temporal keys: the equality strategy of GiST).
- Wait for wave 14p (binary COPY, COPY (query) TO, identity columns in COPY): 008, 011, 014, 028.
- Wait for wave 14q (pg_stat_*): 015, 016, 018, 022, 023, 024, 032, 038, 100 from its 24th check on.
- 005 needs a database in LATIN1, which the server does not have; 012 needs ICU in the harness's environment.
- To run them before 14q, `wait_for_catchup` has to look at `pg_replication_slots.confirmed_flush_lsn`.

## src/test/recovery
- Pass: 002, 003, 005, 008, 010, 014, 015, 016, 021, 032, 033, 034, 036, 037, 044, 045, 052, 054, 060.
- Fixed since, to be verified: 009 (check 30), 018, 026, 031 (lock conflicts on a standby), 035, 053, 056.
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

## Next
- Build natively, then the suites above that are "fixed since"; recovery 040 without its pg_stat_* checks.
