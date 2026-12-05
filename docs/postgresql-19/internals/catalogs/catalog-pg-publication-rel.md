<a id="catalog-pg-publication-rel"></a>

# `pg_publication_rel`

The catalog `pg_publication_rel` contains the mapping between relations and publications in the database. This is a many-to-many mapping. See also [pg_publication_tables](../views/view-pg-publication-tables.md) for a more user-friendly view of this information.

**`pg_publication_rel` Columns**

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
<td><p role="column_definition"><code>prpubid</code> <code>oid</code> (references <a href="catalog-pg-publication.md"><code>pg_publication</code></a>.<code>oid</code>)</p>
<p>Reference to publication</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>prrelid</code> <code>oid</code> (references <a href="catalog-pg-class.md"><code>pg_class</code></a>.<code>oid</code>)</p>
<p>Reference to table</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>prexcept</code> <code>bool</code></p>
<p>True if the table is excluded from the publication. See <a href="../../reference/sql-commands/sql-createpublication.md#sql-createpublication-params-for-except-table"><code>EXCEPT</code></a>.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>prqual</code> <code>pg_node_tree</code></p>
<p>Expression tree (in <code>nodeToString()</code> representation) for the relation's publication qualifying condition. Null if there is no publication qualifying condition.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>prattrs</code> <code>int2vector</code> (references <a href="catalog-pg-attribute.md"><code>pg_attribute</code></a>.<code>attnum</code>)</p>
<p>This is an array of values that indicates which table columns are part of the publication. For example, a value of <code>1 3</code> would mean that the first and the third table columns are published. A null value indicates that all columns are published.</p></td>
</tr>
</tbody>
</table>
