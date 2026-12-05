<a id="catalog-pg-sequence"></a>

# `pg_sequence`

The catalog `pg_sequence` contains information about sequences. Some of the information about sequences, such as the name and the schema, is in [`pg_class`](catalog-pg-class.md)

**`pg_sequence` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>seqrelid</code> <code>oid</code> (references <a href="catalog-pg-class.md"><code>pg_class</code></a>.<code>oid</code>)</p>
<p>The OID of the <a href="catalog-pg-class.md"><code>pg_class</code></a> entry for this sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>seqtypid</code> <code>oid</code> (references <a href="catalog-pg-type.md"><code>pg_type</code></a>.<code>oid</code>)</p>
<p>Data type of the sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>seqstart</code> <code>int8</code></p>
<p>Start value of the sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>seqincrement</code> <code>int8</code></p>
<p>Increment value of the sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>seqmax</code> <code>int8</code></p>
<p>Maximum value of the sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>seqmin</code> <code>int8</code></p>
<p>Minimum value of the sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>seqcache</code> <code>int8</code></p>
<p>Cache size of the sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>seqcycle</code> <code>bool</code></p>
<p>Whether the sequence cycles</p></td>
</tr>
</tbody>
</table>
