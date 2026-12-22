# Data directory, WAL, checkpoints and recovery (E06)

Pages, catalogs and transaction status live in memory (`specs/storage.md`); this is how they become durable. The
on-disk format is ours (`specs/compatibility-target.md`); what clients see (`pg_current_wal_lsn()`, `pg_ls_waldir()`,
`pg_control_*()`, `pg_waldump`-like output, file names under the data directory) keeps upstream's shape.

Without `-D` (or `PGDATA`) the server stays in memory, as the unit tests and the regression harness use it.
`postgres --initdb -D DIR [-U NAME]` makes a data directory, `postgres -D DIR` serves it.

## What makes a simple design possible

- Statements never interleave: control passes to another session only at a wait point, and no page is half changed
  there. So "every page dirtied so far" is a consistent set at any commit.
- Every relation page, sequences included, goes through `MarkBufferDirty`. Large objects are catalog rows.
- A transaction's catalog changes are collected in its overlay and published at commit (`AtCommit_Catalog`).
- A transaction without a commit record counts as aborted, as upstream.

So one physical record format serves every access method: no resource manager needs redo code of its own.

## Files

| Path | Contents |
| --- | --- |
| `PG_VERSION`, `postgresql.conf`, `postgresql.auto.conf`, `pg_hba.conf`, `postmaster.pid`, `postmaster.opts` | as upstream |
| `global/pg_control` | system identifier, state, last checkpoint and its redo LSN, counters, CRC; replaced by write-temporary, fsync, rename |
| `base/<db>/<relfilenode>[_fsm\|_vm\|_init][.N]`, `global/...` | relation pages, 1 GB segments |
| `pg_catalog/<database>-<version>` | one database's catalog version (`catalog/catcodec.loup`), written when it changed |
| `pg_catalog/state-<redo LSN>` | the rest of a checkpoint: which catalog files belong to it, commit status, multixacts, prepared transactions, relation lengths |
| `pg_wal/<timeline><log><seg>` | 16 MB segments with upstream's names |

## WAL

The WAL is one byte stream; an LSN is a position in it. A record is
`length (4) | type (1) | flags (1) | xid (4) | previous LSN (8) | CRC-32C (4) | body`, padded to 8 bytes. A record is
replayed whole or not at all, so everything in one record is atomic.

| Record | Body |
| --- | --- |
| `PAGES` | page changes: locator, fork, block, then a full image or a list of changed byte ranges; new relation lengths; visibility map changes |
| `SMGR` | database created or dropped (relation forks start in `PAGES` records and end in `XACT` records) |
| `XACT` | commit, abort, prepare, commit/abort prepared: xid, children, time, dropped relations, catalog changes |
| `CATALOG` | non-transactional catalog changes (`CatalogTupleUpdateInplace`) |
| `COUNTERS` | next XID, OID, multixact and its members, catalog tuple id |
| `CHECKPOINT` | redo LSN and counters |
| `NOOP` | `pg_switch_wal()` (fills the segment), restore points |

**Page changes.** `MarkBufferDirty` puts the buffer on the pool's *unlogged* list. `XLogDirtyPages()` turns that list
into a `PAGES` record. The first record of a page after a checkpoint is its full image (upstream's full-page write,
which also repairs torn pages) and keeps a copy of the page; a later one holds only the bytes that differ from the
copy. Checkpoints drop the copies. Pages of temporary and unlogged relations are skipped.

**Commit.** `XLogDirtyPages()`, then the `XACT` record, then (with `synchronous_commit` on) write and fsync up to it,
then the status goes to CLOG. A transaction that wrote nothing logs nothing. With `synchronous_commit = off` the
record goes to the operating system at once and is synced with the next commit or checkpoint (there is no walwriter).

**The rule.** No page reaches a data file before the WAL that describes it is on disk.

## Checkpoint

1. `XLogDirtyPages()`; flush the WAL; the redo LSN is its end, where the checkpoint's own record will start (nothing
   else can run in between).
2. Write every dirty page to its file, the free space maps, the changed databases' catalog files and
   `pg_catalog/state-<redo LSN>`; fsync the files and directories.
3. Write the `CHECKPOINT` record, flush it, replace `global/pg_control`.
4. Remove the files of relations dropped before the checkpoint, older `pg_catalog` files, and WAL segments before the
   redo LSN (kept for `wal_keep_size`, slots and the archiver; recycled otherwise).

A crash during step 2 leaves some files newer than the last finished checkpoint. Recovery starts at that older
checkpoint, and every page written since then begins there with a full image, so it does not matter.

Checkpoints run at shutdown, on `CHECKPOINT`, after `checkpoint_timeout`, when `max_wal_size` is reached, and before
`CREATE DATABASE ... STRATEGY file_copy`.

## Recovery

Read `global/pg_control`. State *shut down*: load the checkpoint and go on. Otherwise replay from its redo LSN: check
length, CRC and previous LSN; stop at the first record that fails. Pages are changed in the buffer pool, commits set
CLOG and are folded into the catalog versions, files are created and removed. Then prepared transactions get their
locks back, the counters move past everything seen, and a checkpoint ends recovery. Unlogged relations are truncated
afterwards in a transaction of the server's own (`storage/file/reinit.loup`; there are no init forks).

## Configuration files

`utils/misc/guc_reload.loup` reads `postgresql.conf` (with `include`, `include_if_exists`, `include_dir`) and
`postgresql.auto.conf`. `ALTER SYSTEM` writes the latter. SIGHUP and `pg_reload_conf()` ask for a reload; it happens in
the postmaster's loop or before the next command of any session, whichever comes first, and every session applies the
files' settings before its next command.

## Where the code is

| Module | Part |
| --- | --- |
| `port/filestore.loup`, `port/fd_sys.loup` | the `FileStore` interface; by system call, and in memory with a *crash* that drops what was not fsynced |
| `access/transam/xlogstream.loup` | records, segments, flushing, reading back |
| `access/transam/xlogpages.loup` | the unlogged list, page copies, differences, replay |
| `storage/smgr/md.loup` | relation files; pages are read when first needed and written only by checkpoints |
| `access/transam/xlog.loup` | commit records, checkpoints, `pg_control`, recovery |
| `utils/init/datadir.loup`, `postmaster/postmaster.loup` | the directory, `postmaster.pid`, signals, shutdown |

Tests: `tests/unit/wal/` (crashes at every fsync on the in-memory store), `tests/unit/utils/guc_reload_test.lpscr`.

## Not done

Archiving and recovery targets (E06.5), WAL summaries (E06.6), a walwriter, `wal_compression`, `pg_backup_start`; the
sizes `pg_relation_size` gives for system catalogs restart from initdb's; temporary relations of sessions cut off by a
shutdown keep their catalog rows.
