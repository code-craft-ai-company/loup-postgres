<a id="infoschema-routine-sequence-usage"></a>

# `routine_sequence_usage`

The view `routine_sequence_usage` identifies all sequences that are used by a function or procedure, either in the SQL body or in parameter default expressions. (This only works for unquoted SQL bodies, not quoted bodies or functions in other languages.) A sequence is only included if that sequence is owned by a currently enabled role.

**`routine_sequence_usage` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>specific_catalog</code> <code>sql_identifier</code></p>
<p>Name of the database containing the function (always the current database)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>specific_schema</code> <code>sql_identifier</code></p>
<p>Name of the schema containing the function</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>specific_name</code> <code>sql_identifier</code></p>
<p>The “specific name” of the function. See <a href="infoschema-routines.md">routines</a> for more information.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>routine_catalog</code> <code>sql_identifier</code></p>
<p>Name of the database containing the function (always the current database)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>routine_schema</code> <code>sql_identifier</code></p>
<p>Name of the schema containing the function</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>routine_name</code> <code>sql_identifier</code></p>
<p>Name of the function (might be duplicated in case of overloading)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>sequence_catalog</code> <code>sql_identifier</code></p>
<p>Name of the database that contains the sequence that is used by the function (always the current database)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>sequence_schema</code> <code>sql_identifier</code></p>
<p>Name of the schema that contains the sequence that is used by the function</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>sequence_name</code> <code>sql_identifier</code></p>
<p>Name of the sequence that is used by the function</p></td>
</tr>
</tbody>
</table>
