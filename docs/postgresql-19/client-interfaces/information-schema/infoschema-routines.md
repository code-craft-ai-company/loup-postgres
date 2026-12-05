<a id="infoschema-routines"></a>

# `routines`

The view `routines` contains all functions and procedures in the current database. Only those functions and procedures are shown that the current user has access to (by way of being the owner or having some privilege).

**`routines` Columns**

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
<p>The “specific name” of the function. This is a name that uniquely identifies the function in the schema, even if the real name of the function is overloaded. The format of the specific name is not defined, it should only be used to compare it to other instances of specific routine names.</p></td>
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
<td><p role="column_definition"><code>routine_type</code> <code>character_data</code></p>
<p><code>FUNCTION</code> for a function, <code>PROCEDURE</code> for a procedure</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>module_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>module_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>module_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>udt_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>udt_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>udt_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>data_type</code> <code>character_data</code></p>
<p>Return data type of the function, if it is a built-in type, or <code>ARRAY</code> if it is some array (in that case, see the view <code>element_types</code>), else <code>USER-DEFINED</code> (in that case, the type is identified in <code>type_udt_name</code> and associated columns). Null for a procedure.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>character_maximum_length</code> <code>cardinal_number</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>character_octet_length</code> <code>cardinal_number</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>character_set_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>character_set_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>character_set_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>collation_catalog</code> <code>sql_identifier</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>collation_schema</code> <code>sql_identifier</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>collation_name</code> <code>sql_identifier</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>numeric_precision</code> <code>cardinal_number</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>numeric_precision_radix</code> <code>cardinal_number</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>numeric_scale</code> <code>cardinal_number</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>datetime_precision</code> <code>cardinal_number</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>interval_type</code> <code>character_data</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>interval_precision</code> <code>cardinal_number</code></p>
<p>Always null, since this information is not applied to return data types in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>type_udt_catalog</code> <code>sql_identifier</code></p>
<p>Name of the database that the return data type of the function is defined in (always the current database). Null for a procedure.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>type_udt_schema</code> <code>sql_identifier</code></p>
<p>Name of the schema that the return data type of the function is defined in. Null for a procedure.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>type_udt_name</code> <code>sql_identifier</code></p>
<p>Name of the return data type of the function. Null for a procedure.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>scope_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>scope_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>scope_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>maximum_cardinality</code> <code>cardinal_number</code></p>
<p>Always null, because arrays always have unlimited maximum cardinality in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>dtd_identifier</code> <code>sql_identifier</code></p>
<p>An identifier of the data type descriptor of the return data type of this function, unique among the data type descriptors pertaining to the function. This is mainly useful for joining with other instances of such identifiers. (The specific format of the identifier is not defined and not guaranteed to remain the same in future versions.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>routine_body</code> <code>character_data</code></p>
<p>If the function is an SQL function, then <code>SQL</code>, else <code>EXTERNAL</code>.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>routine_definition</code> <code>character_data</code></p>
<p>The source text of the function (null if the function is not owned by a currently enabled role). (According to the SQL standard, this column is only applicable if <code>routine_body</code> is <code>SQL</code>, but in PostgreSQL it will contain whatever source text was specified when the function was created.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>external_name</code> <code>character_data</code></p>
<p>If this function is a C function, then the external name (link symbol) of the function; else null. (This works out to be the same value that is shown in <code>routine_definition</code>.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>external_language</code> <code>character_data</code></p>
<p>The language the function is written in</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>parameter_style</code> <code>character_data</code></p>
<p>Always <code>GENERAL</code> (The SQL standard defines other parameter styles, which are not available in PostgreSQL.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_deterministic</code> <code>yes_or_no</code></p>
<p>If the function is declared immutable (called deterministic in the SQL standard), then <code>YES</code>, else <code>NO</code>. (You cannot query the other volatility levels available in PostgreSQL through the information schema.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>sql_data_access</code> <code>character_data</code></p>
<p>Always <code>MODIFIES</code>, meaning that the function possibly modifies SQL data. This information is not useful for PostgreSQL.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_null_call</code> <code>yes_or_no</code></p>
<p>If the function automatically returns null if any of its arguments are null, then <code>YES</code>, else <code>NO</code>. Null for a procedure.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>sql_path</code> <code>character_data</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>schema_level_routine</code> <code>yes_or_no</code></p>
<p>Always <code>YES</code> (The opposite would be a method of a user-defined type, which is a feature not available in PostgreSQL.)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>max_dynamic_result_sets</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_user_defined_cast</code> <code>yes_or_no</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_implicitly_invocable</code> <code>yes_or_no</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>security_type</code> <code>character_data</code></p>
<p>If the function runs with the privileges of the current user, then <code>INVOKER</code>, if the function runs with the privileges of the user who defined it, then <code>DEFINER</code>.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>to_sql_specific_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>to_sql_specific_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>to_sql_specific_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>as_locator</code> <code>yes_or_no</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>created</code> <code>time_stamp</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>last_altered</code> <code>time_stamp</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>new_savepoint_level</code> <code>yes_or_no</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_udt_dependent</code> <code>yes_or_no</code></p>
<p>Currently always <code>NO</code>. The alternative <code>YES</code> applies to a feature not available in PostgreSQL.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_from_data_type</code> <code>character_data</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_as_locator</code> <code>yes_or_no</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_char_max_length</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_char_octet_length</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_char_set_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_char_set_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_char_set_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_collation_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_collation_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_collation_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_numeric_precision</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_numeric_precision_radix</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_numeric_scale</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_datetime_precision</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_interval_type</code> <code>character_data</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_interval_precision</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_type_udt_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_type_udt_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_type_udt_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_scope_catalog</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_scope_schema</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_scope_name</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_maximum_cardinality</code> <code>cardinal_number</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result_cast_dtd_identifier</code> <code>sql_identifier</code></p>
<p>Applies to a feature not available in PostgreSQL</p></td>
</tr>
</tbody>
</table>
