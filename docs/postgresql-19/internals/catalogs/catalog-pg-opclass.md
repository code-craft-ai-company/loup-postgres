<a id="catalog-pg-opclass"></a>

# `pg_opclass`

The catalog `pg_opclass` defines index access method operator classes. Each operator class defines semantics for index columns of a particular data type and a particular index access method. An operator class essentially specifies that a particular operator family is applicable to a particular indexable column data type. The set of operators from the family that are actually usable with the indexed column are whichever ones accept the column's data type as their left-hand input.

Operator classes are described at length in [Interfacing Extensions to Indexes](../../server-programming/extend/xindex.md).

**`pg_opclass` Columns**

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
<td><p role="column_definition"><code>opcmethod</code> <code>oid</code> (references <a href="catalog-pg-am.md"><code>pg_am</code></a>.<code>oid</code>)</p>
<p>Index access method operator class is for</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>opcname</code> <code>name</code></p>
<p>Name of this operator class</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>opcnamespace</code> <code>oid</code> (references <a href="catalog-pg-namespace.md"><code>pg_namespace</code></a>.<code>oid</code>)</p>
<p>Namespace of this operator class</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>opcowner</code> <code>oid</code> (references <a href="catalog-pg-authid.md"><code>pg_authid</code></a>.<code>oid</code>)</p>
<p>Owner of the operator class</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>opcfamily</code> <code>oid</code> (references <a href="catalog-pg-opfamily.md"><code>pg_opfamily</code></a>.<code>oid</code>)</p>
<p>Operator family containing the operator class</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>opcintype</code> <code>oid</code> (references <a href="catalog-pg-type.md"><code>pg_type</code></a>.<code>oid</code>)</p>
<p>Data type that the operator class indexes</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>opcdefault</code> <code>bool</code></p>
<p>True if this operator class is the default for <code>opcintype</code></p></td>
</tr>
<tr>
<td><p role="column_definition"><code>opckeytype</code> <code>oid</code> (references <a href="catalog-pg-type.md"><code>pg_type</code></a>.<code>oid</code>)</p>
<p>Type of data stored in index, or zero if same as <code>opcintype</code></p></td>
</tr>
</tbody>
</table>

An operator class's `opcmethod` must match the `opfmethod` of its containing operator family. Also, there must be no more than one `pg_opclass` row having `opcdefault` true for any given combination of `opcmethod` and `opcintype`.
