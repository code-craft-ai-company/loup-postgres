<a id="view-pg-aios"></a>

# `pg_aios`

The `pg_aios` view lists all [glossary-aio](../../appendixes/glossary/README.md#glossary-aio) handles that are currently in-use. An I/O handle is used to reference an I/O operation that is being prepared, executed or is in the process of completing. `pg_aios` contains one row for each I/O handle.

This view is mainly useful for developers of PostgreSQL, but may also be useful when tuning PostgreSQL.

**`pg_aios` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>pid</code> <code>int4</code></p>
<p>Process ID of the server process that is issuing this I/O.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>io_id</code> <code>int4</code></p>
<p>Identifier of the I/O handle. Handles are reused once the I/O completed (or if the handle is released before I/O is started). On reuse <a href="#view-pg-aios-io-generation"> <code>pg_aios</code>.<code>io_generation</code> </a> is incremented.</p></td>
</tr>
<tr>
<td><a id="view-pg-aios-io-generation"></a>
<p role="column_definition"><code>io_generation</code> <code>int8</code></p>
<p>Generation of the I/O handle.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>state</code> <code>text</code></p>
<p>State of the I/O handle:</p>
<ul>
<li><p><code>HANDED_OUT</code>, referenced by code but not yet used</p></li>
<li><p><code>DEFINED</code>, information necessary for execution is known</p></li>
<li><p><code>STAGED</code>, ready for execution</p></li>
<li><p><code>SUBMITTED</code>, submitted for execution</p></li>
<li><p><code>COMPLETED_IO</code>, finished, but result has not yet been processed</p></li>
<li><p><code>COMPLETED_SHARED</code>, shared completion processing completed</p></li>
<li><p><code>COMPLETED_LOCAL</code>, backend local completion processing completed</p></li>
</ul></td>
</tr>
<tr>
<td><p role="column_definition"><code>operation</code> <code>text</code></p>
<p>Operation performed using the I/O handle:</p>
<ul>
<li><p><code>invalid</code>, not yet known</p></li>
<li><p><code>readv</code>, a vectored read</p></li>
<li><p><code>writev</code>, a vectored write</p></li>
</ul></td>
</tr>
<tr>
<td><p role="column_definition"><code>off</code> <code>int8</code></p>
<p>Offset of the I/O operation.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>length</code> <code>int8</code></p>
<p>Length of the I/O operation.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>target</code> <code>text</code></p>
<p>What kind of object is the I/O targeting:</p>
<ul>
<li><code>smgr</code>, I/O on relations</li>
</ul></td>
</tr>
<tr>
<td><p role="column_definition"><code>handle_data_len</code> <code>int2</code></p>
<p>Length of the data associated with the I/O operation. For I/O to/from <a href="../../admin/runtime-config/runtime-config-resource.md#guc-shared-buffers">shared_buffers</a> and <a href="../../admin/runtime-config/runtime-config-resource.md#guc-temp-buffers">temp_buffers</a>, this indicates the number of buffers the I/O is operating on.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>raw_result</code> <code>int4</code></p>
<p>Low-level result of the I/O operation, or NULL if the operation has not yet completed.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>result</code> <code>text</code></p>
<p>High-level result of the I/O operation:</p>
<ul>
<li><p><code>UNKNOWN</code> means that the result of the operation is not yet known.</p></li>
<li><p><code>OK</code> means the I/O completed successfully.</p></li>
<li><p><code>PARTIAL</code> means that the I/O completed without error, but did not process all data. Commonly callers will need to retry and perform the remainder of the work in a separate I/O.</p></li>
<li><p><code>WARNING</code> means that the I/O completed without error, but that execution of the IO triggered a warning. E.g. when encountering a corrupted buffer with <a href="../../admin/runtime-config/runtime-config-developer.md#guc-zero-damaged-pages">zero_damaged_pages</a> enabled.</p></li>
<li><p><code>ERROR</code> means the I/O failed with an error.</p></li>
</ul></td>
</tr>
<tr>
<td><p role="column_definition"><code>target_desc</code> <code>text</code></p>
<p>Description of what the I/O operation is targeting.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>f_sync</code> <code>bool</code></p>
<p>Flag indicating whether the I/O is executed synchronously.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>f_localmem</code> <code>bool</code></p>
<p>Flag indicating whether the I/O references process local memory.</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>f_buffered</code> <code>bool</code></p>
<p>Flag indicating whether the I/O is buffered I/O.</p></td>
</tr>
</tbody>
</table>

The `pg_aios` view is read-only.

By default, the `pg_aios` view can be read only by superusers or roles with privileges of the `pg_read_all_stats` role.
