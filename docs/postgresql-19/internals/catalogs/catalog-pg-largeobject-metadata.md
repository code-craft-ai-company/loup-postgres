<a id="catalog-pg-largeobject-metadata"></a>

# `pg_largeobject_metadata`

The catalog `pg_largeobject_metadata` holds metadata associated with large objects. The actual large object data is stored in [`pg_largeobject`](catalog-pg-largeobject.md).

**`pg_largeobject_metadata` Columns**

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
<td><p role="column_definition"><code>lomowner</code> <code>oid</code> (references <a href="catalog-pg-authid.md"><code>pg_authid</code></a>.<code>oid</code>)</p>
<p>Owner of the large object</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>lomacl</code> <code>aclitem[]</code></p>
<p>Access privileges; see <a href="../../sql/ddl/ddl-priv.md">Privileges</a> for details</p></td>
</tr>
</tbody>
</table>
