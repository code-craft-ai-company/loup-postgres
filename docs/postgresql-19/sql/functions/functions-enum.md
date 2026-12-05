<a id="functions-enum"></a>

# Enum Support Functions

For enum types (described in [Enumerated Types](../datatype/datatype-enum.md)), there are several functions that allow cleaner programming without hard-coding particular values of an enum type. These are listed in [Enum Support Functions](#functions-enum-table). The examples assume an enum type created as:

    CREATE TYPE rainbow AS ENUM ('red', 'orange', 'yellow', 'green', 'blue', 'purple');

<a id="functions-enum-table"></a>

**Enum Support Functions**

<table>
<thead>
<tr>
<th><p role="func_signature">Function</p>
<p>Description</p>
<p>Example(s)</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="func_signature"><code>enum_first</code> ( <code>anyenum</code> ) → <code>anyenum</code></p>
<p>Returns the first value of the input enum type.</p>
<p><code>enum_first(null::rainbow)</code> → <code>red</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>enum_last</code> ( <code>anyenum</code> ) → <code>anyenum</code></p>
<p>Returns the last value of the input enum type.</p>
<p><code>enum_last(null::rainbow)</code> → <code>purple</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>enum_range</code> ( <code>anyenum</code> ) → <code>anyarray</code></p>
<p>Returns all values of the input enum type in an ordered array.</p>
<p><code>enum_range(null::rainbow)</code> → <code>{red,orange,yellow,​green,blue,purple}</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>enum_range</code> ( <code>anyenum</code>, <code>anyenum</code> ) → <code>anyarray</code></p>
<p>Returns the range between the two given enum values, as an ordered array. The values must be from the same enum type. If the first parameter is null, the result will start with the first value of the enum type. If the second parameter is null, the result will end with the last value of the enum type.</p>
<p><code>enum_range('orange'::rainbow, 'green'::rainbow)</code> → <code>{orange,yellow,green}</code></p>
<p><code>enum_range(NULL, 'green'::rainbow)</code> → <code>{red,orange,​yellow,green}</code></p>
<p><code>enum_range('orange'::rainbow, NULL)</code> → <code>{orange,yellow,green,​blue,purple}</code></p></td>
</tr>
</tbody>
</table>

Notice that except for the two-argument form of `enum_range`, these functions disregard the specific value passed to them; they care only about its declared data type. Either null or a specific value of the type can be passed, with the same result. It is more common to apply these functions to a table column or function argument than to a hardwired type name as used in the examples.
