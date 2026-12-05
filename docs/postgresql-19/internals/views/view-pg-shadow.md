<a id="view-pg-shadow"></a>

# `pg_shadow`

The view `pg_shadow` exists for backwards compatibility: it emulates a catalog that existed in PostgreSQL before version 8.1. It shows properties of all roles that are marked as `rolcanlogin` in [`pg_authid`](../catalogs/catalog-pg-authid.md).

The name stems from the fact that this table should not be readable by the public since it contains passwords. [`pg_user`](view-pg-user.md) is a publicly readable view on `pg_shadow` that blanks out the password field.

**`pg_shadow` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>usename</code> <code>name</code> (references <a href="../catalogs/catalog-pg-authid.md"><code>pg_authid</code></a>.<code>rolname</code>)</p>
<p>User name</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>usesysid</code> <code>oid</code> (references <a href="../catalogs/catalog-pg-authid.md"><code>pg_authid</code></a>.<code>oid</code>)</p>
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
<p>Encrypted password; null if none. See <a href="../catalogs/catalog-pg-authid.md"><code>pg_authid</code></a> for details of how encrypted passwords are stored.</p></td>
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
