# Storage and transactions in memory (E04 / E05, first slices)

Tables work end to end over the wire: CREATE TABLE, INSERT / UPDATE / DELETE, COPY, and SELECT through the
heap access method. Transaction IDs, CLOG, snapshots and MVCC visibility follow upstream. Everything is held in
memory behind one seam, the storage manager (smgr). No data file and no WAL record is written, and no on-disk
format has been chosen: persistence waits for the decision recorded in `status/current-work.md` (reading upstream
data directories, pg_waldump, replication with upstream).

The page and tuple layout is upstream's, byte for byte. It decides values clients can see: ctids, the order of a
sequential scan, which update is HOT, `relpages` and so plan costs, and `pageinspect` output.

| Piece | File | Upstream |
|---|---|---|
| smgr: the storage seam, in-memory implementation | `source/backend/storage/smgr/smgr.loup` | `storage/smgr/smgr.c`, `md.c` |
| Page layout, line pointers, PageAddItem, PageRepairFragmentation, free space | `source/backend/storage/page/bufpage.loup` | `storage/page/bufpage.c`, `itemid.h`, `bufpage.h` |
| Buffer manager (pins, extension), free space map | `source/backend/storage/buffer/bufmgr.loup` | `storage/buffer/bufmgr.c`, `storage/freespace/freespace.c`, `fsmpage.c` |
| Heap tuple forming / deforming, null bitmap, alignment, short varlena headers, attcacheoff | `source/backend/access/common/heaptuple.loup` | `access/common/heaptuple.c`, `htup_details.h` |
| Insert target page, bulk insert state | `source/backend/access/heap/hio.loup` | `access/heap/hio.c` |
| heap_insert / heap_update (HOT) / heap_delete / scans / heap_fetch | `source/backend/access/heap/heapam.loup` | `access/heap/heapam.c`, `heapam_handler.c` |
| Visibility (MVCC, Update, Self, Dirty, Any, Vacuum) and hint bits | `source/backend/access/heap/heapam_visibility.loup` | `access/heap/heapam_visibility.c` |
| On-access pruning | `source/backend/access/heap/pruneheap.loup` | `access/heap/pruneheap.c` |
| Table AM dispatch (catalog store or heap) | `source/backend/access/table/tableam.loup` | `access/table/tableam.c` |
| XIDs, wraparound arithmetic, CLOG, subtrans, OIDs | `source/backend/access/transam/transam.loup` | `access/transam/transam.c`, `clog.c`, `subtrans.c`, `varsup.c` |
| The limits of transaction IDs near wraparound | `source/backend/access/transam/varsup.loup` | `access/transam/varsup.c` |
| Transaction states, subtransactions, command IDs | `source/backend/access/transam/xact.loup` | `access/transam/xact.c` |
| Snapshots, process array, combo CIDs | `source/backend/utils/time/snapmgr.loup` | `utils/time/snapmgr.c`, `storage/ipc/procarray.c`, `utils/time/combocid.c` |
| Relation cache for heap relations | `source/backend/utils/cache/relcache.loup` | `utils/cache/relcache.c` |
| Transactional catalog changes (per-database catalog stores) | `source/backend/catalog/catxact.loup` | `catalog/indexing.c` + heap visibility of catalog tuples |
| Pending relation creates and deletes | `source/backend/catalog/storage.loup` | `catalog/storage.c` |
| CREATE TABLE / DROP TABLE catalog rows | `source/backend/catalog/heap.loup`, `source/backend/commands/tablecmds.loup` | `catalog/heap.c`, `toasting.c`, `commands/tablecmds.c`, `parser/parse_utilcmd.c` |
| INSERT / UPDATE / DELETE | `source/backend/executor/nodeModifyTable.loup` | `executor/nodeModifyTable.c`, `execMain.c` (ExecConstraints) |
| COPY text format | `source/backend/commands/copy.loup` | `commands/copy.c`, `copyfrom*.c`, `copyto.c` |
| CREATE / DROP DATABASE | `source/backend/commands/dbcommands.loup` | `commands/dbcommands.c` |
| Tests | `tests/unit/storage/*_test.lpscr`, `tests/unit/tcop/tables_test.lpscr`, `tests/compat/wire/tables.cases` | — |

## The seam: smgr

Everything above `smgr.loup` deals in pages. `SMgrImpl` is the interface a persistent storage manager will
implement. It is upstream's smgr API, keyed by relation file locator and fork: `create`, `exists`, `unlink`,
`zeroextend`, `extend`, `read`, `write`, `nblocks`, `truncate`, `immedsync`.

The buffer manager reads a block through `smgr().read` the first time it is needed and writes it back with
`smgr().write`. `MemSMgr` is the in-memory implementation installed today. It keeps block counts, plus the
blocks written back so that a forgotten buffer can be read again. `setStorageManager(impl)` swaps in another
implementation.

The buffer manager keeps every page of a relation in memory. There is no eviction and no shared buffer limit,
so `shared_buffers` has no effect.

A relation whose file is missing raises `could not open file`, as `mdopenfork` does (`openBlocks`, `requireFile` in
`bufmgr.loup`); system catalogs have no files.

`pg_xact`, `pg_multixact`, `pg_commit_ts`: the state itself is in the checkpoint's state file. For the programs that look
at the directories (pg_resetwal, pg_upgrade), a checkpoint keeps the segment files that upstream would have, 8 kB of
zeros each (`source/backend/access/transam/slru_files.loup`).

### What persistence needs

A persistent implementation is one new `SMgrImpl`. Nothing above smgr changes, except for these additions:

1. **Data files.** Map `(spcOid, dbOid, relNumber, backend, fork)` to files and segments, as md.c does
   (`base/<db>/<relfilenode>[_fsm|_vm][.N]`), or to any other container the format decision picks. Pages are
   already upstream's 8 KB images, with pd_lsn and pd_checksum left zero.
2. **Eviction.** A dirty-buffer write-back policy and a buffer pool limit. Pages are written by
   `MarkBufferDirty` + `FlushBuffer`, and the hooks are there: `bufmgr.loup` tracks dirty state per buffer.
3. **WAL.** Every heap change runs in one place (`heap_insert`, `heap_update`, `heap_delete`, `heap_page_prune`,
   hint bits only when checksums are on), so XLogInsert calls go there, with the page LSN set. Commit also
   needs a commit record before CLOG is marked (`Xact.CommitTransactionStorage`).
4. **CLOG and pg_xact.** `transam.loup` keeps transaction status in memory (two bits per XID, 32 per word). Persistence needs the 2-bit
   pages of `pg_xact`, written at checkpoint, and pg_subtrans for crash recovery.
5. **Catalogs.** System catalogs are not heap tables here. They live in versioned in-memory catalog stores
   (`specs/catalog-store.md`), one per database plus the shared catalogs. Persisting them means either writing
   them as heap relations (then the catalog AM would use the heap AM) or adding a catalog-store format.
6. **Control file, checkpoints, recovery.** None of these exist.
7. **pg_class.relfilenode.** It is assigned as upstream assigns it: the OID at CREATE, a new number at
   TRUNCATE or rewrite. Files can be named after it.

## Transactions

- **XIDs** are 32-bit on pages and compared modulo 2^32, as upstream does (`TransactionIdPrecedes`). The
  server keeps a 64-bit `nextFullXid`. The server starts at XID 660 (FIRST_SERVER_XID), past the XIDs a fresh initdb consumed. An XID is assigned lazily
  on a transaction's first write, parents before children.
- **Subtransactions** (SAVEPOINT, and later PL/pgSQL exception blocks) get their own XIDs. At subcommit they
  join the parent's `childXids`. At subabort, CLOG marks them aborted, and their catalog changes, pending
  storage creates and buffer pins are undone.
- **How old a transaction ID can be.** A database's `datfrozenxid` is the oldest `relfrozenxid` of its tables. When
  VACUUM moves it, the oldest one of all databases sets the limits for new XIDs (a warning 100 million before the
  wraparound, refusal 3 million before it), and everything older is forgotten: CLOG in segments of 2^20 XIDs, MultiXacts
  once there are 32768 to drop, commit timestamps. The limits are in the control file, the checkpoint's state and the
  `COUNTERS` records. VACUUM of a system catalog has nothing to freeze and only moves its row's `relfrozenxid`.
- **CLOG** keeps only pages (32768 XIDs) that hold a status; after a wraparound a page begins empty again.
- **CLOG** records committed, aborted and subcommitted states. A transaction tree commits atomically: every
  child is marked subcommitted, then all become committed.
- **Command IDs.** `CommandCounterIncrement` follows upstream: the counter advances only if the command
  ID was used. Statement snapshots carry the current command ID. A tuple inserted and then deleted or updated
  by the same transaction gets a combo CID (`combocid.c`).
- **Snapshots.** `GetSnapshotData` builds xmin / xmax / xip / subxip from the process array.
  - READ COMMITTED takes a new snapshot for each statement.
  - REPEATABLE READ and SERIALIZABLE take one for the transaction (the first statement's) and copy it with
    the current command ID.
  - SERIALIZABLE adds predicate locks and conflict checks (`storage/lmgr/predicate.loup`).
- **Visibility.** HeapTupleSatisfiesMVCC, Update, Self, Dirty, Any and Vacuum are ports of upstream's
  routines. They set the same hint bits (HEAP_XMIN_COMMITTED / INVALID, HEAP_XMAX_COMMITTED / INVALID) under
  the same conditions, so page images match pageinspect's.
- **Statements never interleave.** A statement runs to completion, and sessions only switch at protocol
  message boundaries. Pins and the current transaction are therefore per statement, not locked.
  - `Xact.activate()` makes a session current: MyProc, the pin owner, CURRENT_XACT.
  - The active snapshot stack is popped at the end of every statement.
  - A COPY FROM STDIN pops its snapshot while it waits for data, and takes it again when CopyDone arrives.
- **Locks.** Heavyweight locks, row locks and waiting follow upstream (`storage/lmgr/`, `heapam.loup`): a statement
  that must wait gives control to the other sessions until the lock is free, a timeout strikes or a deadlock is
  found. A row changed by a concurrent committed transaction is checked again (EvalPlanQual) under READ COMMITTED.

## Heap

- **Insert.** `heap_insert` follows upstream:
  - `RelationGetBufferForTuple` with the fillfactor's reserved space, the backend's target block, and the
    free space map;
  - a new page when nothing fits;
  - so ctids match upstream for the same DML sequence.
- **Update.** `heap_update` tries the same page first.
  - When the new tuple fits and no indexed column changed (`ExecIndexedColumnsUnchanged` over the table's
    indexes), the update is HOT (HEAP_HOT_UPDATED + HEAP_ONLY_TUPLE).
  - Otherwise the old tuple is marked with xmax and lock bits, and the new version goes through
    `RelationGetBufferForTuple`.
  - `pd_prune_xid` is set as upstream sets it.
- **Pruning.** On-access pruning (`heap_page_prune_opt`) runs when a scan reads a page whose `pd_prune_xid`
  is older than the removable horizon and the page is short of free space. It prunes HOT chains and
  defragments the page (PageRepairFragmentation), and it records the page's free space in the FSM as upstream
  does.
  - Index and bitmap scans prune a page when they come to it. Only scans of a table that the query does not change set the
    visibility map (`ScanState.hintReadOnly`).
  - Slots hold no pin, so pruning can move a tuple that a slot still refers to: `HeapSlotDeformer` finds it by its line
    pointer.
  - VACUUM freezes, sets the visibility map (PD_ALL_VISIBLE, relallvisible, relallfrozen) and truncates.
- **FSM.** One leaf page per relation, ported from fsmpage.c (the binary tree of category bytes, with
  `fp_next_slot`). Upper levels are only refreshed by FreeSpaceMapVacuum, as in upstream, so searches see the
  same stale values.
- **TOAST.** As upstream, with pglz (the reference is built without lz4): `access/heap/heaptoast.loup` compresses and
  moves out large values in upstream's four rounds, `access/common/toast_internals.loup` stores, fetches and deletes the
  chunks, `common/pg_lzcompress.loup` gives upstream's bytes, and `index_form_tuple` compresses index keys.
  - A value is fetched and decompressed when its column is deformed, not when it is used: the executor only sees plain
    values. An UPDATE therefore compares an out-of-line old value with the new one, and keeps the TOAST pointer when they
    are equal. `pg_column_size`, `pg_column_compression` and `pg_column_toast_chunk_id` of a plain table column read the
    stored tuple (EEOP_STORED_ATTR); after a sort or a join they describe the plain value.
  - The heap reaches the TOAST tables through an opener (`access/common/detoast.loup`), since a TOAST table is a heap.
  - During a table rewrite the old rows' values are read from the TOAST table's old storage (startToastRewrite).
- **jsonb and jsonpath** are stored as upstream's bytes (since 2026-12-29; before that as their text, which every read
  parsed again), so `pg_column_size`, page counts and compression match upstream. A data directory made before then with
  such columns cannot be read: dump it with the older build.

## Indexes

- **btree only**, over the same smgr pages as the heap (`source/backend/access/nbtree/`): the metapage,
  BTPageOpaque, high keys, posting-list deduplication, `_bt_findsplitloc`'s split choice and
  BTMaxItemSize are upstream's, so pageinspect, `relpages` and index-scan order match.
- **CREATE INDEX** (`DefineIndex` → `index_create` → `index_build`) writes pg_class, pg_attribute, pg_index
  and pg_depend as upstream and builds the index with a sort (`nbtsort.loup`, upstream's `_bt_buildadd` /
  `_bt_uppershutdown` page layout). `index_update_stats` sets relpages/reltuples (an empty index keeps
  relpages 0 and reltuples -1, as upstream's `reltuples < 0` rule gives).
- **Maintenance**: `ExecInsertIndexTuples` on INSERT/COPY and on a non-HOT UPDATE; DELETE leaves the entries
  for VACUUM. UNIQUE indexes check with `_bt_check_unique` at insert time and while building.
- **VACUUM** removes the entries of dead line pointers (`btbulkdelete`, posting lists lose the dead TIDs) and
  updates the index's pg_class row. Pages that become empty are deleted (`nbtpagedel.loup`) and, once no scan can
  still reach them, given to the FSM and reused by later splits.
- **Scans**: IndexScan, IndexOnlyScan (visibility map first, heap tuple only when the page is not
  all-visible), and bitmap scans whose bitmaps are exact TID lists (no lossy pages, so no recheck).
- **The catalog indexes** (the `DECLARE_*_INDEX` ones) are catcache keys, not stored pages: their pg_class
  rows (and those of the catalogs and their TOAST tables) carry upstream's after-initdb figures, and the
  planner reads upstream's page counts and btree heights through a size model that grows them as catalog rows
  are written (`backend/catalog/catphys.loup`, `bin/initdb/vacuum_db.loup`; status/wave12f-notes.md).
  `indisprimary` of a `DECLARE_UNIQUE_INDEX_PKEY` index is true, as initdb's
  `ALTER TABLE ... ADD PRIMARY KEY USING INDEX ...` leaves it; the matching pg_constraint row is missing
  until table constraints exist.
- Not here: expressions, partial indexes, CONCURRENTLY, REINDEX, the other access methods, and the
  PRIMARY KEY / UNIQUE table constraints (those need pg_constraint).

## Catalog changes under transactions

- Catalog DML goes through `CatalogTupleInsert / Update / Delete` (catxact.loup) into the backend's overlay.
- Every statement reads the latest committed version of its database's catalog store, plus its own overlay.
- At commit, the overlay is folded into a new published version. Changes to the shared catalogs (pg_database,
  pg_authid, ...) are applied to every database's store.
- At abort, the overlay is dropped. At subtransaction abort, the overlay as it was at the savepoint is
  restored.
- Two sessions changing the same catalog row concurrently are not detected: no tuple locks yet.

## CREATE TABLE

`heap_create_with_catalog` assigns OIDs in upstream's order:

1. relation;
2. array type;
3. row type;
4. defaults (pg_attrdef);
5. NOT NULL constraints (pg_constraint, contype n, named `<table>_<column>_not_null`);
6. TOAST table `pg_toast_<oid>` in pg_toast, when needs_toast_table says so;
7. TOAST index.

It writes:

- pg_class, with relfilenode = OID, relpages 0, reltuples -1, relfrozenxid from the statement snapshot's
  xmin, and relminmxid 1;
- pg_type rows for the row type (typtype c) and the array type;
- pg_attribute rows: the user columns, carrying `{pg_attver=<n>}` attoptions (PG19 attribute versioning; the
  number grows monotonically, where upstream's is a WAL position), then the six system columns;
- pg_depend rows, with pinned objects skipped as IsPinnedObject does.

The tests compare these rows with the reference (`tests/unit/tcop/tables_test.lpscr`).

## Not yet

- VACUUM: eager scanning, cost delays, GiST page deletion, the VERBOSE report for system catalogs. Autovacuum.
- What persistence still lacks: specs/persistence.md.

## GIN

`access/gin/ginbtree.loup` (entry tree), `gindatapage.loup` (posting trees), `gininsert.loup` (build, insertion, bulk
delete, statistics). Pages split as upstream's, so `pageinspect` shows the same blocks for the same insertions, and
`gin_index_check` walks both trees:

- Inner entry tuples hold their child's highest key; the rightmost child has no upper bound.
- A posting tree's leaf page holds compressed segments of at most 384 bytes behind its right bound; inner pages hold
  PostingItems of 10 bytes. VACUUM rewrites the segments and unlinks leaf pages that became empty; a page is used again
  when no snapshot can still reach it (the deleting XID is in `pd_prune_xid`).
- With `fastupdate` insertions go to pending list pages as upstream's (ginfast.c), and into the trees at a cleanup.
