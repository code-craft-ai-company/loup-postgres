<a id="catalog-pg-ts-config"></a>

# `pg_ts_config`

The `pg_ts_config` catalog contains entries representing text search configurations. A configuration specifies a particular text search parser and a list of dictionaries to use for each of the parser's output token types. The parser is shown in the `pg_ts_config` entry, but the token-to-dictionary mapping is defined by subsidiary entries in [`pg_ts_config_map`](catalog-pg-ts-config-map.md).

PostgreSQL's text search features are described at length in [Full Text Search](../../sql/textsearch/README.md).

**`pg_ts_config` Columns**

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
<td><p role="column_definition"><code>cfgname</code> <code>name</code></p>
<p>Text search configuration name</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>cfgnamespace</code> <code>oid</code> (references <a href="catalog-pg-namespace.md"><code>pg_namespace</code></a>.<code>oid</code>)</p>
<p>The OID of the namespace that contains this configuration</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>cfgowner</code> <code>oid</code> (references <a href="catalog-pg-authid.md"><code>pg_authid</code></a>.<code>oid</code>)</p>
<p>Owner of the configuration</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>cfgparser</code> <code>oid</code> (references <a href="catalog-pg-ts-parser.md"><code>pg_ts_parser</code></a>.<code>oid</code>)</p>
<p>The OID of the text search parser for this configuration</p></td>
</tr>
</tbody>
</table>
