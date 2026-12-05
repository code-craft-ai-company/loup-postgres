<a id="view-pg-rules"></a>

# `pg_rules`

The view `pg_rules` provides access to useful information about query rewrite rules.

**`pg_rules` Columns**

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
<p>Name of table the rule is for</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>rulename</code> <code>name</code> (references <a href="../catalogs/catalog-pg-rewrite.md"><code>pg_rewrite</code></a>.<code>rulename</code>)</p>
<p>Name of rule</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>definition</code> <code>text</code></p>
<p>Rule definition (a reconstructed creation command)</p></td>
</tr>
</tbody>
</table>

The `pg_rules` view excludes the `ON SELECT` rules of views and materialized views; those can be seen in [`pg_views`](view-pg-views.md) and [`pg_matviews`](view-pg-matviews.md).
