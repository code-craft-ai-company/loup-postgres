<a id="view-pg-stats-ext-exprs"></a>

# `pg_stats_ext_exprs`

The view `pg_stats_ext_exprs` provides access to information about all expressions included in extended statistics objects, combining information stored in the [`pg_statistic_ext`](../catalogs/catalog-pg-statistic-ext.md) and [`pg_statistic_ext_data`](../catalogs/catalog-pg-statistic-ext-data.md) catalogs. This view allows access only to rows of [`pg_statistic_ext`](../catalogs/catalog-pg-statistic-ext.md) and [`pg_statistic_ext_data`](../catalogs/catalog-pg-statistic-ext-data.md) that correspond to tables the user owns, and therefore it is safe to allow public read access to this view.

`pg_stats_ext_exprs` is also designed to present the information in a more readable format than the underlying catalogs — at the cost that its schema must be extended whenever the structure of statistics in `pg_statistic_ext` changes.

**`pg_stats_ext_exprs` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>schemaname</code> <code>name</code> (references <a href="../catalogs/catalog-pg-namespace.md"><code>pg_namespace</code></a>.<code>nspname</code>)</p>
<p>Name of schema containing table</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>tablename</code> <code>name</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relname</code>)</p>
<p>Name of table the statistics object is defined on</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>tableid</code> <code>oid</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>oid</code>)</p>
<p>OID of table the statistics object is defined on</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>statistics_schemaname</code> <code>name</code> (references <a href="../catalogs/catalog-pg-namespace.md"><code>pg_namespace</code></a>.<code>nspname</code>)</p>
<p>Name of schema containing extended statistics object</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>statistics_name</code> <code>name</code> (references <a href="../catalogs/catalog-pg-statistic-ext.md"><code>pg_statistic_ext</code></a>.<code>stxname</code>)</p>
<p>Name of extended statistics object</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>statistics_id</code> <code>oid</code> (references <a href="../catalogs/catalog-pg-statistic-ext.md"><code>pg_statistic_ext</code></a>.<code>oid</code>)</p>
<p>OID of extended statistics object</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>statistics_owner</code> <code>name</code> (references <a href="../catalogs/catalog-pg-authid.md"><code>pg_authid</code></a>.<code>rolname</code>)</p>
<p>Owner of the extended statistics object</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>expr</code> <code>text</code></p>
<p>Expression included in the extended statistics object</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>inherited</code> <code>bool</code> (references <a href="../catalogs/catalog-pg-statistic-ext-data.md"><code>pg_statistic_ext_data</code></a>.<code>stxdinherit</code>)</p>
<p>If true, the stats include values from child tables, not just the values in the specified relation</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>null_frac</code> <code>float4</code></p>
<p>Fraction of expression entries that are null</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>avg_width</code> <code>int4</code></p>
<p>Average width in bytes of expression's entries</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>n_distinct</code> <code>float4</code></p>
<p>If greater than zero, the estimated number of distinct values in the expression. If less than zero, the negative of the number of distinct values divided by the number of rows. (The negated form is used when <code>ANALYZE</code> believes that the number of distinct values is likely to increase as the table grows; the positive form is used when the expression seems to have a fixed number of possible values.) For example, -1 indicates a unique expression in which the number of distinct values is the same as the number of rows.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>most_common_vals</code> <code>anyarray</code></p>
<p>A list of the most common values in the expression. (Null if no values seem to be more common than any others.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>most_common_freqs</code> <code>float4[]</code></p>
<p>A list of the frequencies of the most common values, i.e., number of occurrences of each divided by total number of rows. (Null when <code>most_common_vals</code> is.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>histogram_bounds</code> <code>anyarray</code></p>
<p>A list of values that divide the expression's values into groups of approximately equal population. The values in <code>most_common_vals</code>, if present, are omitted from this histogram calculation. (This expression is null if the expression data type does not have a <code>&lt;</code> operator or if the <code>most_common_vals</code> list accounts for the entire population.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>correlation</code> <code>float4</code></p>
<p>Statistical correlation between physical row ordering and logical ordering of the expression values. This ranges from -1 to +1. When the value is near -1 or +1, an index scan on the expression will be estimated to be cheaper than when it is near zero, due to reduction of random access to the disk. (This expression is null if the expression's data type does not have a <code>&lt;</code> operator.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>most_common_elems</code> <code>anyarray</code></p>
<p>A list of non-null element values most often appearing within values of the expression. (Null for scalar types.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>most_common_elem_freqs</code> <code>float4[]</code></p>
<p>A list of the frequencies of the most common element values, i.e., the fraction of rows containing at least one instance of the given value. Two or three additional values follow the per-element frequencies; these are the minimum and maximum of the preceding per-element frequencies, and optionally the frequency of null elements. (Null when <code>most_common_elems</code> is.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>elem_count_histogram</code> <code>float4[]</code></p>
<p>A histogram of the counts of distinct non-null element values within the values of the expression, followed by the average number of distinct non-null elements. (Null for scalar types.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>range_length_histogram</code> <code>anyarray</code></p>
<p>A histogram of the lengths of non-empty and non-null range values of an expression. (Null for non-range types.)</p>
<p>This histogram is calculated using the <code>subtype_diff</code> range function regardless of whether range bounds are inclusive.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>range_empty_frac</code> <code>float4</code></p>
<p>Fraction of expression entries whose values are empty ranges. (Null for non-range types.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>range_bounds_histogram</code> <code>anyarray</code></p>
<p>A histogram of lower and upper bounds of non-empty and non-null range values. (Null for non-range types.)</p>
<p>These two histograms are represented as a single array of ranges, whose lower bounds represent the histogram of lower bounds, and upper bounds represent the histogram of upper bounds.</p></td>
</tr>
</tbody>
</table>

The maximum number of entries in the array fields can be controlled on a column-by-column basis using the [`ALTER TABLE SET STATISTICS`](../../reference/sql-commands/sql-altertable.md) command, or globally by setting the [default_statistics_target](../../admin/runtime-config/runtime-config-query.md#guc-default-statistics-target) run-time parameter.
