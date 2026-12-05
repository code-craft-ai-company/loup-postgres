<a id="logicaldecoding-catalogs"></a>

# System Catalogs Related to Logical Decoding

The [`pg_replication_slots`](../../internals/views/view-pg-replication-slots.md) view and the [ `pg_stat_replication`](../../admin/monitoring/monitoring-stats.md#monitoring-pg-stat-replication-view) view provide information about the current state of replication slots and streaming replication connections respectively. These views apply to both physical and logical replication. The [ `pg_stat_replication_slots`](../../admin/monitoring/monitoring-stats.md#monitoring-pg-stat-replication-slots-view) view provides statistics information about the logical replication slots.
