# PostgreSQL weaknesses to fix — candidates (draft, 2026-12-05)

The goal is 100% compatibility with PostgreSQL 19.0, measured by the unchanged upstream tests. So
a "fix" is only allowed where clients and the tests cannot see it, or where it is opt-in and off by
default. Every candidate below is in one of three classes:

- **A, invisible:** change freely. Clients and tests cannot tell.
- **B, opt-in:** off by default, so the default behaviour stays byte-identical. Beware: a new GUC
  or catalog row is itself visible (`pg_settings`, `\d` output), so extras go under a `loup.`
  prefix and are checked against the suites.
- **C, do not touch:** the behaviour is part of the contract.

## Class A: fix by design

| # | Weakness in PostgreSQL | What we do | Visible edges to keep identical |
| --- | --- | --- | --- |
| A1 | **Memory-safety bugs.** C buffer overruns and use-after-free are a recurring CVE source. | Loup's managed memory and bounds checks remove the class. | Error behaviour on bad input must still match (same SQLSTATE and text). |
| A2 | **Process per connection.** A full process per client (several MB each) is why PgBouncer exists; thousands of connections hurt. The community has discussed moving to threads for years. | Connections are Loup tasks over async TCP, in one server process (or a few). | `pg_backend_pid()`, `pg_stat_activity.pid`, `pg_cancel_backend`, `pg_terminate_backend`, cancel keys in BackendKeyData. |
| A3 | **No built-in connection pooling.** | Falls out of A2: idle sessions cost little. | None. |
| A4 | **One backend crash restarts everything.** When any backend dies abnormally, the postmaster assumes shared memory is corrupt, kills every session and runs crash recovery. An OOM-killed backend takes the whole cluster down with it. | Memory safety (A1) lets us contain a failing session: abort its transaction, release its locks and buffers, and keep the rest running. | The killed session's client sees the same error. |
| A5 | **Per-backend catalog caches.** Every connection rebuilds its own relcache and catcache, which makes the first queries on a new connection slow and costs memory. | Shared, versioned catalog caches across sessions (MVCC-aware invalidation). | Invalidation timing must match: DDL becomes visible exactly when PostgreSQL makes it visible. |
| A6 | **Collation drift corrupts indexes.** Upgrading glibc or ICU changes sort order, and indexes on text silently become wrong. | We implement collation ourselves, with versioned tables shipped in the server. An OS upgrade cannot change sort order; a collation-version change is detected and reported, never silent. | Sort order for each locale must match PostgreSQL 19.0's on the reference platform; `pg_collation.collversion` semantics. |
| A7 | **Temp tables churn the catalogs.** Each temp table writes rows to `pg_class`, `pg_attribute` and others, so temp-heavy workloads bloat the catalogs and need vacuuming. | Keep temp-object catalog rows in a session-local overlay that catalog scans merge in. | The owning session's catalog queries must still see the rows exactly as PostgreSQL shows them. |
| A8 | **Shared memory sized at start.** Changing `shared_buffers` and similar settings needs a restart; Linux shared-memory setup is a common ops problem. | In-process memory; the buffer pool can be resized at runtime. | `SHOW` output and the GUC's context must still report `postmaster`. |
| A9 | **Double buffering.** Pages sit in both shared_buffers and the OS page cache; direct I/O is still developer-only. | A buffer manager built for direct I/O and async I/O from the start. | None (performance only). |
| A10 | **`work_mem` is per plan node, not per query or server.** A complex query or many sessions can use many times the setting and trigger the OOM killer. | A server-wide memory budget that makes operators spill to disk before memory runs out. Plan choice still uses `work_mem` exactly as PostgreSQL does. | EXPLAIN plans unchanged. Only EXPLAIN ANALYZE runtime figures, such as hash batch counts, may differ, and the suites already filter those. |
| A11 | **Cumulative statistics are lost on a crash.** The `pg_stat_*` counters are kept only through a clean shutdown, so after a crash autovacuum works from nothing. | Not done: upstream's `src/test/recovery/t/029_stats_restart.pl` checks that the counters are gone after an immediate shutdown, and that even a statistics file put back by hand is ignored. It could only be an option that is off by default (class B). | Counters that survive a crash are visible, and that test fails. |
| A12 | **Stack depth is a C stack address.** `check_stack_depth()` compares the address of a local variable with one taken at backend start, so the limit is in bytes of C frames. (Not a weakness, but Loup has no frame-address builtin.) | `source/backend/utils/misc/stack_depth.loup`: the native server reads `rsp` with one `asm` instruction (probe installed in `main.lphc`); the base is taken per top-level statement in `statementEnv` (every recursion that can run away starts inside one); Loup's native frames are far larger than C's (a level of SQL-function recursion: about 128 kB here, about 500 bytes upstream; a plain SELECT about 150 kB from the statement's start), so the limit is `max_stack_depth` x 4 (the 100kB minimum still runs ordinary statements), capped at 7 MB, inside the 8 MB stacks (main thread `ulimit -s`, Loup threads 8 MiB; the GUC's maximum stays 7680kB). Interpreted runs (`loup test`) have no probe and never report it. A runaway recursion stops after fewer levels than upstream's (about 55 SQL-function levels at the default), with the same error. | The error (54001, "stack depth limit exceeded", the HINT with the current setting, `stack_depth.c:100`), the GUC, its default, maximum and check hook. |

## Class B: worth doing, opt-in

| # | Weakness | Proposal | Risk |
| --- | --- | --- | --- |
| B1 | **32-bit transaction IDs.** Wraparound forces anti-wraparound VACUUM and freezing, and has caused outages. 64-bit XID patches have been proposed upstream for years and not merged. | Use 64-bit XIDs internally. SQL-visible `xid` stays 32-bit (epoch-split, as `xid8` already does); freezing becomes a no-op. | The `age()` and `relfrozenxid` semantics are tested. If on-disk compatibility is required, this becomes Class C. |
| B2 | **Bloat and VACUUM tuning.** Dead tuples stay in the heap until vacuumed, which is hard to tune. | Smarter autovacuum scheduling (internal). Leave an undo-log table AM (the zheap idea) for later, as a non-default AM. | `pageinspect`, `ctid`, `pg_stat_*` counters are visible. |
| B3 | **Index write amplification on non-HOT updates.** Every index gets a new entry, the problem Uber cited in 2016. | Later, as a non-default option. | Visible through `pageinspect` and some stat outputs. |
| B4 | **No built-in high availability.** Failover needs outside tools such as Patroni with etcd. | Built-in consensus-based failover, configured outside SQL. | Must leave the replication views and functions unchanged by default. |
| B5 | **Plan instability.** No plan hints and no plan baselines: a statistics change can flip a fast plan to a slow one in production. | Opt-in plan baselines and hints (in the style of pg_hint_plan) under a `loup.` prefix. | Default planning and EXPLAIN output must stay identical. |
| B6 | **Logical replication gaps.** No DDL replication. | Opt-in DDL replication. | Default output of the publication/subscription views unchanged. |
| B7 | **Major-version upgrades** need `pg_upgrade` or dump/restore. | A versioned, self-describing on-disk format. | Depends on the on-disk decision below. |
| B8 | **Value-size limits.** 1 GB per field, and TOAST value IDs are 32-bit OIDs, which caps the number of out-of-line values per table. | Wider internal TOAST pointers. | Same as B1: only possible without on-disk compatibility. |

## Class C: do not change (part of the contract)

- **Planner choices and EXPLAIN output.** Tests pin exact plans.
- **Error codes, message text, NOTICE ordering, and the output format of every type.**
- **Catalog layout,** `information_schema`, OIDs of built-in objects, and the GUC names, defaults
  and contexts.
- **SQL quirks that tests pin.** Examples: `NULL` ordering defaults, integer division,
  `timestamp` versus `timestamptz` pitfalls, `NOT IN` with NULLs. These are behaviour, not bugs,
  for this project.

## Open decisions (maintainer)

1. **On-disk and WAL compatibility.** Must a real PostgreSQL 19.0 data directory and WAL stream be
   compatible (pg_upgrade from PostgreSQL, physical replication to or from it, `pg_basebackup`
   interchange)?
   - **No (recommended):** the regression suites do not depend on it. B1, B7, B8 and the storage
     side of A9 become possible. Moving data in or out uses logical tools (dump/restore, logical
     replication), which stay fully compatible.
   - **Yes:** the page layout, WAL records and 32-bit XIDs on disk are fixed.
2. **C extensions and embedded languages.** PostgreSQL's ecosystem lives in C extensions such as
   PostGIS, pgvector and TimescaleDB, and the upstream suites include PL/Perl, PL/Python and PL/Tcl
   (each embeds an interpreter). A Loup server cannot load PostgreSQL's C extension ABI as is.
   - **Rewrite contrib and the PLs in Loup; no C ABI (recommended first):** the vendored suites
     still pass, but third-party C extensions do not load.
   - **Also provide a C-ABI compatibility shim:** a large surface (fmgr, palloc, SPI, Datum, the
     catalog structs) that reopens the memory-safety hole A1 closes.
