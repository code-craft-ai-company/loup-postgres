<a id="view-pg-views"></a>

# `pg_views`

The view `pg_views` provides access to useful information about each view in the database.

**`pg_views` Columns**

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
<p>Name of schema containing view</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>viewname</code> <code>name</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relname</code>)</p>
<p>Name of view</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>viewowner</code> <code>name</code> (references <a href="../catalogs/catalog-pg-authid.md"><code>pg_authid</code></a>.<code>rolname</code>)</p>
<p>Name of view's owner</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>definition</code> <code>text</code></p>
<p>View definition (a reconstructed <a href="../../reference/sql-commands/sql-select.md">SELECT</a> query)</p></td>
</tr>
</tbody>
</table>
