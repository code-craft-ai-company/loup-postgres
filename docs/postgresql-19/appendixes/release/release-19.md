<a id="release-19"></a>

# Release 19

<div class="formalpara">

<div class="title">

Release date:

</div>

2026-11-19

</div>

<a id="release-19-highlights"></a>

## Overview

PostgreSQL 19 contains many new features and enhancements, including:

- New [REPACK](../../reference/sql-commands/sql-repack.md) command that reclaims disk space and reorganizes table contents, which can improve query performance. `REPACK (CONCURRENTLY)` allows repacking without blocking reads and writes to the table.

- [pg_plan_advice](../contrib/pgplanadvice.md) extension for controlling query planner decisions and [pg_stash_advice](../contrib/pgstashadvice.md) extension that applies plan advice automatically based on the query.

- Better performance in many areas, including automatic scaling of the number of I/O worker processes, quicker foreign-key checks, and further planning and execution optimizations.

- Logical replication can now be enabled without a server restart when [wal_level](../../admin/runtime-config/runtime-config-wal.md#guc-wal-level) is set to `replica`.

- Logical replication of [sequence values](../../admin/logical-replication/logical-replication-sequences.md).

- Support for “read-your-writes” consistency on standbys via the new [WAIT](../../reference/sql-commands/sql-wait.md) command.

- [Parallel autovacuum of table indexes](../../admin/runtime-config/runtime-config-vacuum.md#guc-autovacuum-max-parallel-workers) and [autovacuum prioritization](../../admin/maintenance/routine-vacuuming.md#autovacuum-priority) through a new scoring system.

The above items and other new features of PostgreSQL 19 are explained in more detail in the sections below.

<a id="release-19-migration"></a>

## Migration to Version 19

A dump/restore using [pg_dumpall](../../reference/reference-client/app-pg-dumpall.md) or use of [pg_upgrade](../../reference/reference-server/pgupgrade.md) or logical replication is required for those wishing to migrate data from any previous release. See [Upgrading a PostgreSQL Cluster](../../admin/runtime/upgrading.md) for general information on migrating to new major releases.

Version 19 contains a number of changes that may affect compatibility with previous releases. Observe the following incompatibilities:

- Add server variable [`password_expiration_warning_threshold`](../../admin/runtime-config/runtime-config-connection.md#guc-password-expiration-warning-threshold) to warn about password expiration (Gilles Darold, Nathan Bossart) [§](https://postgr.es/c/1d92e0c2c)

  The default warning period is seven days.

- Issue a warning after successful MD5 password authentication (Nathan Bossart) [§](https://postgr.es/c/bc60ee860)

  The warning can be disabled via server variable [`md5_password_warnings`](../../admin/runtime-config/runtime-config-connection.md#guc-md5-password-warnings). MD5 passwords were marked as deprecated in PostgreSQL 18.

- Remove RADIUS support (Thomas Munro) [§](https://postgr.es/c/a1643d40b)

  PostgreSQL only supported RADIUS over UDP, which is unfixably insecure.

- Force [`standard_conforming_strings`](../../admin/runtime-config/runtime-config-compatible.md#guc-standard-conforming-strings) to always be `on` in the database server (Tom Lane) [§](https://postgr.es/c/457620845)

  Dumps created using pre-PostgreSQL 19 versions of [pg_dump](../../reference/reference-client/app-pgdump.md) or [pg_dumpall](../../reference/reference-client/app-pg-dumpall.md), and using `standard_conforming_strings = off`, will not properly load into PostgreSQL 19 and later servers. Users should create dumps using PostgreSQL 19 or later versions of these applications, or use `standard_conforming_strings = on`.

  Client applications still support operations with servers having `standard_conforming_strings = off`, for compatibility with old servers. The server variable `escape_string_warning` has been removed as unnecessary.

- Disallow carriage returns and line feeds in database, role, and tablespace names (Mahendra Singh Thalor) [§](https://postgr.es/c/b380a56a3)

  [pg_upgrade](../../reference/reference-server/pgupgrade.md) will also disallow upgrading of clusters that use such names. This was changed to avoid security problems.

- Change the default index opclasses for [`inet`](../../sql/datatype/datatype-net-types.md) and [`cidr`](../../sql/datatype/datatype-net-types.md) data types from [btree_gist](../contrib/btree-gist.md) to [GiST](../../internals/indextypes/gist.md) (Tom Lane) [§](https://postgr.es/c/b3b0b4571) [§](https://postgr.es/c/b352d3d80)

  The [btree_gist](../contrib/btree-gist.md) `inet`/`cidr` opclasses are broken because they can exclude rows that should be returned. [pg_upgrade](../../reference/reference-server/pgupgrade.md) will disallow upgrading of clusters with [btree_gist](../contrib/btree-gist.md) `inet`/`cidr` indexes.

- Disallow system columns from being used in [`COPY FROM ... WHERE`](../../reference/sql-commands/sql-copy.md) (Tom Lane) [§](https://postgr.es/c/21c69dc73)

  The values of such columns were not well-defined.

- Change a [`json_array()`](../../sql/functions/functions-json.md) call which returns no rows to return an empty JSON array (Richard Guo) [§](https://postgr.es/c/8d829f5a0)

  This previously returned `NULL`.

- Cause transactions to pass their `READ ONLY` and `DEFERRABLE` status to [postgres_fdw](../contrib/postgres-fdw.md) sessions (Etsuro Fujita) [§](https://postgr.es/c/de28140de)

  This means `READ ONLY` transactions can no longer modify rows processed by [postgres_fdw](../contrib/postgres-fdw.md) sessions.

- Change default of [`max_locks_per_transaction`](../../admin/runtime-config/runtime-config-locks.md#guc-max-locks-per-transaction) from 64 to 128 (Heikki Linnakangas) [§](https://postgr.es/c/79534f906)

  Lock size allocation has changed, so effectively settings must now be doubled to match their capacity in previous releases.

- Remove server variable `io_workers` (Thomas Munro) [§](https://postgr.es/c/d1c01b79d)

  This has been replaced by four new variables; see [General Performance](#release-19-performance).

- Change [JIT](../../admin/jit/README.md) to be disabled by default (Jelte Fennema-Nio) [§](https://postgr.es/c/7f8c88c2b)

  Previously JIT was enabled by default, and activated based on optimizer costs, but this costing has been determined to be unreliable. This change requires sites that are doing many large analytical queries to manually enable JIT.

- Change [parallel vacuum](../../admin/maintenance/routine-vacuuming.md#parallel-vacuum) leaders and workers to share the cost-based vacuum delay limit (Bharath Rupireddy) [§](https://postgr.es/c/8628df889)

  Previously each worker process slept based only on the cost it incurred itself, so a parallel vacuum could consume several times the budget set by [`vacuum_cost_limit`](../../admin/runtime-config/runtime-config-vacuum.md#guc-vacuum-cost-limit). With this change, [`VACUUM`](../../reference/sql-commands/sql-vacuum.md) with parallel workers and cost-based delay enabled might run slower than in previous releases.

- Rename column `sync_error_count` to `sync_table_error_count` in system view [`pg_stat_subscription_stats`](../../admin/monitoring/monitoring-stats.md#pg-stat-subscription-stats) (Vignesh C) [§](https://postgr.es/c/3edaf29fa)

  This is necessary since sequence errors are now tracked separately.

- Rename wait event *type* `BUFFERPIN` to `BUFFER` and rename wait event `BufferPin` to `BufferCleanup` (Andres Freund) [§](https://postgr.es/c/6c5c393b7)

- Remove wait event `BufferContent` and add more precise wait events `BufferShared`, `BufferShareExclusive`, and `BufferExclusive` (Andres Freund) [§](https://postgr.es/c/fcb9c977a)

- Change index access method handlers to use a static [`IndexAmRoutines`](../../internals/indexam/README.md) structure, rather than dynamically allocated ones (Matthias van de Meent) [§](https://postgr.es/c/bc6374cd7)

- Remove optimizer hook get_relation_info_hook and add better-placed hook build_simple_rel_hook (Robert Haas) [§](https://postgr.es/c/91f33a2ae)

- Change [psql](../../reference/reference-client/app-psql.md)'s `\crosstabview` command to honor the `\pset null` setting (Chao Li) [§](https://postgr.es/c/4df5fe383)

- Change [full text search](../../sql/textsearch/README.md) and [pg_trgm](../contrib/pgtrgm.md) to use the database's locale provider for character classification when parsing text (Jeff Davis) [§](https://postgr.es/c/e113f9c102b)

  Previously, characters were classified using libc, regardless of the locale provider. In databases with a locale provider other than libc (e.g., `ICU`, `builtin`) and where the locale configured through that locale provider behaves differently from the `LC_CTYPE` setting configured for the database, particularly a LC_CTYPE of `C`, the output of some full text search and pg_trgm functions could change. When upgrading such databases using [pg_upgrade](../../reference/reference-server/pgupgrade.md), it is recommended to reindex all indexes which use full text search and pg_trgm after the upgrade, and to recompute any stored `tsvector` values.

- Change how [fuzzystrmatch](../contrib/fuzzystrmatch.md) functions handle non-ASCII characters (Peter Eisentraut, Jeff Davis) [§](https://postgr.es/c/e39ece034) [§](https://postgr.es/c/b96a9fd76f3)

  `dmetaphone()` and `dmetaphone_alt()` now upper-case their input using the database's default collation rather than always using libc, and `soundex()`, `metaphone()`, and `difference()` now treat only ASCII letters as letters. When upgrading with [pg_upgrade](../../reference/reference-server/pgupgrade.md), it is recommended to reindex any indexes that use these functions after the upgrade.

- Remove `MULE_INTERNAL` encoding (Thomas Munro) [§](https://postgr.es/c/77645d44e)

  This encoding was complex and rarely used. Databases using it will need to be dumped and restored with a different encoding.

<a id="release-19-changes"></a>

## Changes

Below you will find a detailed account of the changes between PostgreSQL 19 and the previous major release.

<a id="release-19-server"></a>

### Server

<a id="release-19-optimizer"></a>

#### Optimizer

- Allow `NOT IN` clauses to be converted to more efficient `ANTI JOIN`s when NULLs are not present (Richard Guo) [§](https://postgr.es/c/383eb21eb)

- Allow more `LEFT JOIN`s to be converted to `ANTI JOIN`s (Tender Wang, Richard Guo) [§](https://postgr.es/c/cf74558fe)

- Allow use of Memoize for `ANTI JOIN`s with unique inner sides (Richard Guo) [§](https://postgr.es/c/0da29e4cb)

- Allow some aggregate processing to be performed before joins (Richard Guo, Antonin Houska) [§](https://postgr.es/c/8e1185910) [§](https://postgr.es/c/bd94845e8) [§](https://postgr.es/c/3a08a2a8b)

  This can reduce the number of rows needed to be processed.

- Improve hash join's handling of tuples with `NULL` join keys (Tom Lane) [§](https://postgr.es/c/1811f1af9)

- Improve the planning of semijoins (Richard Guo) [§](https://postgr.es/c/24225ad9a)

- Allow Append and MergeAppend to consider explicit incremental sorts (Richard Guo) [§](https://postgr.es/c/55a780e94)

- Convert [`IS [NOT] DISTINCT FROM NULL`](../../sql/functions/functions-comparison.md#functions-comparison-pred-table) to `IS [NOT] NULL` during constant folding (Richard Guo) [§](https://postgr.es/c/f41ab5157)

  The latter form is more easily optimized.

- Simplify [`IS [NOT] DISTINCT FROM`](../../sql/functions/functions-comparison.md#functions-comparison-pred-table) to equality/inequality operators when inputs are proven non-nullable (Richard Guo) [§](https://postgr.es/c/0a3796125)

- Perform earlier constant folding of *var* `IS [NOT] NULL` in the optimizer (Richard Guo) [§](https://postgr.es/c/e2debb643)

  This allows for later optimizations.

- Simplify [`COALESCE()`](../../sql/functions/functions-conditional.md#functions-coalesce-nvl-ifnull) and `ROW(...) IS [NOT] NULL` to avoid evaluating unnecessary arguments (Richard Guo) [§](https://postgr.es/c/10c4fe074) [§](https://postgr.es/c/cb7b7ec7a)

- Simplify `IS [NOT] TRUE/FALSE/UNKNOWN` to plain boolean expressions when the input is proven non-nullable (Richard Guo) [§](https://postgr.es/c/0aaf0de7f)

- Speed up join selectivity computations for large optimizer statistics targets (Ilia Evdokimov, David Geier) [§](https://postgr.es/c/057012b20)

- Add proper optimizer statistics for functions returning boolean values (Tom Lane) [§](https://postgr.es/c/1eccb9315)

- Allow [extended statistics](../../reference/sql-commands/sql-createstatistics.md) on virtual generated columns (Yugo Nagata) [§](https://postgr.es/c/f7f4052a4)

- Allow function [`pg_restore_extended_stats()`](../../sql/functions/functions-admin.md#functions-admin-statsmod) to restore optimizer extended statistics (Corey Huinker, Michael Paquier, Chao Li) [§](https://postgr.es/c/0e80f3f88) [§](https://postgr.es/c/302879bd6) [§](https://postgr.es/c/efbebb4e8) [§](https://postgr.es/c/ba97bf9cb)

- Add function [`pg_clear_extended_stats()`](../../sql/functions/functions-admin.md#functions-admin-statsmod) to remove extended statistics (Corey Huinker, Michael Paquier) [§](https://postgr.es/c/d756fa101)

- Adjust the optimizer to consider startup costs of partial paths (Robert Haas, Tomas Vondra) [§](https://postgr.es/c/8300d3ad4)

- Allow negative values of [`pg_aggregate`](../../internals/catalogs/catalog-pg-aggregate.md).[`aggtransspace`](../../internals/catalogs/catalog-pg-aggregate.md) to indicate unbounded memory usage (Richard Guo) [§](https://postgr.es/c/185e30426)

  This information is used by the optimizer in planning memory usage.

<a id="release-19-performance"></a>

#### General Performance

- Improve performance of foreign key constraint checks (Junwang Zhao, Amit Langote, Chao Li) [§](https://postgr.es/c/2da86c1ef) [§](https://postgr.es/c/e484b0eea)

- Improve [asynchronous I/O](../../admin/runtime-config/runtime-config-resource.md#guc-io-method) read-ahead scheduling for large requests (Andres Freund) [§](https://postgr.es/c/a9ee66881) [§](https://postgr.es/c/8ca147d58) [§](https://postgr.es/c/f63ca3379)

- Allow [`io_method`](../../admin/runtime-config/runtime-config-resource.md#guc-io-method) method `worker` to automatically control needed background workers (Thomas Munro) [§](https://postgr.es/c/d1c01b79d)

  The new server variables are [`io_min_workers`](../../admin/runtime-config/runtime-config-resource.md#guc-io-min-workers), [`io_max_workers`](../../admin/runtime-config/runtime-config-resource.md#guc-io-max-workers), [`io_worker_idle_timeout`](../../admin/runtime-config/runtime-config-resource.md#guc-io-worker-idle-timeout), and [`io_worker_launch_interval`](../../admin/runtime-config/runtime-config-resource.md#guc-io-worker-launch-interval).

- Allow query table scans to mark pages as all-visible in the [visibility map](../../admin/maintenance/routine-vacuuming.md#vacuum-for-visibility-map) (Melanie Plageman) [§](https://postgr.es/c/b46e1e54d)

  Previously only [`VACUUM`](../../reference/sql-commands/sql-vacuum.md) and [`COPY ... FREEZE`](../../reference/sql-commands/sql-copy.md) could do this.

- Allow [autovacuum](../../admin/maintenance/routine-vacuuming.md#autovacuum) to use [`parallel autovacuum workers`](../../reference/sql-commands/sql-createtable.md#reloption-autovacuum-parallel-workers) (Daniil Davydov) [§](https://postgr.es/c/1ff3180ca) [§](https://postgr.es/c/2a3d2f9f6)

  The maximum number of workers is controlled by server variable [`autovacuum_max_parallel_workers`](../../admin/runtime-config/runtime-config-vacuum.md#guc-autovacuum-max-parallel-workers) and per-table storage parameter `autovacuum_parallel_workers`.

- Allow [`TID`](../../sql/datatype/datatype-oid.md) Range Scans to be parallelized (Cary Huang, David Rowley) [§](https://postgr.es/c/0ca3b1697)

- Improve [`COPY FROM`](../../reference/sql-commands/sql-copy.md) performance for text and CSV input using SIMD CPU instructions (Nazir Bilal Yavuz, Shinya Kato) [§](https://postgr.es/c/e0a3a3fd5)

- Improve [`NOTIFY`](../../reference/sql-commands/sql-notify.md) to only wake up backends that are listening to specified notifications (Joel Jacobson) [§](https://postgr.es/c/282b1cde9)

  Previously most backends were woken by [`NOTIFY`](../../reference/sql-commands/sql-notify.md).

- Change [`wal_compression`](../../admin/runtime-config/runtime-config-wal.md#guc-wal-compression) equals `on` to use the best WAL compression method available (wenhui qiu) [§](https://postgr.es/c/5838806ce)

  Previously this always used `pglz`.

- Change the default [TOAST](../../internals/storage/storage-toast.md) compression method from `pglz` to the more efficient `lz4` (Euler Taveira) [§](https://postgr.es/c/34dfca293)

  This is done by changing the default for server variable [`default_toast_compression`](../../admin/runtime-config/runtime-config-client.md#guc-default-toast-compression).

- Improve performance of internal row deformation (David Rowley) [§](https://postgr.es/c/c456e3911)

- Improve performance of repeated UTF-8 case-folding operations (Andreas Karlsson) [§](https://postgr.es/c/c4ff35f10)

- Improve performance of hash index bulk-deletion and [`GIN`](../../internals/indextypes/gin.md) index vacuuming using streaming reads (Xuneng Zhou) [§](https://postgr.es/c/bfa3c4f10) [§](https://postgr.es/c/6c228755a)

- Improve sort performance using radix sort (John Naylor) [§](https://postgr.es/c/ef3c3cf6d)

- Improve timing performance measurements (Lukas Fittl, Andres Freund, David Geier) [§](https://postgr.es/c/294520c44) [§](https://postgr.es/c/16fca4825)

  This benefits [`EXPLAIN (ANALYZE, TIMING)`](../../reference/sql-commands/sql-explain.md) and [pg_test_timing](../../reference/reference-server/pgtesttiming.md), and is controlled via server variable [`timing_clock_source`](../../admin/runtime-config/runtime-config-resource.md#guc-timing-clock-source).

- Optimize [plpgsql](../../server-programming/plpgsql/README.md) syntax `SELECT simple-expression INTO` *var* (Tom Lane) [§](https://postgr.es/c/ce8d5fe0e)

<a id="release-19-system-views"></a>

#### System Views

- Add system view [`pg_stat_lock`](../../admin/monitoring/monitoring-stats.md#pg-stat-lock-view) and function [`pg_stat_get_lock()`](../../admin/monitoring/monitoring-stats.md#monitoring-pg-stat-lock-view) to report per-lock-type statistics (Bertrand Drouvot) [§](https://postgr.es/c/4019f725f)

- Add system view [`pg_stat_recovery`](../../admin/monitoring/monitoring-stats.md#pg-stat-recovery-view) to report recovery status (Xuneng Zhou, Shinya Kato) [§](https://postgr.es/c/01d485b14) [§](https://postgr.es/c/2d4ead6f4)

- Add system view [`pg_stat_progress_repack`](../../admin/monitoring/progress-reporting.md#pg-stat-progress-repack-view) to report the progress of `REPACK`, `CLUSTER`, and `VACUUM FULL` (Álvaro Herrera) [§](https://postgr.es/c/ac58465e0)

- Add system view [`pg_stat_autovacuum_scores`](../../admin/monitoring/monitoring-stats.md#pg-stat-autovacuum-scores-view) to report per-table [autovacuum](../../admin/maintenance/routine-vacuuming.md#autovacuum) details (Sami Imseih) [§](https://postgr.es/c/87f61f0c8)

- Add vacuum initiation details to system view [`pg_stat_progress_vacuum`](../../admin/monitoring/progress-reporting.md#pg-stat-progress-vacuum-view) (Shinya Kato) [§](https://postgr.es/c/0d7895206)

  The new `started_by` column reports the initiator of the vacuum, and `mode` indicates its aggressiveness.

- Add analyze initiation details to system view [`pg_stat_progress_analyze`](../../admin/monitoring/progress-reporting.md#pg-stat-progress-analyze-view) (Shinya Kato) [§](https://postgr.es/c/ab40db385)

  The new `started_by` column reports the initiator of the analyze.

- Add system view [`pg_dsm_registry_allocations`](../../internals/views/view-pg-dsm-registry-allocations.md) to report [dynamic shared memory](../../admin/runtime-config/runtime-config-resource.md#guc-dynamic-shared-memory-type) details (Florents Tselai, Nathan Bossart) [§](https://postgr.es/c/167ed8082) [§](https://postgr.es/c/f894acb24)

- Add `mem_exceeded_count` column to system view [`pg_stat_replication_slots`](../../admin/monitoring/monitoring-stats.md#pg-stat-replication-slots-view) (Bertrand Drouvot) [§](https://postgr.es/c/d3b6183dd)

  This reports the number of times that [`logical_decoding_work_mem`](../../admin/runtime-config/runtime-config-resource.md#guc-logical-decoding-work-mem) was exceeded.

- Add slot synchronization skip information to [`pg_stat_replication_slots`](../../admin/monitoring/monitoring-stats.md#pg-stat-replication-slots-view) and [`pg_replication_slots`](../../internals/views/view-pg-replication-slots.md) (Shlok Kyal) [§](https://postgr.es/c/76b78721c) [§](https://postgr.es/c/e68b6adad) [§](https://postgr.es/c/5db6a344a)

  The new columns are `slotsync_skip_count`, `slotsync_last_skip`, and `slotsync_skip_reason`.

- Add `update_deleted` column to system view [`pg_stat_subscription_stats`](../../admin/monitoring/monitoring-stats.md#monitoring-pg-stat-subscription-stats) (Zhijie Hou) [§](https://postgr.es/c/fd5a1a0c3)

  This reports the number of rows where updates were ignored due to concurrent deletes. This requires the subscriber have `retain_dead_tuples` enabled.

- Add `sync_seq_error_count` column to system view [`pg_stat_subscription_stats`](../../admin/monitoring/monitoring-stats.md#pg-stat-subscription-stats) to report sequence synchronization errors (Vignesh C) [§](https://postgr.es/c/f6a4c498d) [§](https://postgr.es/c/3edaf29fa)

- Add `stats_reset` column to system views [`pg_stat_all_tables`](../../admin/monitoring/monitoring-stats.md#pg-stat-all-tables-view), [`pg_stat_all_indexes`](../../admin/monitoring/monitoring-stats.md#pg-stat-all-indexes-view), and [`pg_statio_all_sequences`](../../admin/monitoring/monitoring-stats.md#pg-statio-all-sequences-view) (Bertrand Drouvot, Sami Imseih, Shihao Zhong) [§](https://postgr.es/c/a5b543258)

  It also appears in the `sys` and `user` view variants.

- Add `stats_reset` column to system views [`pg_stat_user_functions`](../../admin/monitoring/monitoring-stats.md#pg-stat-user-functions-view) and [`pg_stat_database_conflicts`](../../admin/monitoring/monitoring-stats.md#pg-stat-database-conflicts-view) (Bertrand Drouvot, Shihao Zhong) [§](https://postgr.es/c/b71bae41a) [§](https://postgr.es/c/8fe315f18)

- Add `location` column to system views [`pg_available_extensions`](../../internals/views/view-pg-available-extensions.md) and [`pg_available_extension_versions`](../../internals/views/view-pg-available-extension-versions.md) to report the file system directory of extensions (Matheus Alcantara) [§](https://postgr.es/c/f3c9e341c)

- Add `backup_type` column to system view [`pg_stat_progress_basebackup`](../../admin/monitoring/progress-reporting.md#pg-stat-progress-basebackup-view) to report the type of backup (Shinya Kato) [§](https://postgr.es/c/deb674454)

  Possible values are `full` or `incremental`.

- Add `connecting` value to system view column [`pg_stat_wal_receiver`](../../admin/monitoring/monitoring-stats.md#pg-stat-wal-receiver-view).[`status`](../../admin/monitoring/monitoring-stats.md#pg-stat-wal-receiver-view) (Xuneng Zhou) [§](https://postgr.es/c/a36164e74)

- Add reporting of the bytes written to WAL for full page images (Shinya Kato) [§](https://postgr.es/c/f9a09aa29)

  This is accessible via system view [`pg_stat_wal`](../../admin/monitoring/monitoring-stats.md#pg-stat-wal-view) and function [`pg_stat_get_backend_wal()`](../../admin/monitoring/monitoring-stats.md#pg-stat-get-backend-wal).

- Add columns to system views [`pg_stats`](../../internals/views/view-pg-stats.md), [`pg_stats_ext`](../../internals/views/view-pg-stats-ext.md), and [`pg_stats_ext_exprs`](../../internals/views/view-pg-stats-ext-exprs.md) (Corey Huinker) [§](https://postgr.es/c/3b88e50d6)

  Adds table `OID` and attribute number columns to [`pg_stats`](../../internals/views/view-pg-stats.md), and table `OID` and statistics object `OID` columns to the other two.

- Add information about range type [extended statistics](../../reference/sql-commands/sql-createstatistics.md) to system view [`pg_stats_ext_exprs`](../../internals/views/view-pg-stats-ext-exprs.md) (Corey Huinker, Michael Paquier) [§](https://postgr.es/c/307447e6d)

<a id="release-19-monitoring"></a>

#### Monitoring

- Allow [`log_min_messages`](../../admin/runtime-config/runtime-config-logging.md#guc-log-min-messages) log levels to be specified by process type (Euler Taveira) [§](https://postgr.es/c/38e0190ce)

  The new format is *type*:*level*. A value without a colon controls all process types, allowing backward compatibility.

- Add server variable [`log_autoanalyze_min_duration`](../../admin/runtime-config/runtime-config-logging.md#guc-log-autoanalyze-min-duration) to log long-running analyze operations by [autovacuum](../../admin/maintenance/routine-vacuuming.md#autovacuum) operations (Shinya Kato) [§](https://postgr.es/c/dd3ae3783)

  Server variable [`log_autovacuum_min_duration`](../../admin/runtime-config/runtime-config-logging.md#guc-log-autovacuum-min-duration) now only controls logging of vacuum operations by autovacuum.

- Enable server variable [`log_lock_waits`](../../admin/runtime-config/runtime-config-logging.md#guc-log-lock-waits) by default (Laurenz Albe) [§](https://postgr.es/c/2aac62be8)

- Add server variable [`debug_print_raw_parse`](../../admin/runtime-config/runtime-config-logging.md#guc-debug-print-raw-parse) to log raw parse trees (Chao Li) [§](https://postgr.es/c/06473f5a3)

  This is also enabled when the server is started with debug level three and higher.

- Make messages coming from remote servers appear in the server logs in the same format as local server messages (Vignesh C) [§](https://postgr.es/c/112faf137)

  These include replication, [postgres_fdw](../contrib/postgres-fdw.md), and [dblink](../contrib/dblink.md) servers.

- Add reporting of WAL [full-page write](../../admin/runtime-config/runtime-config-wal.md#guc-full-page-writes) bytes to [`VACUUM`](../../reference/sql-commands/sql-vacuum.md) and [`ANALYZE`](../../reference/sql-commands/sql-analyze.md) logging (Shinya Kato) [§](https://postgr.es/c/ad25744f4)

- Add IO wait events for [`COPY FROM/TO`](../../reference/sql-commands/sql-copy.md) on a pipe, file, or program (Nikolay Samokhvalov) [§](https://postgr.es/c/e05a24c2d)

- Add wait events for [commit_delay](../../admin/runtime-config/runtime-config-wal.md#guc-commit-delay) and for WAL write and flush [LSN](../../admin/wal/wal-internals.md)s (Xuneng Zhou) [§](https://postgr.es/c/7a39f43d8) [§](https://postgr.es/c/3cb5808bd)

- Have [`pg_get_sequence_data()`](../../sql/functions/functions-sequence.md#func-pg-get-sequence-data) return the sequence page [LSN](../../admin/wal/wal-internals.md) (Vignesh C) [§](https://postgr.es/c/b93172ca5)

- Add function [`pg_get_multixact_stats()`](../../sql/functions/functions-info.md#functions-info-snapshot) to report [multixact](../../admin/maintenance/routine-vacuuming.md#vacuum-for-multixact-wraparound) activity (Naga Appani) [§](https://postgr.es/c/97b101776)

- Issue warnings when the [wraparound](../../admin/maintenance/routine-vacuuming.md#vacuum-for-wraparound) of transaction IDs or multixacts is less than 100 million away (Nathan Bossart) [§](https://postgr.es/c/48f11bfa0)

  The previous warning was 40 million. Warnings are issued to clients and in the server log.

<a id="release-19-server-config"></a>

#### Server Configuration

- Add scoring system to control the order that tables are processed by [autovacuum](../../admin/maintenance/routine-vacuuming.md#autovacuum) (Nathan Bossart) [§](https://postgr.es/c/d7965d65f)

  The new server variables are [`autovacuum_freeze_score_weight`](../../admin/runtime-config/runtime-config-vacuum.md#guc-autovacuum-freeze-score-weight), [`autovacuum_multixact_freeze_score_weight`](../../admin/runtime-config/runtime-config-vacuum.md#guc-autovacuum-multixact-freeze-score-weight), [`autovacuum_vacuum_score_weight`](../../admin/runtime-config/runtime-config-vacuum.md#guc-autovacuum-vacuum-score-weight), [`autovacuum_vacuum_insert_score_weight`](../../admin/runtime-config/runtime-config-vacuum.md#guc-autovacuum-vacuum-insert-score-weight), and [`autovacuum_analyze_score_weight`](../../admin/runtime-config/runtime-config-vacuum.md#guc-autovacuum-analyze-score-weight).

- Add server-side support for [SNI](../../admin/runtime/ssl-tcp.md#ssl-sni) (Server Name Indication) (Daniel Gustafsson, Jacob Champion) [§](https://postgr.es/c/4f433025f)

  New configuration file [`PGDATA/pg_hosts.conf`](../../admin/runtime-config/runtime-config-file-locations.md#guc-hosts-file) specifies hostname/key pairs.

- Allow OAuth validators to register custom [`pg_hba.conf`](../../admin/client-authentication/auth-pg-hba-conf.md) authentication options (Jacob Champion, Zsolt Parragi) [§](https://postgr.es/c/b977bd308)

- Allow roles [`pg_read_all_data`](../../admin/user-manag/predefined-roles.md#predefined-role-pg-read-all-data) and [`pg_write_all_data`](../../admin/user-manag/predefined-roles.md#predefined-role-pg-read-all-data) to read/write large objects (Nitin Motiani, Nathan Bossart) [§](https://postgr.es/c/d98197602)

  These roles are designed to allow non-super users to run [pg_dump](../../reference/reference-client/app-pgdump.md).

- Allow background workers to be configured to terminate before database-level operations (Aya Iwata) [§](https://postgr.es/c/f1e251be8)

  This allows database-level operations to complete more quickly since blocking background workers can now be terminated.

- Allow [server variables](../../admin/runtime-config/config-setting.md) that represent lists to be emptied by setting the value to `NULL` (Tom Lane) [§](https://postgr.es/c/ff4597acd)

- Update [GB18030 encoding](../../admin/charset/multibyte.md#multibyte-charset-supported) from version 2000 to 2022 (Chao Li, Zheng Tao) [§](https://postgr.es/c/5334620ee)

  See the commit message for compatibility details.

<a id="release-19-replication"></a>

#### [Streaming Replication and Recovery](../../admin/high-availability/warm-standby.md#streaming-replication)

- Add [`WAIT`](../../reference/sql-commands/sql-wait.md) command to allow standbys to wait for [LSN](../../admin/wal/wal-internals.md) values to be written, flushed, or replayed (Kartyshov Ivan, Alexander Korotkov, Xuneng Zhou) [§](https://postgr.es/c/447aae13b) [§](https://postgr.es/c/49a181b5d)

- Improve function [`pg_sync_replication_slots()`](../../sql/functions/functions-admin.md#pg-sync-replication-slots) to wait for replication synchronization completion (Ajin Cherian, Zhijie Hou) [§](https://postgr.es/c/0d2d4a0ec)

  Previously, certain synchronization failures would not be reported.

- Add server variable [`wal_sender_shutdown_timeout`](../../admin/runtime-config/runtime-config-replication.md#guc-wal-sender-shutdown-timeout) to limit replica synchronization waits during shutdown (Andrey Silitskiy, Hayato Kuroda) [§](https://postgr.es/c/a8f45dee9)

  By default, senders still wait forever for synchronization.

<a id="release-19-logical"></a>

#### [Logical Replication](../../admin/logical-replication/README.md)

- Allow sequence values stored in subscribers to match the publisher (Vignesh C) [§](https://postgr.es/c/f0b3573c3) [§](https://postgr.es/c/5509055d6) [§](https://postgr.es/c/55cefadde)

  This occurs during [`ALTER SUBSCRIPTION ... [ADD|SET|REFRESH|DROP] PUBLICATION`](../../reference/sql-commands/sql-altersubscription.md). Function [`pg_get_sequence_data()`](../../sql/functions/functions-sequence.md#func-pg-get-sequence-data) allows inspection of sequence synchronization.

- Allow [`CREATE`](../../reference/sql-commands/sql-createpublication.md)/[`ALTER PUBLICATION`](../../reference/sql-commands/sql-alterpublication.md) to publish all sequences (Vignesh C, Tomas Vondra) [§](https://postgr.es/c/96b378497)

  This is enabled with the `ALL SEQUENCES` clause.

- Allow [`ALTER SUBSCRIPTION`](../../reference/sql-commands/sql-altersubscription.md) on publications to synchronize the existence of sequences on subscribers to match the publisher (Vignesh C) [§](https://postgr.es/c/f0b3573c3)

  This is enabled with the `REFRESH SEQUENCES` clause.

- Allow [`CREATE`](../../reference/sql-commands/sql-createpublication.md)/[`ALTER PUBLICATION`](../../reference/sql-commands/sql-alterpublication.md) to exclude some tables (Vignesh C, Shlok Kyal) [§](https://postgr.es/c/493f8c643) [§](https://postgr.es/c/6b0550c45) [§](https://postgr.es/c/fd366065e) [§](https://postgr.es/c/5984ea868)

  This is controlled with the `EXCEPT` clause, and is useful when specifying `ALL TABLES`.

- Add [`CREATE`](../../reference/sql-commands/sql-createsubscription.md)/[`ALTER SUBSCRIPTION`](../../reference/sql-commands/sql-altersubscription.md) setting [`retain_dead_tuples`](../../reference/sql-commands/sql-createsubscription.md#sql-createsubscription-params-with-retain-dead-tuples) to retain information needed for conflict detection (Zhijie Hou) [§](https://postgr.es/c/228c37086) [§](https://postgr.es/c/0d48d393d) [§](https://postgr.es/c/a850be2fe)

  Also add setting [`max_retention_duration`](../../reference/sql-commands/sql-createsubscription.md#sql-createsubscription-params-with-max-retention-duration) to limit `retain_dead_tuples` retention.

- Allow [`CREATE SUBSCRIPTION`](../../reference/sql-commands/sql-createsubscription.md) to use [postgres_fdw](../contrib/postgres-fdw.md) foreign data wrapper connection parameters (Jeff Davis) [§](https://postgr.es/c/8185bb534)

  The connection parameters are referenced via [`CREATE SUBSCRIPTION ... SERVER`](../../reference/sql-commands/sql-createsubscription.md).

- When server variable [`wal_level`](../../admin/runtime-config/runtime-config-wal.md#guc-wal-level) is `replica`, allow automatic enablement of logical replication when needed (Masahiko Sawada) [§](https://postgr.es/c/67c20979c)

  New server variable [`effective_wal_level`](../../admin/runtime-config/runtime-config-preset.md#guc-effective-wal-level), application [pg_controldata](../../reference/reference-server/app-pgcontroldata.md), and function [`pg_control_checkpoint()`](../../sql/functions/functions-info.md#functions-pg-control-checkpoint) report the effective WAL level.

- Allow [`wal_receiver_timeout`](../../admin/runtime-config/runtime-config-replication.md#guc-wal-receiver-timeout) to be set per-subscription and user (Fujii Masao) [§](https://postgr.es/c/8a6af3ad0) [§](https://postgr.es/c/fb80f388f)

  This allows subscribers to use different [`wal_receiver_timeout`](../../admin/runtime-config/runtime-config-replication.md#guc-wal-receiver-timeout) values.

- Add optional pid parameter to [`pg_replication_origin_session_setup()`](../../sql/functions/functions-admin.md#pg-replication-origin-session-setup) to allow parallelization of SQL-level replication solutions (Doruk Yilmaz, Hayato Kuroda) [§](https://postgr.es/c/5b148706c)

<a id="release-19-query"></a>

### Query Commands

- Allow `GROUP BY` to process target list subqueries that have expressions referencing non-subquery columns (Tom Lane) [§](https://postgr.es/c/415100aa6)

  Also fix a bug in how [`GROUPING()`](../../sql/functions/functions-aggregate.md#functions-grouping-table) handles target list subquery aliases.

- Allow [window functions](../../sql/functions/functions-window.md) to ignore NULLs with the `IGNORE NULLS`/`RESPECT NULLS` clause (Oliver Ford, Tatsuo Ishii) [§](https://postgr.es/c/25a30bbd4)

  Supported window functions are `lead()`, `lag()`, `first_value()`, `last_value()`, and `nth_value()`.

- Add support for [`INSERT ... ON CONFLICT DO SELECT ... RETURNING`](../../reference/sql-commands/sql-insert.md) (Andreas Karlsson, Marko Tiikkaja, Viktor Holmberg) [§](https://postgr.es/c/88327092f)

  This allows conflicting rows to be returned, and optionally locked with `FOR UPDATE`/`SHARE`.

<a id="release-19-utility"></a>

### Utility Commands

- Add [`REPACK`](../../reference/sql-commands/sql-repack.md) command which replaces [`VACUUM FULL`](../../reference/sql-commands/sql-vacuum.md) and [`CLUSTER`](../../reference/sql-commands/sql-cluster.md) (Antonin Houska) [§](https://postgr.es/c/ac58465e0)

  The two former commands did similar things, but with confusing names, so unify them as [`REPACK`](../../reference/sql-commands/sql-repack.md). The old commands have been retained for compatibility.

- Allow [`REPACK`](../../reference/sql-commands/sql-repack.md) to rebuild tables without access-exclusive locking (Antonin Houska, Mihail Nikalayeu, Álvaro Herrera) [§](https://postgr.es/c/28d534e2a) [§](https://postgr.es/c/8fb95a8ab) [§](https://postgr.es/c/e76d8c749)

  This is enabled via the `CONCURRENTLY` option. Server variable [`max_repack_replication_slots`](../../admin/runtime-config/runtime-config-replication.md#guc-max-repack-replication-slots) was also added.

- Allow [`GRANT`](../../reference/sql-commands/sql-grant.md)/[`REVOKE`](../../reference/sql-commands/sql-revoke.md) to specify the effective role performing the privileges adjustment (Nathan Bossart, Tom Lane) [§](https://postgr.es/c/dd1398f13)

  The `GRANTED BY` clause controls this.

- Support forward references in `FOREIGN KEY` constraint clauses within [`CREATE SCHEMA`](../../reference/sql-commands/sql-createschema.md) (Jian He, Tom Lane) [§](https://postgr.es/c/404db8f9e)

- Allow [`CHECKPOINT`](../../reference/sql-commands/sql-checkpoint.md) to accept a list of options (Christoph Berg) [§](https://postgr.es/c/a4f126516) [§](https://postgr.es/c/2f698d7f4) [§](https://postgr.es/c/8d33fbacb)

  Supported options are `MODE` and `FLUSH_UNLOGGED`.

- Add `CONNECTION` clause to [`CREATE FOREIGN DATA WRAPPER`](../../reference/sql-commands/sql-createforeigndatawrapper.md) to specify a function to be called for subscription connection parameters (Jeff Davis, Noriyoshi Shinoda) [§](https://postgr.es/c/8185bb534) [§](https://postgr.es/c/90630ec42)

- Add `SUPPORT` clause to [`CREATE AGGREGATE`](../../reference/sql-commands/sql-createaggregate.md) so extensions can specify support functions to optimize aggregate calls (Tom Lane) [§](https://postgr.es/c/165aa5040)

- Add memory usage and parallelism reporting to [`VACUUM (VERBOSE)`](../../reference/sql-commands/sql-vacuum.md) and [autovacuum](../../admin/maintenance/routine-vacuuming.md#autovacuum) logs (Tatsuya Kawata, Daniil Davydov) [§](https://postgr.es/c/736f754ee) [§](https://postgr.es/c/adcdbe938)

<a id="release-19-constraints"></a>

#### [Constraints](../../sql/ddl/ddl-constraints.md)

- Allow [`ALTER TABLE ALTER CONSTRAINT ... [NOT] ENFORCED`](../../reference/sql-commands/sql-altertable.md) for `CHECK` constraints (Jian He) [§](https://postgr.es/c/342051d73)

  Previously enforcement changes were only supported for foreign key constraints.

- Allow [`ALTER TABLE ... COLUMN SET EXPRESSION`](../../reference/sql-commands/sql-altertable.md) to succeed on virtual columns with `CHECK` constraints (Jian He) [§](https://postgr.es/c/f80bedd52)

  This was previously prohibited.

<a id="release-19-copy"></a>

#### [COPY](../../reference/sql-commands/sql-copy.md)

- Allow multiple headers lines to be skipped by [`COPY FROM`](../../reference/sql-commands/sql-copy.md) (Shinya Kato, Fujii Masao) [§](https://postgr.es/c/bc2f348e8)

  Previously only a single header line could be skipped.

- Allow [`COPY FROM`](../../reference/sql-commands/sql-copy.md) to set invalid input values to `NULL` (Jian He, Kirill Reshke) [§](https://postgr.es/c/2a525cc97)

  This is done using the [`COPY`](../../reference/sql-commands/sql-copy.md) option `ON_ERROR SET_NULL`.

- Allow [`COPY TO`](../../reference/sql-commands/sql-copy.md) to output JSON format (Joe Conway, Jian He, Andrew Dunstan) [§](https://postgr.es/c/7dadd38cd) [§](https://postgr.es/c/4c0390ac5)

  JSON output can also be a single JSON array using the [`COPY`](../../reference/sql-commands/sql-copy.md) option `FORCE_ARRAY`.

- Allow [`COPY TO`](../../reference/sql-commands/sql-copy.md) to process partitioned tables (Jian He, Ajin Cherian) [§](https://postgr.es/c/4bea91f21) [§](https://postgr.es/c/266543a62)

  Previously [`COPY (SELECT ...)`](../../reference/sql-commands/sql-copy.md) had to be used to output partitioned tables. This also improves logical replication table synchronization.

<a id="release-19-explain"></a>

#### [EXPLAIN](../../reference/sql-commands/sql-explain.md)

- Add [`EXPLAIN ANALYZE`](../../reference/sql-commands/sql-explain.md) option `IO` to report asynchronous IO activity (Tomas Vondra) [§](https://postgr.es/c/681daed93) [§](https://postgr.es/c/3b1117d6e) [§](https://postgr.es/c/e157fe6f7)

- Add reporting of WAL [full-page write](../../admin/runtime-config/runtime-config-wal.md#guc-full-page-writes) bytes to [`EXPLAIN (ANALYZE, WAL)`](../../reference/sql-commands/sql-explain.md) output (Shinya Kato) [§](https://postgr.es/c/5ab0b6a24)

- Add Memoize cache and lookup estimates to [`EXPLAIN`](../../reference/sql-commands/sql-explain.md) output (Ilia Evdokimov, Lukas Fittl) [§](https://postgr.es/c/4bc62b868)

  This can show why Memoize was chosen.

<a id="release-19-datatypes"></a>

### Data Types

- Add the 64-bit unsigned data type [`oid8`](../../sql/datatype/datatype-oid.md) (Michael Paquier) [§](https://postgr.es/c/b139bd3b6)

- Add more [`jsonpath`](../../sql/datatype/datatype-json.md#datatype-jsonpath) string methods (Florents Tselai, David E. Wheeler) [§](https://postgr.es/c/bd4f879a9)

  They are [`ltrim()`](../../sql/functions/functions-json.md#functions-sqljson-path-operators), [`rtrim()`](../../sql/functions/functions-json.md#functions-sqljson-path-operators), [`btrim()`](../../sql/functions/functions-json.md#functions-sqljson-path-operators), [`lower()`](../../sql/functions/functions-json.md#functions-sqljson-path-operators), [`upper()`](../../sql/functions/functions-json.md#functions-sqljson-path-operators), [`initcap()`](../../sql/functions/functions-json.md#functions-sqljson-path-operators), [`replace()`](../../sql/functions/functions-json.md#functions-sqljson-path-operators), and [`split_part()`](../../sql/functions/functions-json.md#functions-sqljson-path-operators). These are immutable like their non-JSON string variants.

- Allow casts between [`bytea`](../../sql/datatype/datatype-binary.md) and [`uuid`](../../sql/datatype/datatype-uuid.md) data types (Dagfinn Ilmari Mannsåker, Aleksander Alekseev) [§](https://postgr.es/c/ba21f5bf8)

- Add ability to cast between database names and [`oid`](../../sql/datatype/datatype-oid.md)s using [`regdatabase`](../../sql/datatype/datatype-oid.md) (Ian Lawrence Barwick) [§](https://postgr.es/c/bd09f024a)

- Add functions [`tid_block()`](../../sql/functions/functions-tid.md) and [`tid_offset()`](../../sql/functions/functions-tid.md) to extract block numbers and offsets from [`tid`](../../sql/datatype/datatype-oid.md) values (Ayush Tiwari) [§](https://postgr.es/c/df6949ccf)

<a id="release-19-functions"></a>

### Functions

- Add [`date`](../../sql/datatype/datatype-datetime.md), [`timestamp`](../../sql/datatype/datatype-datetime.md), and [`timestamptz`](../../sql/datatype/datatype-datetime.md) versions of [`random(min, max)`](../../sql/functions/functions-math.md#functions-math-random-table) (Damien Clochard, Dean Rasheed) [§](https://postgr.es/c/faf071b55) [§](https://postgr.es/c/9c24111c4)

- Allow [`encode()`](../../sql/functions/functions-binarystring.md#functions-binarystring-conversions) and [`decode()`](../../sql/functions/functions-binarystring.md#functions-binarystring-conversions) to process data in `base64url` and `base32hex` formats (Andrey Borodin, Aleksander Alekseev, Florents Tselai) [§](https://postgr.es/c/497c1170c) [§](https://postgr.es/c/e752a2ccc) [§](https://postgr.es/c/e1d917182)

  This format retains ordering, unlike `base32`.

- Add functions to return a set of ranges resulting from range subtraction (Paul A. Jungwirth) [§](https://postgr.es/c/5eed8ce50)

  The functions are [`range_minus_multi()`](../../sql/functions/functions-range.md#range-functions-table) and [`multirange_minus_multi()`](../../sql/functions/functions-range.md#multirange-functions-table). This is useful to represent range subtraction results with gaps.

- Add function [`error_on_null()`](../../sql/functions/functions-comparison.md#functions-comparison-func-table) to return the supplied parameter, or error on `NULL` input (Joel Jacobson) [§](https://postgr.es/c/2b75c38b7)

- Allow [`IS JSON`](../../sql/functions/functions-json.md#functions-sqljson-misc) to work on domains defined over supported base types (Jian He) [§](https://postgr.es/c/3b4c2b9db)

  The supported base types are [`TEXT`](../../sql/datatype/datatype-character.md), [`JSON`](../../sql/datatype/datatype-json.md), [`JSONB`](../../sql/datatype/datatype-json.md), and [`BYTEA`](../../sql/datatype/datatype-binary.md).

- Add [full text stemmers](../../sql/textsearch/textsearch-dictionaries.md#textsearch-snowball-dictionary) for Polish and Esperanto (Tom Lane) [§](https://postgr.es/c/7dc95cc3b)

  The Dutch stemmer now uses a different algorithm, which changes the stems of many words; the previous algorithm is available via [`dutch_porter`](../../sql/textsearch/textsearch-dictionaries.md#textsearch-snowball-dictionary).

  The English, French, German, Lithuanian, Norwegian, Spanish, Swedish, and Turkish stemmers have also been updated and produce different stems for some words.

- Allow event triggers to be written using [PL/Python](../../server-programming/plpython/README.md) (Euler Taveira, Dimitri Fontaine) [§](https://postgr.es/c/53eff471c)

<a id="release-19-libpq"></a>

### [Libpq](../../client-interfaces/libpq/README.md)

- Add special libpq protocol parameters for compatibility testing (Jelte Fennema-Nio, Jacob Champion) [§](https://postgr.es/c/d8d7c5dc8)

  Otherwise known as [protocol grease](https://wiki.postgresql.org/wiki/Grease), which was active during the 19 beta period. These will no longer be sent as of the PostgreSQL 19 official release, but the parameter reservations will remain for potential use in the future.

- Add libpq connection parameter [`oauth_ca_file`](../../client-interfaces/libpq/libpq-connect.md#libpq-connect-oauth-ca-file) to specify an alternate certificate authority when communicating with OAuth providers (Jonathan Gonzalez V., Jacob Champion) [§](https://postgr.es/c/993368113)

  This can also be set via the [`PGOAUTHCAFILE`](../../client-interfaces/libpq/libpq-envars.md) environment variable. The default is to use curl's built-in certificates.

- Allow libpq environment variable [`PGOAUTHDEBUG`](../../client-interfaces/libpq/libpq-envars.md) to specify particular debug options (Zsolt Parragi, Jacob Champion) [§](https://postgr.es/c/6d00fb904)

  The `UNSAFE` option still generates all debugging output.

- Improve custom OAuth client flows (Jacob Champion) [§](https://postgr.es/c/e982331b5) [§](https://postgr.es/c/0af4d402c)

  Previously, libpq reported only a generic error message during custom flow failures, and each flow implementation was required to calculate the issuer identifier independently. Add a new authdata hook type [`PQAUTHDATA_OAUTH_BEARER_TOKEN_V2`](../../client-interfaces/libpq/libpq-oauth.md#libpq-oauth-authdata-oauth-bearer-token-v2) that precomputes the issuer ID and lets hooks provide error details.

- Add libpq function [`PQgetThreadLock()`](../../client-interfaces/libpq/libpq-threading.md) to retrieve the current locking callback (Jacob Champion) [§](https://postgr.es/c/b8d768583)

<a id="release-19-psql"></a>

### [psql](../../reference/reference-client/app-psql.md)

- Allow the search path to appear in the [psql](../../reference/reference-client/app-psql.md) prompt via [`%S`](../../reference/reference-client/app-psql.md#app-psql-prompting-S) (Florents Tselai) [§](https://postgr.es/c/b3ce55f41)

  This works when [psql](../../reference/reference-client/app-psql.md) is connected to PostgreSQL 18 or later.

- Allow the hot standby status to appear in the [psql](../../reference/reference-client/app-psql.md) prompt via [`%i`](../../reference/reference-client/app-psql.md#app-psql-prompting-i) (Jim Jones) [§](https://postgr.es/c/dddbbc253)

- Modify [psql](../../reference/reference-client/app-psql.md) backslash commands to show comments for publications, subscriptions, and extended statistics (Fujii Masao, Jim Jones) [§](https://postgr.es/c/aecc55866)

  The modified commands are [`\dRp+`](../../reference/reference-client/app-psql.md#app-psql-meta-command-drp), [`\dRs+`](../../reference/reference-client/app-psql.md#app-psql-meta-command-drs), and [`\dX+`](../../reference/reference-client/app-psql.md#app-psql-meta-command-dx-uc).

- Allow control over how booleans are displayed in [psql](../../reference/reference-client/app-psql.md) (David G. Johnston) [§](https://postgr.es/c/645cb44c5)

  The \pset variables are [`display_true`](../../reference/reference-client/app-psql.md#app-psql-meta-command-pset-display-true) and [`display_false`](../../reference/reference-client/app-psql.md#app-psql-meta-command-pset-display-false).

- Allow [psql](../../reference/reference-client/app-psql.md) to more accurately determine if the [pager](../../reference/reference-client/app-psql.md#app-psql-meta-command-pset-pager) is needed (Erik Wienhold) [§](https://postgr.es/c/27da1a796)

- Add or improve [psql](../../reference/reference-client/app-psql.md) tab completion (Yamaguchi Atsuo, Yugo Nagata, Haruna Miwa, Xuneng Zhou, Dagfinn Ilmari Mannsåker, Fujii Masao, Álvaro Herrera, Jian He, Tatsuya Kawata, Ian Lawrence Barwick, Vasuki M) [§](https://postgr.es/c/5fa7837d9) [§](https://postgr.es/c/c6a7d3bab) [§](https://postgr.es/c/81966c545) [§](https://postgr.es/c/a1f7f91be) [§](https://postgr.es/c/6d2ff1de4) [§](https://postgr.es/c/02fd47dbf) [§](https://postgr.es/c/14ee8e640) [§](https://postgr.es/c/ff0bcb248) [§](https://postgr.es/c/86c539c5a) [§](https://postgr.es/c/a604affad) [§](https://postgr.es/c/a4c10de92) [§](https://postgr.es/c/28c4b8a05) [§](https://postgr.es/c/0bf7d4ca9) [§](https://postgr.es/c/344b572e3)

<a id="release-19-server-apps"></a>

### Server Applications

- Allow [pg_dump](../../reference/reference-client/app-pgdump.md) to include restorable extended statistics (Corey Huinker) [§](https://postgr.es/c/c32fb29e9)

- Change [vacuumdb](../../reference/reference-client/app-vacuumdb.md)'s `--analyze-only` and `--analyze-in-stages` options to analyze partitioned tables when no targets are specified (Laurenz Albe, Mircea Cadariu, Chao Li) [§](https://postgr.es/c/6429e5b77) [§](https://postgr.es/c/95b6ec52e)

  Previously it skipped partitioned tables. This now matches the behavior of [`ANALYZE`](../../reference/sql-commands/sql-analyze.md).

- Allow [vacuumdb](../../reference/reference-client/app-vacuumdb.md) to report its commands without running them using option `--dry-run` (Corey Huinker) [§](https://postgr.es/c/d107176d2)

- Allow [pg_verifybackup](../../reference/reference-client/app-pgverifybackup.md) to read WAL files stored in tar archives (Amul Sul) [§](https://postgr.es/c/b3cf461b3)

  Add option `--wal-path` as an alias for the existing and deprecated `--wal-directory` option.

- Allow [pg_waldump](../../reference/reference-server/pgwaldump.md) to read WAL files stored in tar archives (Amul Sul) [§](https://postgr.es/c/b15c15139)

- Improve performance of [pg_upgrade](../../reference/reference-server/pgupgrade.md) copying large object metadata (Nathan Bossart) [§](https://postgr.es/c/3bcfcd815) [§](https://postgr.es/c/158408fef) [§](https://postgr.es/c/161a3e8b6) [§](https://postgr.es/c/b33f75361)

  Various methods are used, depending on the PostgreSQL version of the old cluster.

- Allow [pg_upgrade](../../reference/reference-server/pgupgrade.md) to process non-default tablespaces stored in the `PGDATA` directory (Nathan Bossart) [§](https://postgr.es/c/412036c22)

  Previously such tablespaces generated an error.

- Add [pgbench](../../reference/reference-client/pgbench.md) option `--continue-on-error` to continue after SQL errors (Rintaro Ikeda, Yugo Nagata, Fujii Masao) [§](https://postgr.es/c/0ab208fa5)

- Improve the usability of [pg_test_timing](../../reference/reference-server/pgtesttiming.md) (Hannu Krosing, Tom Lane) [§](https://postgr.es/c/0b096e379) [§](https://postgr.es/c/9dcc76414)

  Report nanoseconds instead of microseconds. In addition to histogram output, output a second table that reports exact timings, with an optional cutoff set by `--cutoff`.

<a id="release-19-pg-createsubscriber"></a>

#### [pg_createsubscriber](../../reference/reference-server/app-pgcreatesubscriber.md)

- Allow [pg_createsubscriber](../../reference/reference-server/app-pgcreatesubscriber.md) to ignore specified publications that already exist (Shubham Khanna) [§](https://postgr.es/c/85ddcc2f4)

  Previously this generated an error.

- Change the way [pg_createsubscriber](../../reference/reference-server/app-pgcreatesubscriber.md) stores recovery parameters (Alyona Vinter) [§](https://postgr.es/c/639352d90)

  Changes are stored in optionally-included `pg_createsubscriber.conf` rather than directly in `postgresql.auto.conf`.

- Add [pg_createsubscriber](../../reference/reference-server/app-pgcreatesubscriber.md) option `-l`/`--logdir` to redirect output to files (Gyan Sreejith, Hayato Kuroda) [§](https://postgr.es/c/6b5b7eae3)

<a id="release-19-source-code"></a>

### Source Code

- Restore support for [`AIX`](../../admin/installation/installation-platform-notes.md#installation-notes-aix) (Aditya Kamath, Srirama Kucherlapati, Peter Eisentraut) [§](https://postgr.es/c/ecae09725) [§](https://postgr.es/c/4a1b05caa)

  This uses gcc and only supports 64-bit builds.

- Change [`Solaris`](../../admin/installation/installation-platform-notes.md#installation-notes-solaris) to use unnamed POSIX semaphores (Tom Lane) [§](https://postgr.es/c/0123ce131)

  Previously it used System V semaphores.

- Require [Visual Studio 2019](../../admin/installation/installation-platform-notes.md#installation-notes-visual-studio) or later (Peter Eisentraut) [§](https://postgr.es/c/8fd9bb1d9)

- Allow [MSVC](../../admin/installation/installation-platform-notes.md#installation-notes-visual-studio) to create [PL/Python](../../server-programming/plpython/README.md) using the Python Limited API (Bryan Green) [§](https://postgr.es/c/2bc60f862)

- Allow building on AArch64 using [MSVC](../../admin/installation/installation-platform-notes.md#installation-notes-visual-studio) (Niyas Sait, Greg Burd, Dave Cramer) [§](https://postgr.es/c/a516b3f00)

- Allow execution stack backtraces on [Windows](../../admin/installation/installation-platform-notes.md#installation-notes-visual-studio) using `DbgHelp` (Bryan Green) [§](https://postgr.es/c/65707ed9a)

- Change the supported C language version to C11 (Peter Eisentraut) [§](https://postgr.es/c/f5e0186f8) [§](https://postgr.es/c/4fbe01514)

  Previously C99 was used.

- Use standard C23 and C++ attributes if available (Peter Eisentraut) [§](https://postgr.es/c/76f4b92ba)

- Use AVX2 CPU instructions for calculating [page checksums](../../admin/wal/checksums.md) (Matthew Sterrett, Andrew Kim) [§](https://postgr.es/c/5e13b0f24)

- Use ARM Crypto Extension to Compute CRC32C (John Naylor) [§](https://postgr.es/c/fbc57f2bc)

- Change [`hex_encode()`](../../sql/functions/functions-binarystring.md) and [`hex_decode()`](../../sql/functions/functions-binarystring.md) to use SIMD CPU instructions (Nathan Bossart, Chiranmoy Bhattacharya) [§](https://postgr.es/c/ec8719ccb)

- Require [Meson](../../admin/installation/install-meson.md) version 0.57.2 or later (Peter Eisentraut) [§](https://postgr.es/c/f039c2244)

- Add Meson option to build both shared and static libraries, or only shared (Peter Eisentraut) [§](https://postgr.es/c/78727dcba)

- Update [Unicode](../../admin/charset/collation.md#collation-managing-standard) data to version 17.0.0 (Peter Eisentraut) [§](https://postgr.es/c/57ee39795)

- Add hooks `planner_setup_hook`, `planner_shutdown_hook`, `joinrel_setup_hook`, and `join_path_setup_hook` (Robert Haas) [§](https://postgr.es/c/94f3ad396) [§](https://postgr.es/c/4020b370f)

- Allow extensions to replace [set-returning functions](../../server-programming/extend/xfunc-sql.md#xfunc-sql-functions-returning-set) in the `FROM` clause with SQL queries (Paul A. Jungwirth) [§](https://postgr.es/c/b140c8d7a)

- Make [multixact members](../../sql/functions/functions-info.md#functions-info-snapshot) 64-bit (Maxim Orlov) [§](https://postgr.es/c/bd8d9c9bd)

- Change function prototypes to use `uint*` instead of `bit*` typedefs (Nathan Bossart) [§](https://postgr.es/c/bab2f27ea)

- Allow OAuth validators to supply failure details (Jacob Champion) [§](https://postgr.es/c/d438a3659)

  This is done by setting the [`ValidatorModuleResult`](../../server-programming/oauth-validators/oauth-validator-callbacks.md#oauth-validator-callback-validate) structure member error_detail.

- Add simplified and improved shared memory registration function [`ShmemRequestStruct()`](../../server-programming/extend/xfunc-c.md#xfunc-shared-addin-at-startup) (Heikki Linnakangas, Ashutosh Bapat) [§](https://postgr.es/c/283e823f9)

  Functions [`ShmemInitStruct()`](../../server-programming/extend/xfunc-c.md#xfunc-shared-addin-at-startup) and [`ShmemInitHash()`](../../server-programming/extend/xfunc-c.md#xfunc-shared-addin-at-startup) remain for backward compatibility.

- Add server variable [`debug_exec_backend`](../../admin/runtime-config/runtime-config-preset.md#guc-debug-exec-backend) to report how parameters are passed to new backends (Daniel Gustafsson) [§](https://postgr.es/c/b3fe098d3)

- Add documentation section about [temporal tables](../../sql/ddl/ddl-temporal-tables.md) (Paul A. Jungwirth) [§](https://postgr.es/c/e4d8a2af0)

- Document the environment variables that control the [regression tests](../../admin/regress/regress-run.md#regress-run-path-substitution) (Michael Paquier) [§](https://postgr.es/c/02976b0a1)

- Update documented [systemd example](../../admin/runtime/server-start.md) to include a restart setting (Andrew Jackson) [§](https://postgr.es/c/b30656ce0)

<a id="release-19-modules"></a>

### Additional Modules

- Add [pg_plan_advice](../contrib/pgplanadvice.md) module to stabilize and control planner decisions (Robert Haas) [§](https://postgr.es/c/5883ff30b) [§](https://postgr.es/c/6455e55b0)

- Add extension [pg_stash_advice](../contrib/pgstashadvice.md) to allow per-query-id advice to be specified (Robert Haas, Lukas Fittl) [§](https://postgr.es/c/e8ec19aa3) [§](https://postgr.es/c/c10edb102)

- Show sizes of [`FETCH`](../../reference/sql-commands/sql-fetch.md) queries as constants in [pg_stat_statements](../contrib/pgstatstatements.md) (Sami Imseih) [§](https://postgr.es/c/bee23ea4d)

  Fetches of different sizes will now be grouped together in [pg_stat_statements](../contrib/pgstatstatements.md) output.

- Add [generic and custom plan](../../reference/sql-commands/sql-prepare.md) counts to [pg_stat_statements](../contrib/pgstatstatements.md) (Sami Imseih) [§](https://postgr.es/c/3357471cf)

- Refactor [pg_buffercache](../contrib/pgbuffercache.md) reporting of shared memory mapping (Bertrand Drouvot) [§](https://postgr.es/c/4b203d499)

  New function `pg_buffercache_os_pages()` and system view `pg_buffercache_os_pages` allow reporting of shared memory mapping; the function optionally includes NUMA details. Function `pg_buffercache_numa_pages()` remains for backward compatibility.

- Add functions to [pg_buffercache](../contrib/pgbuffercache.md) to mark buffers as dirty (Nazir Bilal Yavuz) [§](https://postgr.es/c/9ccc049df)

  The functions are `pg_buffercache_mark_dirty()`, `pg_buffercache_mark_dirty_relation()`, and `pg_buffercache_mark_dirty_all()`.

- Allow pushdown of array comparisons in [prepared statements](../../reference/sql-commands/sql-prepare.md) to [postgres_fdw](../contrib/postgres-fdw.md) foreign servers (Alexander Pyhalov) [§](https://postgr.es/c/62c3b4cd9)

- Allow the retrieval of statistics from [foreign data wrapper servers](../../reference/sql-commands/sql-createforeigndatawrapper.md) (Corey Huinker, Etsuro Fujita) [§](https://postgr.es/c/28972b6fc) [§](https://postgr.es/c/48965e146)

  This is enabled for [postgres_fdw](../contrib/postgres-fdw.md) by using the option `import_stats`. The default is for [`ANALYZE`](../../reference/sql-commands/sql-analyze.md) to retrieve rows from the remote server to locally generate statistics.

- Allow [file_fdw](../contrib/file-fdw.md) to read files or program output that uses multi-line headers (Shinya Kato) [§](https://postgr.es/c/26cb14aea)

- Add server variable `auto_explain.log_io` to add IO reporting to [auto_explain](../contrib/auto-explain.md) (Tomas Vondra) [§](https://postgr.es/c/61c36a34a)

- Allow [auto_explain](../contrib/auto-explain.md) to add extension-specific [`EXPLAIN`](../../reference/sql-commands/sql-explain.md) options via server variable `auto_explain.log_extension_options` (Robert Haas) [§](https://postgr.es/c/e972dff6c)

- Change [btree_gin](../contrib/btree-gin.md) to support all btree-supported cross-type comparisons (Tom Lane) [§](https://postgr.es/c/e2b64fcef) [§](https://postgr.es/c/fc896821c)

- Improve performance of [bloom](../contrib/bloom.md) indexes by using streaming reads (Xuneng Zhou) [§](https://postgr.es/c/4c910f3bb) [§](https://postgr.es/c/d841ca2d1)

- Improve performance of [pgstattuple](../contrib/pgstattuple.md) by using streaming reads (Xuneng Zhou) [§](https://postgr.es/c/213f0079b) [§](https://postgr.es/c/ae58189a4)

- Modify [oid2name](../contrib-prog/contrib-prog-client.md#oid2name) `--extended` to report the relation file path (David Bidoc) [§](https://postgr.es/c/3c5ec35de)

<a id="release-19-acknowledgements"></a>

## Acknowledgments

The following individuals (in alphabetical order) have contributed to this release as patch authors, committers, reviewers, testers, or reporters of issues.

Adam Lee

Adam Pickering

Adam Warland

Aditya Gollamudi

Aditya Kamath

Afrah Razzak

Aidar Imamov

Ajay Pal

Ajin Cherian

Akshay Joshi

Alberto Piai

Aleksander Alekseev

Aleksey Solovev

Alex Guo

Alex Shapalov

Alex Young

Alexander Borisov

Alexander Kjäll

Alexander Korotkov

Alexander Kozhemyakin

Alexander Kukushkin

Alexander Kuzmenkov

Alexander Kuznetsov

Alexander Lakhin

Alexander Pyhalov

Alexandra Wang

Alexandre Felipe

Alexey Makhmutov

Alexey Shishkin

Ali Akbar

Altan Birler

Álvaro Herrera

Alyona Vinter

Amit Kapila

Amit Langote

Amjad Shahzad

Amul Sul

Amy Burnett

Andreas Karlsson

Andreas Lind

Andrei Klychkov

Andrei Lepikhov

Andrei Varashen

Andres Freund

Andrew Bille

Andrew Dunstan

Andrew Gierth

Andrew Jackson

Andrew Kim

Andrew Krylosov

Andrew Watkins

Andrey Borodin

Andrey Chernyy

Andrey Rachitskiy

Andrey Rudometov

Andrey Silitskiy

Andrzej Doros

Andy Fan

Anh Khoa

Ante Kresic

Anthonin Bonnefoy

Antoine Violin

Anton Voloshin

Antonin Houska

Ants Aasma

Arne Roland

Arseniy Mukhin

Artem Gavrilov

Arthur Nascimento

Artur Zakirov

Ashutosh Bapat

Ashutosh Sharma

Atsuo Yamaguchi

Atsushi Torikoshi

Aya Iwata

Ayoub Kazar

Ayush Tiwari

Ayush Vatsa

Baji Shaik

Ben Morris

Benoit Lobréau

Bernd Helmle

Bernd Reiß

Bernice Southey

Bertrand Drouvot

Bharath Rupireddy

Bihua Wang

Bill Kim

Bing Tian

Bing’e Jin

Bob Kline

Bowen Shi

Brian Carpenter

Bruce Dang

Bruce Momjian

Bryan Fox

Bryan Green

Bykov Ivan

Cai Mengjuan

Cándido Antonio Martínez Descalzo

Cary Huang

Casey Shobe

Chaitanya Choudhary

ChangAo Chen

Changhong Fei

Chao Li

Charles Samborski

Chee Wooson

Chengpeng Yan

Chengxi Sun

Chi Zhang

Chiranmoy Bhattacharya

Chong Peng

Christian Ullrich

Christoph Berg

Christophe Pettus

Chuanwen Hu

Corey Huinker

DaeMyung Kang

Dagfinn Ilmari Mannsåker

Daisuke Higuchi

Damien Clochard

Dan Stefura

Daniel Bakker

Daniel Bauman

Daniel Farkaš

Daniel Firer

Daniel Gustafsson

Daniel Vérité

Daniel Woelfel

Daniele Varrazzo

Daniil Davydov

Dapeng Wang

Daria Shanina

Dave Cramer

David Bidoc

David Christensen

David Fetter

David G. Johnston

David Geier

David Rowley

David Steele

David Wheeler

Davin Shearer

Dean Rasheed

Dennis Björklund

Devanga Susmitha

Devrim Gündüz

Dewei Dai

Dharin Shah

Dhruv Chauhan

Dian Fay

Diego Frias

Dilip Kumar

Dimitre Radoulov

Dimitri Fontaine

Dimitrios Apostolou

Dipesh Dhameliya

Dmitriy Kuzmin

Dmitry Astapov

Dmitry Dolgov

Dmitry Fomin

Dmitry Igrishin

Dmitry Koval

Dmitry Kovalenko

Dmitry Mityugov

Dmitry Yurichev

Domenico Sgarbossa

Dominique Devienne

Donghang Lin

Doruk Yilmaz

Egor Chindyaskin

Ekaterina Sokolova

Emmanuel Sibi

Emmanuel Touzery

Eric Ridge

Erik Nordström

Erik Rijkers

Erik Wienhold

Ethan Mertz

Etsuro Fujita

Eugene Morgunov

Euler Taveira

Evan Montgomery-Recht

Evan Si

Evgeniy Gorbanev

Evgeny Voropaev

Ewan Young

Fabrice Chapuis

Fabrízio de Royes Mello

Feilong Meng

Feng Wu

Filip Janus

Florents Tselai

Florin Irion

Francesco Verardi

François Jehl

Frédéric Yhuel

Fredrik Widlert

Gabriel Gibson

Gaurav Singh

Gavin Panella

George Tarasov

Gilles Darold

Gilles Parc

Giovanni Fabris

Glauber Batista

Gleb Kashkin

Greg Burd

Greg Sabino Mullane

Gregory Smith

Grem Snoort

Grigorev Jurij

Grigory Smolkin

Guillaume Lelarge

Gunnar Morling

Guoqing Yang

Gurjeet Singh

Gyan Sreejith

Haibo Yan

Haiyang Li

Hang Ammmkilo

Hannu Krosing

Hans Buschmann

Haowu Ge

Haoyan Wang

Haruka Takatsuka

Haruna Miwa

Hayato Kuroda

Heewon Song

Heikki Linnakangas

Henrik TJ

Henson Choi

Hillai Ben Sasson

Holger Hoffstätte

Hubert Lubaczewski

Hugo Dubois

Hüseyin Demir

Ian Barwick

Ignat Remizov

Igor Stepansky

Ilia Evdokimov

Ilia Kashintsev

Ilya Cherdakov

Ilya Portnov

Ilya Staroverov

Ilyasov Ian

Imran Zaheer

Ivan Kush

Izumi Igi

Jack Bonatakis

Jacob Brazeal

Jacob Champion

Jacques Combrink

Jakob Egger

Jakub Wartak

Jan Nidzwetzki

Japin Li

Jasper Smit

Javier Maestro

Jeevan Chalke

Jeff Davis

Jeff Janes

Jehan-Guillaume de Rorthais

Jelte Fennema-Nio

Jérémie Hodnik

Jeroen Gui

Ji Xu

Jian He

Jianghua Yang

Jiao Shuntian

Jie Wang

Jihe Wang

Jim Jones

Jim Nasby

Jingtang Zhang

Jingzhou Fu

Jinhui Lai

Jinyang Liu

João Costa

Jochen Bandhauer

Joe Conway

Joel Jacobson

John Hsu

John Naylor

Jonas Boberg

Jonathan Gonzalez V.

Jonathan S. Katz

Jorge Solórzano

Josef Šimánek

Joseph Koshakow

Joshua Shanks

Julien Rouhaud

Julien Tachoires

Junwang Zhao

Junwen An

Justin Kwan

Justin Pryzby

Kamil Monicz

Karavaev Alexey

Karina Litskevich

Karthik S

Kartyshov Ivan

Ke Lan

Keisuke Kuroda

Keith Paskett

Kenny Chen

Kentaro Sato

Kevin K Biju

Kevin Oommen Anish

Kiran Kaki

Kirill Reshke

Konstantin Knizhnik

Krasiyan Andreev

Kristian Lejao

Kuan-Ting Kuo

Kunpeng Yi

Kuntal Ghosh

Kyotaro Horiguchi

Lakshmi G

Lakshmi N

Lars Kanis

Laurenz Albe

Lauri Siltanen

Lev Nikolaev

Lihui Zhang

Lori Corbani

Lu Feng

Lucas Velgus

Lucio Chiessi

Lukas Eder

Lukas Fittl

Maciek Sakrejda

Madhukar Prasad

Magnus Hagander

Mahendra Singh Thalor

Maksim Logvinenko

Maksim Melnikov

Maksim Milyutin

Man Zeng

Manni Wood

Manuel Reyes Bravo

Marco Nenciarini

Marcos Pegoraro

Marcus Gartner

Marian Muller Rebeyrol

Mario González

Mark Callaghan

Mark Dilger

Mark Frost

Mark Wong

Marko Grujic

Marko Tiikkaja

Martin Heistermann

Martin Rakhmanov

Masahiko Sawada

Masahiro Ikeda

Masao Fujii

Masashi Kamura

Matheus Alcantara

Mats Kindahl

Matt Long

Matthew Sterrett

Matthias van de Meent

Matthieu Denais

Matthijs van der Vleuten

Maxim Boguk

Maxim Orlov

Maxime Schoemans

Mehmet D. Ince

Melanie Plageman

Melih Mutlu

Meng Zhang

Merlin Moncure

Mert Alev

Michael Banck

Michael Malis

Michael Paquier

Michael Schönitzer

Mikael Gustavsson

Mikhail Gribkov

Mikhail Kot

Mikhail Litsarev

Mikhail Nikalayeu

Milosz Bieniek

Mingyang Zhen

Mircea Cadariu

Mohamed Ali

Moritz Sanft

Muhammad Taha Naveed

Mutaamba Maasha

Naga Appani

Natalya Aksman

Nathan Bossart

Nazir Bilal Yavuz

Neil Chen

Neil Conway

Niall Newman

Niccolò Fei

Nick Ivanov

Nicolas Adenis-Lamarre

Nikhil Kumar Veldanda

Nikhil Sontakke

Nikita Kalinin

Nikolay Samokhvalov

Nikolay Shaplov

Ning Sun

Ning Wu

Nisha Moond

Nishant Sharma

Nitin Jadhav

Nitin Motiani

Niyas Sait

Noah Misch

Noboru Saito

Noriyoshi Shinoda

Oleg Ivanov

Oleg Samoylov

Oleg Sibiryakov

Oleg Tkachenko

Oleg Tselebrovskiy

Oli Sennhauser

Oliver Ford

Oreo Yang

Orestis Markou

Osama Abdul Qader

Palak Chaturvedi

Palayret Jacques

Patrick Reynolds

Patrick Stählin

Paul Bunn

Paul Gerste

Paul Jungwirth

Paul Kim

Paul Ramsey

Pavel Borisov

Pavel Kohout

Pavel Kopylov

Pavel Luzanov

Pavel Seleznev

Pavel Stehule

Pavel Tyslacki

Pavlo Golub

Pedro Brantes

Peng Wang

Peter Eisentraut

Peter Geoghegen

Peter Mitteregger

Peter Smith

Pierre Ducroquet

Pierre Forstmann

Pierre Senellart

Pierrick Chovelon

Potapov Alexander

Pradeep Kumar

Przemyslaw Sztoch

Qifan Liu

Qing Zhang

Quan Zongliang

Radim Marek

Rafia Sabih

Rahila Syed

Rambabu V

Ran Benita

Ranier Vilela

Renan Davanzo

Renli Zou

Renzo Dani

Richard Guo

Richard Neill

Rick de Jager

Rintaro Ikeda

Rithvika Devisetti

Robert Haas

Robert Pang

Robert Treat

Rogers Wang

Rohit Prasad

Roman Khapov

Ronan Dunklau

Ruben Ruiz

Rui Zhao

Ruikai Peng

Runyuan He

Ruohang Feng

Rustam Allakov

Rustam Khamidullin

Ryan Bird

Ryo Kanbayashi

Ryo Matsumura

Sadhuprasad Patro

Sahitya Chandra

Sajeeb Lohani

Sami Imseih

Samuel Thibault

Sandeep Thakkar

Sandro Santilli

Sanjaya Waruna

Sarath Kumar

Satya Narlapuram

Satyanarayana Narlapuram

Sehrope Sarkuni

Semih Dogan

Sergei Glukhov

Sergei Kornilov

Sergei Patiakin

Sergey Fukanchik

Sergey Koposov

Sergey Prokhorenko

Sergey Shinderuk

Sergey Soloviev

Sergey Tatarintsev

Sergey Zhuravlev

Shengbin Zhao

Shenhao Wang

Shihao Zhong

Shinya Kato

Shinya Sugamoto

Shishir Sharma

Shixin Wang

Shiyu Qin

Shlok Kyal

Shruthi Gowda

Shubham Khanna

Shveta Malik

Siddharth Kothari

Sirisha Chamarthi

Solaimurugan V

Songjin Zhou

Sophie Alpert

Soumya S Murali

Srinath Reddy Sadipiralla

Srirama Kucherlapati

Stepan Neretin

Stephan Springl

Stéphane Schildknecht

Stephane Tachoires

Stephen Frost

Steve Baldwin

Steve Lau

Steven Niu

Stolpovskikh Danil

Sungwoo Chang

Sunil S

Surya Poondla

Suyang Zhong

Sven Klemm

Swirl Smog Dowry

Sylvie Mayer

Taiki Koshino

Takamichi Osumi

Tan Yang

Tan Zhen

Tatsuhito Kasahara

Tatsuo Ishii

Tatsuro Yamada

Tatsuya Kawata

Temuri Doghonadze

Tender Wang

Tenglong Gu

Thom Brown

Thomas Gabriel de Medeiros Silva

Thomas Kellerer

Thomas Munro

Tianchen Zhang

Tiancheng Ge

Tim Wood

Timur Magomedov

Tingchuan Sun

Tobias Bussmann

Todd Lang

Todd Liebenschutz-Jones

Tom Lane

Tomas Vondra

Tomer Fichman

Torsten Förtsch

Torsten Rupp

Tristan Partin

Tushar Ahuja

Tyler Smart

Ulisses de Mello dos Santos

Vaibhav Dalvi

Vaibhav Jain

Vaibhave Sekar

Valery Gubanov

Varik Matevosyan

Vasuki M

Victor Yegorov

Vignesh C

Vik Fearing

Viktor Holmberg

Viktor Leis

Vinod Sridharan

Vishal Prasanna

Vismay Tiwari

Vitaly Davydov

Vlad Lesin

Vladimir Tokarev

Walid Ibrahim

Wenhui Qiu

Xiangyu Liang

Xiaohui Liu

Xiaopeng Wang

Xing Guo

Xingbin She

Xingwang Xiang

Xueyu Gao

Xuneng Zhou

Xunqi Hu

Yang Zhu

Yanjie Zhao

Yanliang Lei

Yaroslav Saburov

Yaroslav Syrytsia

Yasuo Honda

Yi Ding

Yilin Zhang

Yingying Chen

Yiyang Liu

Yonghao Lee

Yonghwa Lee

Yu Wang

Yuan Li

Yuanchao Zhang

Yuanzhou Yang

Yuchen Li

Yuefei Shi

Yuelin Wang

Yugo Nagata

Yuhang Qiu

Yuhang Wu

Yura Sokolov

Yuri Zamyatin

Yuxiao Guo

Zane Duffield

Zechman, Derek S

Zengqi Gao

Zepeng Zhang

Zexin Li

Zhang Hu

Zhang Mingli

Zheng Tao

Zheng Wang

Zheng Yu

Zhenpeng Lin

Zhenwei Shang

Zhibai Song

Zhibin Wang

Zhihong Yu

Zhijie Hou

Zhiyuan Su

Zhou Digoal

Zizhen Qiao

Zizhuan Liu

Zsolt Parragi
