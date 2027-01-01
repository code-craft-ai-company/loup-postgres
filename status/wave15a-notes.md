# Wave 15a: server log, archiving and recovery, tools (cloud session, branch claude/upbeat-fermat-kkbd4s)

## Contents
- E01.14, E01.15: server log (specs/server-log.md).
- E06.5: archiving, `pg_backup_start` / `pg_backup_stop`, point-in-time recovery, timelines (specs/persistence.md).
- E14.4, first part: `pg_archivecleanup`, `pg_controldata`; `tools/build_tools.sh` builds them in seconds.
  Compared with upstream's binaries: tests/native/pg_archivecleanup.sh (37 runs, identical); pg_controldata's option
  handling and the report (one line differs: our REDO location is the checkpoint's own).
- `pg_walsummary`, `pg_resetwal` (tests/native/pg_resetwal.sh, 70 runs) and `pg_checksums`
  (tests/native/pg_checksums.sh, 46 runs): output, exit status and files identical to upstream's on an upstream cluster.
- `pg_waldump` (tests/native/pg_waldump.sh, 62 runs of arguments and errors): our records shown as the upstream records
  that do their work; compressed archives are refused as by an upstream build without the libraries.
- Page checksums (`storage/page/verify.loup`): stored in the data files, checked on reading, with
  `ignore_checksum_failure` and `zero_damaged_pages`; `initdb --no-data-checksums`.
- `initdb --wal-segsize`: the server takes the segment size from the control file.
- `tools/sysprobe.sh`: run it after a change to source/port/*_sys.loup. It found that every failing system call threw
  (`uint64 as int` overflows for negative results) and gave the form of a byte store loup-llbe takes
  (`mov byte ptr [rdi], sil`).

## To verify with a build
- `initdb`, start with `-D`, `kill -9` and restart, archiving with `cp`, recovery to a target, the server log against
  the reference, authentication with psql.
- Checksums: the damaged-page cases in the server against upstream's messages, pg_checksums on our own data directory;
  the cost of a checkpoint's checksums.
- `initdb --wal-segsize=1`, then crash recovery and archiving; pg_resetwal on our own data directory, then a start.

## Left of E14.4
- The TAP suites of the tools need a Perl test harness run against our binaries.

## E14.6: pg_dump, pg_dumpall, pg_restore

Done against an upstream server: `tests/native/pg_dump.sh` 134 cases identical, all of `src/bin/pg_dump/t` passes
(13,467 checks). Not tried yet against our own server. Differences left:
- `-j` runs one job after the other in one process (`pg_backup_parallel.loup`): right results, no speed-up.
- lz4 and zstd compression are refused, as in an upstream built without them.
- An interrupted dump leaves its partial output (upstream's on_exit_close_archive is not done).
Command-line arguments, paths and messages of the client programs now keep bytes that are not UTF-8
(`port/process_sys.loup` `commandArguments`, `common/escaped_text.loup`).

## E13: replication; E15.6: dblink and postgres_fdw

Written, type-checked in parts, and covered by unit tests only where named. None of it has run in a native server yet.
- Walsender and physical slots (`replication/walsender.loup`, `slot.loup`; unit tests walsender, slot).
- Standby (`postmaster/standby_tasks.loup`, `access/transam/standby_source.loup`, `storage/ipc/standby.loup`,
  `replication/walreceiver.loup`): replay beside read-only sessions, conflicts, pause, promotion, `WAIT FOR LSN`.
- Synchronous replication (`replication/syncrep.loup`, `syncrep_gram.loup`; unit test syncrep).
- Logical decoding (`replication/logical/`): changes are logged as `XLR_LOGICAL` records next to the page changes;
  test_decoding and pgoutput; origins; exported snapshots; `synchronized_standby_slots`.
- Subscriptions: a worker is a session without a client (`postmaster/worker_session.loup`, `logical_workers.loup`);
  `launcher_main`, `worker`, `apply_change`, `tablesync`, `sequencesync`, `syncutils` follow the upstream files of those
  names.
- dblink, foreign tables, postgres_fdw with asynchronous scans.

Differences left:
- Parallel apply workers (`streaming = parallel`) came later: applyparallelworker.loup and parallel_shared.loup. What the
  leader and a worker share is an object; the two locks per transaction are upstream's, so deadlocks are found.
- Commit timestamps are not recorded, so `*_origin_differs` and `update_deleted` conflicts are never reported, and the
  xmin of `pg_conflict_detection` does not advance.
- Table synchronization copies in the text format also with `binary = true`, and inserts after the last row has come.
- pgoutput uses the current catalogs, not those at the time of the change.
- No cascading walsender from a standby, no restartpoint log lines, no spill and stream counters.

## Client programs for backups and standbys (E14.5)
- pg_basebackup, pg_receivewal, pg_recvlogical, pg_verifybackup, pg_combinebackup and pg_createsubscriber pass their
  upstream TAP suites (`src/bin/{pg_basebackup,pg_verifybackup,pg_combinebackup}/t`) against upstream's server. Without
  SSL, LZ4 and ZSTD. pg_createsubscriber talks to the standby through a Unix-domain socket, which the Loup server does
  not have yet (E01.2): run 040 with `LOUP_PG_TAP_TCP=` in the environment.
- pg_rewind reads this server's own WAL, so only its option and error cases are compared
  (`tests/native/standby_tools.sh`); `src/bin/pg_rewind/t` needs a native server build. One design difference: recovery
  begins at the source's newest checkpoint, not at the last common one, because the state of the catalogs is kept for
  no older checkpoint; the pages that the source changed in between are therefore copied too.

## Scripts, pg_amcheck and pgbench (E14.8)
- createdb, dropdb, createuser, dropuser, clusterdb, vacuumdb, reindexdb, pg_isready, pg_amcheck and pgbench pass their
  upstream TAP suites (`src/bin/{scripts,pg_amcheck,pgbench}/t`) against upstream's server;
  `tests/native/scripts.sh REFERENCE_BINDIR LOUP_BINDIR` compares the output of the scripts with that of the C programs.
- pgbench: a thread of `-j` is a process that reports to the first one through a pipe (`source/bin/pgbench/run.loup`),
  because a Loup program has one thread. Random numbers follow upstream's order, so `--random-seed` gives the same runs.

## pg_ctl and pg_config (E14.3)
- pg_ctl passes `src/bin/pg_ctl/t` with upstream's server and initdb, and serves the TAP framework itself;
  `tests/native/pg_ctl.sh REFERENCE_BINDIR LOUP_BINDIR` compares 53 calls. With the Loup server: not run yet.
- pg_config passes `src/bin/pg_config/t`; compiler and flags are "not recorded".

## pg_upgrade (E14.7)
- pg_upgrade passes `src/bin/pg_upgrade/t` between clusters of upstream's server (`LOUP_PG_TAP_TCP=`: it talks to the
  servers through Unix-domain sockets); 007 needs an installation older than 19 and is skipped.
  `tests/native/pg_upgrade.sh REFERENCE_BINDIR LOUP_BINDIR` compares messages, logs, lists and the resulting files with
  those of the C program, and makes clusters that look like 11, 13, 14 and 17 to reach the checks for old versions and
  the conversion of version 18's multixacts. What only 9.x clusters need (hash indexes, `pg_clog`) is written but never ran.
- The server has binary-upgrade mode (`postgres -b`, the `binary_upgrade_*` functions,
  `source/backend/utils/init/binary_upgrade.loup`), for an upgrade from one cluster of this server to another; a cluster
  of upstream's has another file format (user decision 2026-12-06). It is compile-checked only. Expected to be missing:
  large objects, whose rows are catalog rows here and not in a file that pg_upgrade could copy.
- CREATE DATABASE checks and stores all its options. The only encoding is UTF8, the only locales are C, POSIX, C.UTF-8
  and the built-in provider's; any other encoding is refused (0A000) instead of silently ignored.

## pg_regress, pg_isolation_regress and isolationtester (E14.9)
- `source/test/{regress,isolation}`, built by `tools/build_tools.sh pg_regress pg_isolation_regress isolationtester`.
  `tests/native/pg_regress.sh REFERENCE_BINDIR LOUP_BINDIR` compares them with the C programs (messages, regression.out,
  regression.diffs, exit codes) and runs upstream's whole isolation schedule with them: 229 cases, none differs.
  libpq has `PQprint` now (`source/interfaces/libpq/fe_print.loup`), without the pager.
- A process that `pg_regress` starts removes the directory of a temporary instance's socket when `pg_regress` ends, also
  by a signal (C uses signal handlers).
- Not done: the harness scripts under `tests/harness` still call the C programs.

## Sockets of the server (E01.2)
- `listen_addresses` with several addresses, names, `*` and IPv6; `unix_socket_directories` (also abstract sockets), group
  and permissions; `postmaster.pid` and the socket lock files as in miscinit.c. `source/backend/libpq/listen_sockets.loup`,
  `source/backend/utils/init/lock_files.loup`, `source/port/listen_sys.loup`.
- `peer` authentication; `samehost` and `samenet` with the addresses of the interfaces; the limits of connections
  (max_connections, both kinds of reserved slots, CONNECTION LIMIT of roles and databases).
- `tests/native/server_sockets.sh REFERENCE_BINDIR LOUP_DIR` compares all of it with upstream's server.
- Not done: `ident` authentication, host names in pg_hba.conf, `bonjour`, TCP keepalive settings.

## contrib (E15.2 to E15.5, E15.7)
- Every module is part of the server (`source/contrib/libraries.loup`); the ones that read pages or relations are reached
  through `source/contrib/storage_modules.loup`. `tools/contrib/install_extensions.py` copies the control and script files.
- Only compile-checked and, for the type modules, compared function by function with upstream's; no contrib suite has run
  against the server since they were written.
- Simplifications: amcheck looks at GIN posting trees as chains, cannot check system catalogs (they have no pages) and
  has a fixed oldest XID; pg_walinspect names a record of several operations after the first one; uuid-ossp's time-based
  UUIDs use a random node; passwordcheck has no cracklib; sslinfo knows only connections without SSL.
- `basic_archive` is the only `archive_library`; `basebackup_to_shell` adds the target `shell` to BASE_BACKUP;
  `pg_overexplain` adds DEBUG and RANGE_TABLE to EXPLAIN (and to `auto_explain.log_extension_options`).
- oid2name and vacuumlo are programs (`tools/build_tools.sh oid2name vacuumlo`).
  `tests/native/contrib_tools.sh PSQL UPSTREAM_DIR LOUP_DIR PORT` compares them with upstream's: 49 calls, one differs,
  where upstream's oid2name crashes (`-t`, `-o` and `-f` together).
- xml2 with XSLT is written (`specs/xml.md`), not yet run in a server.
- Not done: file_fdw (needs wave 14p's COPY), sepgsql (needs SELinux).
