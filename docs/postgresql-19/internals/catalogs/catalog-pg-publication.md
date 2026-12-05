<a id="catalog-pg-publication"></a>

# `pg_publication`

The catalog `pg_publication` contains all publications created in the database. For more on publications see [Publication](../../admin/logical-replication/logical-replication-publication.md).

**`pg_publication` Columns**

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
<td><p role="column_definition"><code>pubname</code> <code>name</code></p>
<p>Name of the publication</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pubowner</code> <code>oid</code> (references <a href="catalog-pg-authid.md"><code>pg_authid</code></a>.<code>oid</code>)</p>
<p>Owner of the publication</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>puballtables</code> <code>bool</code></p>
<p>If true, this publication automatically includes all tables in the database, including any that will be created in the future.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>puballsequences</code> <code>bool</code></p>
<p>If true, this publication automatically includes all sequences in the database, including any that will be created in the future.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pubinsert</code> <code>bool</code></p>
<p>If true, <a href="../../reference/sql-commands/sql-insert.md">INSERT</a> operations are replicated for tables in the publication.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pubupdate</code> <code>bool</code></p>
<p>If true, <a href="../../reference/sql-commands/sql-update.md">UPDATE</a> operations are replicated for tables in the publication.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pubdelete</code> <code>bool</code></p>
<p>If true, <a href="../../reference/sql-commands/sql-delete.md">DELETE</a> operations are replicated for tables in the publication.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pubtruncate</code> <code>bool</code></p>
<p>If true, <a href="../../reference/sql-commands/sql-truncate.md">TRUNCATE</a> operations are replicated for tables in the publication.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pubviaroot</code> <code>bool</code></p>
<p>If true, operations on a leaf partition are replicated using the identity and schema of its topmost partitioned ancestor mentioned in the publication instead of its own.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pubgencols</code> <code>char</code></p>
<p>Controls how to handle generated column replication when there is no publication column list: <code>n</code> = generated columns in the tables associated with the publication should not be replicated, <code>s</code> = stored generated columns in the tables associated with the publication should be replicated.</p></td>
</tr>
</tbody>
</table>
