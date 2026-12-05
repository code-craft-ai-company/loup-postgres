<a id="infoschema-applicable-roles"></a>

# `applicable_roles`

The view `applicable_roles` identifies all roles whose privileges the current user can use. This means there is some chain of role grants from the current user to the role in question. The current user itself is also an applicable role. The set of applicable roles is generally used for permission checking.

**`applicable_roles` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>grantee</code> <code>sql_identifier</code></p>
<p>Name of the role to which this role membership was granted (can be the current user, or a different role in case of nested role memberships)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>role_name</code> <code>sql_identifier</code></p>
<p>Name of a role</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_grantable</code> <code>yes_or_no</code></p>
<p><code>YES</code> if the grantee has the admin option on the role, <code>NO</code> if not</p></td>
</tr>
</tbody>
</table>
