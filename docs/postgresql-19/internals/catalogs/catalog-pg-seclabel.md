<a id="catalog-pg-seclabel"></a>

# `pg_seclabel`

The catalog `pg_seclabel` stores security labels on database objects. Security labels can be manipulated with the [`SECURITY LABEL`](../../reference/sql-commands/sql-security-label.md) command. For an easier way to view security labels, see [pg_seclabels](../views/view-pg-seclabels.md).

See also [`pg_shseclabel`](catalog-pg-shseclabel.md), which performs a similar function for security labels of database objects that are shared across a database cluster.

**`pg_seclabel` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>objoid</code> <code>oid</code> (references any OID column)</p>
<p>The OID of the object this security label pertains to</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>classoid</code> <code>oid</code> (references <a href="catalog-pg-class.md"><code>pg_class</code></a>.<code>oid</code>)</p>
<p>The OID of the system catalog this object appears in</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>objsubid</code> <code>int4</code></p>
<p>For a security label on a table column, this is the column number (the <code>objoid</code> and <code>classoid</code> refer to the table itself). For all other object types, this column is zero.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>provider</code> <code>text</code></p>
<p>The label provider associated with this label.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>label</code> <code>text</code></p>
<p>The security label applied to this object.</p></td>
</tr>
</tbody>
</table>
