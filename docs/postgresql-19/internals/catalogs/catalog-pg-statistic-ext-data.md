<a id="catalog-pg-statistic-ext-data"></a>

# `pg_statistic_ext_data`

The catalog `pg_statistic_ext_data` holds data for extended planner statistics defined in [`pg_statistic_ext`](catalog-pg-statistic-ext.md). Each row in this catalog corresponds to a *statistics object* created with [`CREATE STATISTICS`](../../reference/sql-commands/sql-createstatistics.md).

Normally there is one entry, with `stxdinherit` = `false`, for each statistics object that has been analyzed. If the table has inheritance children or partitions, a second entry with `stxdinherit` = `true` is also created. This row represents the statistics object over the inheritance tree, i.e., statistics for the data you'd see with `SELECT * FROM table*`, whereas the `stxdinherit` = `false` row represents the results of `SELECT * FROM ONLY table`.

Like [`pg_statistic`](catalog-pg-statistic.md), `pg_statistic_ext_data` should not be readable by the public, since the contents might be considered sensitive. (Example: most common combinations of values in columns might be quite interesting.) [`pg_stats_ext`](../views/view-pg-stats-ext.md) is a publicly readable view on `pg_statistic_ext_data` (after joining with [`pg_statistic_ext`](catalog-pg-statistic-ext.md)) that only exposes information about tables the current user owns.

**`pg_statistic_ext_data` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>stxoid</code> <code>oid</code> (references <a href="catalog-pg-statistic-ext.md"><code>pg_statistic_ext</code></a>.<code>oid</code>)</p>
<p>Extended statistics object containing the definition for this data</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>stxdinherit</code> <code>bool</code></p>
<p>If true, the stats include values from child tables, not just the values in the specified relation</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>stxdndistinct</code> <code>pg_ndistinct</code></p>
<p>N-distinct counts, serialized as <code>pg_ndistinct</code> type</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>stxddependencies</code> <code>pg_dependencies</code></p>
<p>Functional dependency statistics, serialized as <code>pg_dependencies</code> type</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>stxdmcv</code> <code>pg_mcv_list</code></p>
<p>MCV (most-common values) list statistics, serialized as <code>pg_mcv_list</code> type</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>stxdexpr</code> <code>pg_statistic[]</code></p>
<p>Per-expression statistics, serialized as an array of <code>pg_statistic</code> type</p></td>
</tr>
</tbody>
</table>
