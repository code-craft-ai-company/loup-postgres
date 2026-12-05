<a id="catalog-pg-operator"></a>

# `pg_operator`

The catalog `pg_operator` stores information about operators. See [CREATE OPERATOR](../../reference/sql-commands/sql-createoperator.md) and [User-Defined Operators](../../server-programming/extend/xoper.md) for more information.

**`pg_operator` Columns**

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
<td><p role="column_definition"><code>oprname</code> <code>name</code></p>
<p>Name of the operator</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprnamespace</code> <code>oid</code> (references <a href="catalog-pg-namespace.md"><code>pg_namespace</code></a>.<code>oid</code>)</p>
<p>The OID of the namespace that contains this operator</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprowner</code> <code>oid</code> (references <a href="catalog-pg-authid.md"><code>pg_authid</code></a>.<code>oid</code>)</p>
<p>Owner of the operator</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprkind</code> <code>char</code></p>
<p><code>b</code> = infix operator (“both”), or <code>l</code> = prefix operator (“left”)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprcanmerge</code> <code>bool</code></p>
<p>This operator supports merge joins</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprcanhash</code> <code>bool</code></p>
<p>This operator supports hash joins</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprleft</code> <code>oid</code> (references <a href="catalog-pg-type.md"><code>pg_type</code></a>.<code>oid</code>)</p>
<p>Type of the left operand (zero for a prefix operator)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprright</code> <code>oid</code> (references <a href="catalog-pg-type.md"><code>pg_type</code></a>.<code>oid</code>)</p>
<p>Type of the right operand</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprresult</code> <code>oid</code> (references <a href="catalog-pg-type.md"><code>pg_type</code></a>.<code>oid</code>)</p>
<p>Type of the result (zero for a not-yet-defined “shell” operator)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprcom</code> <code>oid</code> (references <a href="#catalog-pg-operator"><code>pg_operator</code></a>.<code>oid</code>)</p>
<p>Commutator of this operator (zero if none)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprnegate</code> <code>oid</code> (references <a href="#catalog-pg-operator"><code>pg_operator</code></a>.<code>oid</code>)</p>
<p>Negator of this operator (zero if none)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprcode</code> <code>regproc</code> (references <a href="catalog-pg-proc.md"><code>pg_proc</code></a>.<code>oid</code>)</p>
<p>Function that implements this operator (zero for a not-yet-defined “shell” operator)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprrest</code> <code>regproc</code> (references <a href="catalog-pg-proc.md"><code>pg_proc</code></a>.<code>oid</code>)</p>
<p>Restriction selectivity estimation function for this operator (zero if none)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>oprjoin</code> <code>regproc</code> (references <a href="catalog-pg-proc.md"><code>pg_proc</code></a>.<code>oid</code>)</p>
<p>Join selectivity estimation function for this operator (zero if none)</p></td>
</tr>
</tbody>
</table>
