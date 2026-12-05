<a id="view-pg-tables"></a>

# `pg_tables`

The view `pg_tables` provides access to useful information about each table in the database.

**`pg_tables` Columns**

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
<p>Name of table</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>tableowner</code> <code>name</code> (references <a href="../catalogs/catalog-pg-authid.md"><code>pg_authid</code></a>.<code>rolname</code>)</p>
<p>Name of table's owner</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>tablespace</code> <code>name</code> (references <a href="../catalogs/catalog-pg-tablespace.md"><code>pg_tablespace</code></a>.<code>spcname</code>)</p>
<p>Name of tablespace containing table (null if default for database)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>hasindexes</code> <code>bool</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relhasindex</code>)</p>
<p>True if table has (or recently had) any indexes</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>hasrules</code> <code>bool</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relhasrules</code>)</p>
<p>True if table has (or once had) rules</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>hastriggers</code> <code>bool</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relhastriggers</code>)</p>
<p>True if table has (or once had) triggers</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>rowsecurity</code> <code>bool</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relrowsecurity</code>)</p>
<p>True if row security is enabled on the table</p></td>
</tr>
</tbody>
</table>
