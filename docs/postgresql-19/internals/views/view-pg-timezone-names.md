<a id="view-pg-timezone-names"></a>

# `pg_timezone_names`

The view `pg_timezone_names` provides a list of time zone names that are recognized by `SET TIMEZONE`, along with their associated abbreviations, UTC offsets, and daylight-savings status. (Technically, PostgreSQL does not use UTC because leap seconds are not handled.) Unlike the abbreviations shown in [`pg_timezone_abbrevs`](view-pg-timezone-abbrevs.md), many of these names imply a set of daylight-savings transition date rules. Therefore, the associated information changes across local DST boundaries. The displayed information is computed based on the current value of `CURRENT_TIMESTAMP`.

**`pg_timezone_names` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>name</code> <code>text</code></p>
<p>Time zone name</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>abbrev</code> <code>text</code></p>
<p>Time zone abbreviation</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>utc_offset</code> <code>interval</code></p>
<p>Offset from UTC (positive means east of Greenwich)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>is_dst</code> <code>bool</code></p>
<p>True if currently observing daylight savings</p></td>
</tr>
</tbody>
</table>
