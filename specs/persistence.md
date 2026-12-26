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
| `pg_catalog/<database>-<version>` | one database's catalog version (`catalog/catcodec.loup`), written when it changed, with only the bytes of its words that are not zero (`packWords`); databases that share their catalogs, as those of initdb do until something changes in them, share the file too |
| `pg_catalog/state-<redo LSN>` | the rest of a checkpoint: which catalog files belong to it, commit status, multixacts, prepared transactions, relation lengths, progress of the replication origins |
| `pg_wal/<timeline><log><seg>` | segments (16 MB, or `initdb --wal-segsize`) with upstream's names |

## WAL

The WAL is one byte stream; an LSN is a position in it. A record is
`length (4) | type (1) | flags (1) | xid (4) | previous LSN (8) | CRC-32C (4) | body`, padded to 8 bytes. A record is
replayed whole or not at all, so everything in one record is atomic.

| Record | Body |
| --- | --- |
| `PAGES` | page changes: locator, fork, block, then a full image or a list of changed byte ranges; new relation lengths; visibility map changes; the flags name the first heap operation since the last record (pg_waldump and pg_walinspect show it) |
| `SMGR` | database created or dropped, tablespace created (OID, location) or dropped (relation forks start in `PAGES` records and end in `XACT` records) |
| `XACT` | commit, abort, prepare, commit/abort prepared: xid, children, time, dropped relations, catalog changes |
| `CATALOG` | non-transactional catalog changes (`CatalogTupleUpdateInplace`) |
| `COUNTERS` | next XID, OID, multixact and its members, catalog tuple id; the oldest XIDs and MultiXact that are still known |
| `CHECKPOINT` | redo LSN and counters |
| `NOOP` | `pg_switch_wal()` (fills the segment), restore points |
| `STANDBY` | what a standby needs besides the page changes: running transactions (and, for the logical decoder, the next XID and those that changed the catalogs), exclusive relation locks, rows that go (queries and, for rows of catalogs, logical slots may need them) |
| `LOGICAL` | with `wal_level = logical`: the rows changed, truncations, messages, relation descriptions, and the replication origins with their progress; crash recovery only uses the origins |

A logical decoder that is consistent writes its snapshot state to `pg_logical/snapshots/X-X.snap` at every running-
transactions record (`replication/logical/snapbuild.loup`); a checkpoint removes the files that no slot needs.

A standby decodes too: it reads what was replayed, a new slot waits for a running-transactions record of the primary
(`findStandbyStartpoint` in `replication/logical/logical.loup`), and a slot ends (`rows_removed`) when the primary's
VACUUM or page pruning removes rows of catalogs, or of `user_catalog_table`s, that it needs, as those are kept only
for the slots' `catalog_xmin` (`OldestNonRemovableXid(..., catalogs = true)`).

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
afterwards in a transaction of the server's own (`storage/file/reinit.loup`). Before the replay,
`storage/file/reinit_forks.loup` does ResetUnloggedRelations' part for the files: the other forks of a relation that has
an init fork go, and its main fork is there again, empty.

## Files and tablespaces

A relation's files exist from its creation on, as upstream's do, though empty until the next checkpoint writes the
pages. An unlogged relation also has an `_init` fork. It is always empty here (upstream's holds an index's
metapage), and marks the relation for the reset above and for base backups, which leave the other forks out.

`commands/tablespace_dirs.loup` keeps `pg_tblspc`: the symbolic links, the `PG_19_<catalog version>` directories in
the locations, and in-place tablespaces. A base backup of a server with tablespaces sends each as its own archive and
a `tablespace_map`; recovery from a backup makes the links from that file. A server without a data directory (`-D`)
only remembers the locations.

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
| `access/transam/xlogarchive.loup`, `timeline.loup`, `postmaster/pgarch.loup` | status files, restoring, timeline histories; the archiver |
| `common/controldata_utils.loup` | `pg_control`, in upstream's layout: upstream's `pg_ctl` and `pg_controldata` read it |
| `access/transam/xlogrecovery.loup`, `postmaster/startup.loup` | recovery targets, `backup_label`; the settings that ask for them |
| `access/transam/xlogbackup.loup` | what a running backup covers, its label and history file |
| `utils/init/datadir.loup`, `postmaster/postmaster.loup` | the directory, `postmaster.pid`, signals, shutdown |

Tests: `tests/unit/wal/` (crashes at every fsync on the in-memory store), `tests/unit/utils/guc_reload_test.lpscr`.

## Archiving

`archive_mode` on: a finished segment gets `pg_wal/archive_status/<name>.ready`; checkpoints keep it until it is
`.done`. The archiver (`postmaster/pgarch.loup`) has no process of its own: the postmaster's loop calls `tick()`, which
starts `archive_command` in a child process (`port/shell_sys.loup`) and looks at it again in the next round. Three
tries a second apart, then a minute's pause, as upstream. A shutdown switches to a new segment first and waits for the
archiver. `archive_timeout` switches segments when something was written since the last switch.

## Online backups

`pg_backup_start` switches the segment, runs a checkpoint and remembers its LSN for the session; `pg_backup_stop`
writes a BACKUP_END record, switches the segment, writes the history file and returns the `backup_label` text. While a
backup runs, checkpoints keep all `pg_catalog` files, because the copy may contain any of them and its recovery starts
at the label's checkpoint, not at the one in the copied `pg_control`. The backup's own start checkpoint still removes
the older ones, which it never needs.

## Archive recovery

`recovery.signal` asks for it. `StartupRecovery` takes the starting checkpoint from `backup_label` if there is one, reads
each segment from the newest timeline of the target's history that has it (the archive first, then `pg_wal`), and
stops at the `recovery_target_*`. It then starts a new timeline in a new segment, writes its history file, runs the
end-of-recovery checkpoint and only then removes the signal files. An interrupted recovery starts again from
`pg_control`, which has the backup's start LSN until its BACKUP_END record was replayed.

With `hot_standby` on, `recovery_target_action = pause` waits at the target for `pg_wal_replay_resume()` or a promotion;
without it the server shuts down there, as upstream does.

## Standby servers and replication

`standby.signal` makes the replay go on for good. `postmaster/standby_tasks.loup` runs it as a task beside the sessions,
one record at a time (`RecoveryRun.step`), and lets read-only sessions in once the state is consistent.

- Where WAL comes from: `access/transam/standby_source.loup` changes between the archive, `pg_wal` and the primary
  (`replication/walreceiver.loup`), as upstream's WaitForWALToBecomeAvailable does.
- Sessions that stand in the way of the replay: `storage/ipc/standby.loup`. The replay never blocks; it asks again. The
  primary's exclusive locks are held on the standby as well. Queries are not cancelled for removed rows of system
  catalogs, because the catalogs are not pages here (specs/catalog-store.md).
- Replication slots, physical and logical, are `replication/slot.loup`; `replication/logical/slotsync.loup` keeps the
  primary's failover slots on a standby. A synchronized slot takes the primary's positions as they are: the WAL describes
  the relations itself, so no decoding is needed to get there.
- A logical decoder reads the catalogs as of the change that it decodes from the committed catalog versions
  (`historicCatalogs`). These are in memory: after a restart decoding starts with the current ones.
- Primary and standby must both be this server, as the WAL format is ours. Logical replication works with a real
  PostgreSQL on either side.

## Files that nothing reads

`pg_subtrans` (written at checkpoints) and `pg_snapshots` (exported snapshots) have upstream's names and contents for
those who look; the server itself works from memory.

## Not done

A walwriter, `wal_compression`, reading the WAL ahead of the replay (`recovery_prefetch`); the sizes `pg_relation_size`
gives for system catalogs restart from initdb's; temporary relations of sessions cut off by a shutdown keep their
catalog rows.

## WAL summaries (E06.6)

With `summarize_wal` on, `postmaster/walsummarizer.loup` reads the WAL from the postmaster's loop, as it becomes
durable, and at every checkpoint record writes `pg_wal/summaries/TLI START END.summary` for the WAL since the one before.
The files are upstream's, byte for byte (`common/blkreftable.loup`): upstream's `pg_walsummary` reads ours and ours
reads upstream's. A fork's limit block comes from the "created or made shorter" bit of a PAGES record, from the
relations a transaction's end removes, and from CREATE and DROP DATABASE. WAL that is not summarized yet is kept, and
`wal_summary_keep_time` removes old files.

Differences: without an earlier summary the summarizer starts at the last checkpoint, not at the oldest segment; after
a switch to a new timeline the end of the old one is not summarized; `pg_get_wal_summarizer_state()` gives the
server's own pid. System catalogs do not appear, because their changes are not page changes here. Incremental
backups (`BASE_BACKUP INCREMENTAL`) use the summaries.

## Page checksums
A page's `pd_checksum` is upstream's `pg_checksum_page` of the page and its block number. Only `md.loup` knows it: it is
computed when a checkpoint writes the page and checked when the page is read. The page in memory keeps the checksum it
was read with, so the WAL's page differences never contain a new one. Recovery does not read a page it has a full image
of (`ZeroBuffer`), because a crash may have left it half written.

## pg_resetwal
The state of a checkpoint is in `pg_catalog/state-<redo>`, so besides upstream's work the tool writes that file again
under the new checkpoint's name, with the new counters. Without `pg_control` it takes the newest state file; the next
XID, OID and MultiXact come from there unless options give them. A next MultiXact far from the old ones (`-m`) drops
them all.
