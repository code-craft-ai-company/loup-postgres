<a id="view-pg-indexes"></a>

# `pg_indexes`

The view `pg_indexes` provides access to useful information about each index in the database.

**`pg_indexes` Columns**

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
<p>Name of schema containing table and index</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>tablename</code> <code>name</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relname</code>)</p>
<p>Name of table the index is for</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>indexname</code> <code>name</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relname</code>)</p>
<p>Name of index</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>tablespace</code> <code>name</code> (references <a href="../catalogs/catalog-pg-tablespace.md"><code>pg_tablespace</code></a>.<code>spcname</code>)</p>
<p>Name of tablespace containing index (null if default for database)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>indexdef</code> <code>text</code></p>
<p>Index definition (a reconstructed <a href="../../reference/sql-commands/sql-createindex.md">CREATE INDEX</a> command)</p></td>
</tr>
</tbody>
</table>
