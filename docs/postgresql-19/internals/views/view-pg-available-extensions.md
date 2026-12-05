<a id="view-pg-available-extensions"></a>

# `pg_available_extensions`

The `pg_available_extensions` view lists the extensions that are available for installation. See also the [`pg_extension`](../catalogs/catalog-pg-extension.md) catalog, which shows the extensions currently installed.

**`pg_available_extensions` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>name</code> <code>name</code></p>
<p>Extension name</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>default_version</code> <code>text</code></p>
<p>Name of default version, or <code>NULL</code> if none is specified</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>installed_version</code> <code>text</code></p>
<p>Currently installed version of the extension, or <code>NULL</code> if not installed</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>location</code> <code>text</code></p>
<p>The location where the extension is installed. If it is in the standard system location, then the value will be <code>$system</code>, while if it is found in the path specified by the <a href="../../admin/runtime-config/runtime-config-client.md#guc-extension-control-path"><code>extension_control_path</code></a> GUC then the full path will be shown. Only superusers can see this information.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>comment</code> <code>text</code></p>
<p>Comment string from the extension's control file</p></td>
</tr>
</tbody>
</table>

The `pg_available_extensions` view is read-only.
