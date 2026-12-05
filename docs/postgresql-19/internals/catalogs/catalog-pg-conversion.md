<a id="catalog-pg-conversion"></a>

# `pg_conversion`

The catalog `pg_conversion` describes encoding conversion functions. See [CREATE CONVERSION](../../reference/sql-commands/sql-createconversion.md) for more information.

**`pg_conversion` Columns**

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
<td><p role="column_definition"><code>conname</code> <code>name</code></p>
<p>Conversion name (unique within a namespace)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>connamespace</code> <code>oid</code> (references <a href="catalog-pg-namespace.md"><code>pg_namespace</code></a>.<code>oid</code>)</p>
<p>The OID of the namespace that contains this conversion</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>conowner</code> <code>oid</code> (references <a href="catalog-pg-authid.md"><code>pg_authid</code></a>.<code>oid</code>)</p>
<p>Owner of the conversion</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>conforencoding</code> <code>int4</code></p>
<p>Source encoding ID (<a href="../../sql/functions/functions-info.md#pg-encoding-to-char"><code>pg_encoding_to_char()</code></a> can translate this number to the encoding name)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>contoencoding</code> <code>int4</code></p>
<p>Destination encoding ID (<a href="../../sql/functions/functions-info.md#pg-encoding-to-char"><code>pg_encoding_to_char()</code></a> can translate this number to the encoding name)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>conproc</code> <code>regproc</code> (references <a href="catalog-pg-proc.md"><code>pg_proc</code></a>.<code>oid</code>)</p>
<p>Conversion function</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>condefault</code> <code>bool</code></p>
<p>True if this is the default conversion</p></td>
</tr>
</tbody>
</table>
