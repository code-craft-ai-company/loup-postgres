<a id="views"></a>

# System Views

In addition to the system catalogs, PostgreSQL provides a number of built-in views. Some system views provide convenient access to some commonly used queries on the system catalogs. Other views provide access to internal server state.

The information schema ([The Information Schema](../../client-interfaces/information-schema/README.md)) provides an alternative set of views which overlap the functionality of the system views. Since the information schema is SQL-standard whereas the views described here are PostgreSQL-specific, it's usually better to use the information schema if it provides all the information you need.

[System Views](views-overview.md#view-table) lists the system views described here. More detailed documentation of each view follows below. There are some additional views that provide access to accumulated statistics; they are described in [Collected Statistics Views](../../admin/monitoring/monitoring-stats.md#monitoring-stats-views-table).


## Contents

- [Overview](views-overview.md)
- [pg_aios](view-pg-aios.md)
- [pg_available_extensions](view-pg-available-extensions.md)
- [pg_available_extension_versions](view-pg-available-extension-versions.md)
- [pg_backend_memory_contexts](view-pg-backend-memory-contexts.md)
- [pg_config](view-pg-config.md)
- [pg_cursors](view-pg-cursors.md)
- [pg_dsm_registry_allocations](view-pg-dsm-registry-allocations.md)
- [pg_file_settings](view-pg-file-settings.md)
- [pg_group](view-pg-group.md)
- [pg_hba_file_rules](view-pg-hba-file-rules.md)
- [pg_ident_file_mappings](view-pg-ident-file-mappings.md)
- [pg_indexes](view-pg-indexes.md)
- [pg_locks](view-pg-locks.md)
- [pg_matviews](view-pg-matviews.md)
- [pg_policies](view-pg-policies.md)
- [pg_prepared_statements](view-pg-prepared-statements.md)
- [pg_prepared_xacts](view-pg-prepared-xacts.md)
- [pg_publication_sequences](view-pg-publication-sequences.md)
- [pg_publication_tables](view-pg-publication-tables.md)
- [pg_replication_origin_status](view-pg-replication-origin-status.md)
- [pg_replication_slots](view-pg-replication-slots.md)
- [pg_roles](view-pg-roles.md)
- [pg_rules](view-pg-rules.md)
- [pg_seclabels](view-pg-seclabels.md)
- [pg_sequences](view-pg-sequences.md)
- [pg_settings](view-pg-settings.md)
- [pg_shadow](view-pg-shadow.md)
- [pg_shmem_allocations](view-pg-shmem-allocations.md)
- [pg_shmem_allocations_numa](view-pg-shmem-allocations-numa.md)
- [pg_stats](view-pg-stats.md)
- [pg_stats_ext](view-pg-stats-ext.md)
- [pg_stats_ext_exprs](view-pg-stats-ext-exprs.md)
- [pg_tables](view-pg-tables.md)
- [pg_timezone_abbrevs](view-pg-timezone-abbrevs.md)
- [pg_timezone_names](view-pg-timezone-names.md)
- [pg_user](view-pg-user.md)
- [pg_user_mappings](view-pg-user-mappings.md)
- [pg_views](view-pg-views.md)
- [pg_wait_events](view-pg-wait-events.md)
