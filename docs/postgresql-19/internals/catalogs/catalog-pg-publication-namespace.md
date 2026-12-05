<a id="catalog-pg-publication-namespace"></a>

# `pg_publication_namespace`

The catalog `pg_publication_namespace` contains the mapping between schemas and publications in the database. This is a many-to-many mapping.

**`pg_publication_namespace` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>oid</code> <code>oid</code></p>
<p>Row identifier</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pnpubid</code> <code>oid</code> (references <a href="catalog-pg-publication.md"><code>pg_publication</code></a>.<code>oid</code>)</p>
<p>Reference to publication</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pnnspid</code> <code>oid</code> (references <a href="catalog-pg-namespace.md"><code>pg_namespace</code></a>.<code>oid</code>)</p>
<p>Reference to schema</p></td>
</tr>
</tbody>
</table>
