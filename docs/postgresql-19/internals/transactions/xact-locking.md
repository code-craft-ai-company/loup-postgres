<a id="xact-locking"></a>

# Transactions and Locking

The transaction IDs of currently executing transactions are shown in [`pg_locks`](../views/view-pg-locks.md) in columns `virtualxid` and `transactionid`. Read-only transactions will have `virtualxid`s but NULL `transactionid`s, while both columns will be set in read-write transactions.

Some lock types wait on `virtualxid`, while other types wait on `transactionid`. Row-level read and write locks are recorded directly in the locked rows and can be inspected using the [pgrowlocks](../../appendixes/contrib/pgrowlocks.md) extension. Row-level read locks might also require the assignment of multixact IDs (`mxid`; see [Multixacts and Wraparound](../../admin/maintenance/routine-vacuuming.md#vacuum-for-multixact-wraparound)).
