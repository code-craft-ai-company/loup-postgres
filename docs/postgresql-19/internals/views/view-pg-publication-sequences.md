<a id="view-pg-publication-sequences"></a>

# `pg_publication_sequences`

The view `pg_publication_sequences` provides information about the mapping between publications and sequences.

**`pg_publication_sequences` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>pubname</code> <code>name</code> (references <a href="../catalogs/catalog-pg-publication.md"><code>pg_publication</code></a>.<code>pubname</code>)</p>
<p>Name of publication</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>schemaname</code> <code>name</code> (references <a href="../catalogs/catalog-pg-namespace.md"><code>pg_namespace</code></a>.<code>nspname</code>)</p>
<p>Name of schema containing sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>sequencename</code> <code>name</code> (references <a href="../catalogs/catalog-pg-class.md"><code>pg_class</code></a>.<code>relname</code>)</p>
<p>Name of sequence</p></td>
</tr>
</tbody>
</table>
