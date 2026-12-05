<a id="catalog-pg-shseclabel"></a>

# `pg_shseclabel`

The catalog `pg_shseclabel` stores security labels on shared database objects. Security labels can be manipulated with the [`SECURITY LABEL`](../../reference/sql-commands/sql-security-label.md) command. For an easier way to view security labels, see [pg_seclabels](../views/view-pg-seclabels.md).

See also [`pg_seclabel`](catalog-pg-seclabel.md), which performs a similar function for security labels involving objects within a single database.

Unlike most system catalogs, `pg_shseclabel` is shared across all databases of a cluster: there is only one copy of `pg_shseclabel` per cluster, not one per database.

**`pg_shseclabel` Columns**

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
<td><p role="column_definition"><code>provider</code> <code>text</code></p>
<p>The label provider associated with this label.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>label</code> <code>text</code></p>
<p>The security label applied to this object.</p></td>
</tr>
</tbody>
</table>
