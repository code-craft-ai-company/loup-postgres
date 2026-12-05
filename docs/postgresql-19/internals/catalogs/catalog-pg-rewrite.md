<a id="catalog-pg-rewrite"></a>

# `pg_rewrite`

The catalog `pg_rewrite` stores rewrite rules for tables and views.

**`pg_rewrite` Columns**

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
<td><p role="column_definition"><code>rulename</code> <code>name</code></p>
<p>Rule name</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>ev_class</code> <code>oid</code> (references <a href="catalog-pg-class.md"><code>pg_class</code></a>.<code>oid</code>)</p>
<p>The table this rule is for</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>ev_type</code> <code>char</code></p>
<p>Event type that the rule is for: 1 = <a href="../../reference/sql-commands/sql-select.md">SELECT</a>, 2 = <a href="../../reference/sql-commands/sql-update.md">UPDATE</a>, 3 = <a href="../../reference/sql-commands/sql-insert.md">INSERT</a>, 4 = <a href="../../reference/sql-commands/sql-delete.md">DELETE</a></p></td>
</tr>
<tr>
<td><p role="column_definition"><code>ev_enabled</code> <code>char</code></p>
<p>Controls in which <a href="../../admin/runtime-config/runtime-config-client.md#guc-session-replication-role">session_replication_role</a> modes the rule fires. <code>O</code> = rule fires in “origin” and “local” modes, <code>D</code> = rule is disabled, <code>R</code> = rule fires in “replica” mode, <code>A</code> = rule fires always.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_instead</code> <code>bool</code></p>
<p>True if the rule is an <code>INSTEAD</code> rule</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>ev_qual</code> <code>pg_node_tree</code></p>
<p>Expression tree (in the form of a <code>nodeToString()</code> representation) for the rule's qualifying condition</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>ev_action</code> <code>pg_node_tree</code></p>
<p>Query tree (in the form of a <code>nodeToString()</code> representation) for the rule's action</p></td>
</tr>
</tbody>
</table>

> [!NOTE]
> `pg_class.relhasrules` must be true if a table has any rules in this catalog.
