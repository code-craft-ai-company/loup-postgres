<a id="infoschema-udt-privileges"></a>

# `udt_privileges`

The view `udt_privileges` identifies `USAGE` privileges granted on user-defined types to a currently enabled role or by a currently enabled role. There is one row for each combination of type, grantor, and grantee. This view shows only composite types (see under [user_defined_types](infoschema-user-defined-types.md) for why); see [usage_privileges](infoschema-usage-privileges.md) for domain privileges.

**`udt_privileges` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>grantor</code> <code>sql_identifier</code></p>
<p>Name of the role that granted the privilege</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>grantee</code> <code>sql_identifier</code></p>
<p>Name of the role that the privilege was granted to</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>udt_catalog</code> <code>sql_identifier</code></p>
<p>Name of the database containing the type (always the current database)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>udt_schema</code> <code>sql_identifier</code></p>
<p>Name of the schema containing the type</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>udt_name</code> <code>sql_identifier</code></p>
<p>Name of the type</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>privilege_type</code> <code>character_data</code></p>
<p>Always <code>TYPE USAGE</code></p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_grantable</code> <code>yes_or_no</code></p>
<p><code>YES</code> if the privilege is grantable, <code>NO</code> if not</p></td>
</tr>
</tbody>
</table>
