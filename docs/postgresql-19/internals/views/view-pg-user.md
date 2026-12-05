<a id="view-pg-user"></a>

# `pg_user`

The view `pg_user` provides access to information about database users. This is simply a publicly readable view of [`pg_shadow`](view-pg-shadow.md) that blanks out the password field.

**`pg_user` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>usename</code> <code>name</code></p>
<p>User name</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>usesysid</code> <code>oid</code></p>
<p>ID of this user</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>usecreatedb</code> <code>bool</code></p>
<p>User can create databases</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>usesuper</code> <code>bool</code></p>
<p>User is a superuser</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>userepl</code> <code>bool</code></p>
<p>User can initiate streaming replication and put the system in and out of backup mode.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>usebypassrls</code> <code>bool</code></p>
<p>User bypasses every row-level security policy, see <a href="../../sql/ddl/ddl-rowsecurity.md">Row Security Policies</a> for more information.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>passwd</code> <code>text</code></p>
<p>Not the password (always reads as <code>********</code>)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>valuntil</code> <code>timestamptz</code></p>
<p>Password expiry time (only used for password authentication)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>useconfig</code> <code>text[]</code></p>
<p>Session defaults for run-time configuration variables</p></td>
</tr>
</tbody>
</table>
