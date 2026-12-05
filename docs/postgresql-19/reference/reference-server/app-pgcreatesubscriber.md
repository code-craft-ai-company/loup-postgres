<a id="app-pgcreatesubscriber"></a>

# pg_createsubscriber

pg_createsubscriber — convert a physical replica into a new logical replica

## Synopsis

    pg_createsubscriber [ option ]... { -d | --database } dbname { -D | --pgdata } datadir { -P | --publisher-server } connstr

## Description

pg_createsubscriber creates a new logical replica from a physical standby server. All tables in the specified database are included in the [logical replication](../../admin/logical-replication/README.md) setup. A pair of publication and subscription objects are created for each database. It must be run at the target server.

After a successful run, the state of the target server is analogous to a fresh logical replication setup. The main difference between the logical replication setup and pg_createsubscriber is how the data synchronization is done. pg_createsubscriber does not copy the initial table data. It does only the synchronization phase, which ensures each table is brought up to a synchronized state.

pg_createsubscriber targets large database systems because in logical replication setup, most of the time is spent doing the initial data copy. Furthermore, a side effect of this long time spent synchronizing data is usually a large amount of changes to be applied (that were produced during the initial data copy), which increases even more the time when the logical replica will be available. For smaller databases, it is recommended to set up logical replication with initial data synchronization. For details, see the `CREATE SUBSCRIPTION` [ `copy_data`](../sql-commands/sql-createsubscription.md#sql-createsubscription-params-with-copy-data) option.

## Options

pg_createsubscriber accepts the following command-line arguments:

- **`-a`; `--all`**

  Create one subscription per database on the target server. Exceptions are template databases and databases that don't allow connections. To discover the list of all databases, connect to the source server using the database name specified in the `--publisher-server` connection string, or if not specified, the `postgres` database will be used, or if that does not exist, `template1` will be used. Automatically generated names for subscriptions, publications, and replication slots are used when this option is specified. This option cannot be used along with `--database`, `--publication`, `--replication-slot`, or `--subscription`.

- **`-d dbname`; `--database=dbname`**

  The name of the database in which to create a subscription. Multiple databases can be selected by writing multiple `-d` switches. This option cannot be used together with `-a`. If `-d` option is not provided, the database name will be obtained from `-P` option. If the database name is not specified in either the `-d` option, or the `-P` option, and `-a` option is not specified, an error will be reported.

- **`-D datadir`; `--pgdata=datadir`**

  The target directory that contains a cluster directory from a physical replica.

- **`-l directory`; `--logdir=directory`**

  Specify the name of the log directory. A new directory is created with this name if it does not exist. A subdirectory with a timestamp indicating the time at which pg_createsubscriber was run will be created. The following two log files will be created in the subdirectory.

  - `pg_createsubscriber_server.log` which captures logs related to stopping and starting the standby server,

  - `pg_createsubscriber_internal.log` which captures internal diagnostic output (validations, checks, etc.)

  By default, the `umask` is set to 077 so that the log files are only readable by the user running the command. However, if the target data directory is configured to allow group-read access, pg_createsubscriber will adjust the log file permissions to match. This ensures that the log file security remains consistent with the database cluster itself.

- **`-n`; `--dry-run`**

  Do everything except actually modifying the target directory.

- **`-p port`; `--subscriber-port=port`**

  The port number on which the target server is listening for connections. Defaults to running the target server on port 50432 to avoid unintended client connections.

- **`-P connstr`; `--publisher-server=connstr`**

  The connection string to the publisher. For details see [Connection Strings](../../client-interfaces/libpq/libpq-connect.md#libpq-connstring).

- **`-s dir`; `--socketdir=dir`**

  The directory to use for postmaster sockets on target server. The default is current directory.

- **`-t seconds`; `--recovery-timeout=seconds`**

  The maximum number of seconds to wait for recovery to end. Setting to 0 disables. The default is 0.

- **`-T`; `--enable-two-phase`**

  Enables [`two_phase`](../sql-commands/sql-createsubscription.md#sql-createsubscription-params-with-two-phase) commit for the subscription. When multiple databases are specified, this option applies uniformly to all subscriptions created on those databases. The default is `false`.

- **`-U username`; `--subscriber-username=username`**

  The user name to connect as on target server. Defaults to the current operating system user name.

- **`-v`; `--verbose`**

  Enables verbose mode. This will cause pg_createsubscriber to output progress messages and detailed information about each step to standard error. Repeating the option causes additional debug-level messages to appear on standard error.

- **`--clean=objtype`**

  Drop all objects of the specified type from specified databases on the target server.

  - `publications`: The `FOR ALL TABLES` publications established for this subscriber are always dropped; specifying this object type causes all other publications replicated from the source server to be dropped as well.

  The objects selected to be dropped are individually logged, including during a `--dry-run`. There is no opportunity to affect or stop the dropping of the selected objects, so consider taking a backup of them using pg_dump.

- **`--config-file=filename`**

  Use the specified main server configuration file for the target data directory. pg_createsubscriber internally uses the pg_ctl command to start and stop the target server. It allows you to specify the actual `postgresql.conf` configuration file if it is stored outside the data directory.

- **`--publication=name`**

  The publication name to set up the logical replication. Multiple publications can be specified by writing multiple `--publication` switches. The number of publication names must match the number of specified databases, otherwise an error is reported. The order of the multiple publication name switches must match the order of database switches. If this option is not specified, a generated name is assigned to the publication name. This option cannot be used together with `--all`.

  If a specified publication already exists on the publisher, it is reused. It is useful to partially replicate the database if the specified publication includes a list of tables. If the publication does not exist, it is automatically created with `FOR ALL TABLES`. Use `--dry-run` option to preview which publications will be reused and which will be created.

- **`--replication-slot=name`**

  The replication slot name to set up the logical replication. Multiple replication slots can be specified by writing multiple `--replication-slot` switches. The number of replication slot names must match the number of specified databases, otherwise an error is reported. The order of the multiple replication slot name switches must match the order of database switches. If this option is not specified, the subscription name is assigned to the replication slot name. This option cannot be used together with `--all`.

- **`--subscription=name`**

  The subscription name to set up the logical replication. Multiple subscriptions can be specified by writing multiple `--subscription` switches. The number of subscription names must match the number of specified databases, otherwise an error is reported. The order of the multiple subscription name switches must match the order of database switches. If this option is not specified, a generated name is assigned to the subscription name. This option cannot be used together with `--all`.

- **`-V`; `--version`**

  Print the pg_createsubscriber version and exit.

- **`-?`; `--help`**

  Show help about pg_createsubscriber command line arguments, and exit.

## Notes

### Prerequisites

There are some prerequisites for pg_createsubscriber to convert the target server into a logical replica. If these are not met, an error will be reported. The source and target servers must have the same major version as the pg_createsubscriber. The given target data directory must have the same system identifier as the source data directory. The given database user for the target data directory must have privileges for creating [subscriptions](../sql-commands/sql-createsubscription.md) and using [`pg_replication_origin_advance()`](../../sql/functions/functions-admin.md#pg-replication-origin-advance).

The target server must be used as a physical standby. The target server must have [max_active_replication_origins](../../admin/runtime-config/runtime-config-replication.md#guc-max-active-replication-origins) and [max_logical_replication_workers](../../admin/runtime-config/runtime-config-replication.md#guc-max-logical-replication-workers) configured to a value greater than or equal to the number of specified databases. The target server must have [max_worker_processes](../../admin/runtime-config/runtime-config-resource.md#guc-max-worker-processes) configured to a value greater than the number of specified databases. The target server must accept local connections. If you are planning to use the `--enable-two-phase` switch then you will also need to set the [max_prepared_transactions](../../admin/runtime-config/runtime-config-resource.md#guc-max-prepared-transactions) appropriately.

The source server must accept connections from the target server. The source server must not be in recovery. The source server must have [wal_level](../../admin/runtime-config/runtime-config-wal.md#guc-wal-level) as `replica` or `logical`. The source server must have [max_replication_slots](../../admin/runtime-config/runtime-config-replication.md#guc-max-replication-slots) configured to a value greater than or equal to the number of specified databases plus existing replication slots. The source server must have [max_wal_senders](../../admin/runtime-config/runtime-config-replication.md#guc-max-wal-senders) configured to a value greater than or equal to the number of specified databases and existing WAL sender processes.

### Warnings

If pg_createsubscriber fails after the target server was promoted, then the data directory is likely not in a state that can be recovered. In such case, creating a new standby server is recommended.

pg_createsubscriber usually starts the target server with different connection settings during transformation. Hence, connections to the target server should fail.

Since DDL commands are not replicated by logical replication, avoid executing DDL commands that change the database schema while running pg_createsubscriber. If the target server has already been converted to logical replica, the DDL commands might not be replicated, which might cause an error.

If pg_createsubscriber fails while processing, objects (publications, replication slots) created on the source server are removed. The removal might fail if the target server cannot connect to the source server. In such a case, a warning message will inform the objects left. If the target server is running, it will be stopped.

If the replication is using [primary_slot_name](../../admin/runtime-config/runtime-config-replication.md#guc-primary-slot-name), it will be removed from the source server after the logical replication setup.

If the target server is a synchronous replica, transaction commits on the primary might wait for replication while running pg_createsubscriber.

Unless the `--enable-two-phase` switch is specified, pg_createsubscriber sets up logical replication with two-phase commit disabled. This means that any prepared transactions will be replicated at the time of `COMMIT PREPARED`, without advance preparation. Once setup is complete, you can manually drop and re-create the subscription(s) with the [`two_phase`](../sql-commands/sql-createsubscription.md#sql-createsubscription-params-with-two-phase) option enabled.

pg_createsubscriber changes the system identifier using pg_resetwal. It would avoid situations in which the target server might use WAL files from the source server. If the target server has a standby, replication will break and a fresh standby should be created.

Replication failures can occur if required WAL files are missing. To prevent this, the source server must set [max_slot_wal_keep_size](../../admin/runtime-config/runtime-config-replication.md#guc-max-slot-wal-keep-size) to `-1` to ensure that required WAL files are not prematurely removed.

### How It Works

The basic idea is to have a replication start point from the source server and set up a logical replication to start from this point:

1.  Start the target server with the specified command-line options. If the target server is already running, pg_createsubscriber will terminate with an error.

2.  Check if the target server can be converted. There are also a few checks on the source server. If any of the prerequisites are not met, pg_createsubscriber will terminate with an error.

3.  Create a publication and replication slot for each specified database on the source server. Each publication is created using [`FOR ALL TABLES`](../sql-commands/sql-createpublication.md#sql-createpublication-params-for-all-tables). If the `--publication` option is not specified, the publication has the following name pattern: “`pg_createsubscriber_%u_%x`” (parameter: database `oid`, random `int`). If the `--replication-slot` option is not specified, the replication slot has the following name pattern: “`pg_createsubscriber_%u_%x`” (parameters: database `oid`, random `int`). These replication slots will be used by the subscriptions in a future step. The last replication slot LSN is used as a stopping point in the [recovery_target_lsn](../../admin/runtime-config/runtime-config-wal.md#guc-recovery-target-lsn) parameter and by the subscriptions as a replication start point. It guarantees that no transaction will be lost.

4.  Write recovery parameters into the separate configuration file `pg_createsubscriber.conf` that is included from `postgresql.auto.conf` using `include_if_exists` in the target data directory, then restart the target server. It specifies an LSN ([recovery_target_lsn](../../admin/runtime-config/runtime-config-wal.md#guc-recovery-target-lsn)) of the write-ahead log location up to which recovery will proceed. It also specifies `promote` as the action that the server should take once the recovery target is reached. Additional [recovery parameters](../../admin/runtime-config/runtime-config-wal.md#runtime-config-wal-recovery-target) are added to avoid unexpected behavior during the recovery process such as end of the recovery as soon as a consistent state is reached (WAL should be applied until the replication start location) and multiple recovery targets that can cause a failure. This step finishes once the server ends standby mode and is accepting read-write transactions. If `--recovery-timeout` option is set, pg_createsubscriber terminates if recovery does not end until the given number of seconds. Upon completion, the included configuration file is renamed to `pg_createsubscriber.conf.disabled` so as it is no longer loaded on subsequent restarts.

5.  Create a subscription for each specified database on the target server. If the `--subscription` option is not specified, the subscription has the following name pattern: “`pg_createsubscriber_%u_%x`” (parameters: database `oid`, random `int`). It does not copy existing data from the source server. It does not create a replication slot. Instead, it uses the replication slot that was created in a previous step. The subscription is created but it is not enabled yet. The reason is the replication progress must be set to the replication start point before starting the replication.

6.  Drop publications on the target server that were replicated because they were created before the replication start location. It has no use on the subscriber.

7.  Set the replication progress to the replication start point for each subscription. When the target server starts the recovery process, it catches up to the replication start point. This is the exact LSN to be used as a initial replication location for each subscription. The replication origin name is obtained since the subscription was created. The replication origin name and the replication start point are used in [`pg_replication_origin_advance()`](../../sql/functions/functions-admin.md#pg-replication-origin-advance) to set up the initial replication location.

8.  Enable the subscription for each specified database on the target server. The subscription starts applying transactions from the replication start point.

9.  If the standby server was using [primary_slot_name](../../admin/runtime-config/runtime-config-replication.md#guc-primary-slot-name), it has no use from now on so drop it.

10. If the standby server contains [failover replication slots](../../server-programming/logicaldecoding/logicaldecoding-explanation.md#logicaldecoding-replication-slots-synchronization), they cannot be synchronized anymore, so drop them.

11. Update the system identifier on the target server. The [pg_resetwal](app-pgresetwal.md) is run to modify the system identifier. The target server is stopped as a `pg_resetwal` requirement.

## Examples

To create a logical replica for databases `hr` and `finance` from a physical replica at `foo`:

    $ pg_createsubscriber -D /usr/local/pgsql/data -P "host=foo" -d hr -d finance

## See Also

pg_basebackup
