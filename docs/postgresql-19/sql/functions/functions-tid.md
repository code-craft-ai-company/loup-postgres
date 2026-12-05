<a id="functions-tid"></a>

# TID Functions

[TID Functions](#functions-tid-table) lists functions for the `tid` data type (tuple identifier).

<a id="functions-tid-table"></a>

**TID Functions**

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
<td><p role="func_signature"><code>tid_block</code> ( <code>tid</code> ) → <code>bigint</code></p>
<p>Extracts the block number from a tuple identifier.</p>
<p><code>tid_block('(42,7)'::tid)</code> → <code>42</code></p></td>
</tr>
<tr>
<td><p role="func_signature"><code>tid_offset</code> ( <code>tid</code> ) → <code>integer</code></p>
<p>Extracts the tuple offset within the block from a tuple identifier.</p>
<p><code>tid_offset('(42,7)'::tid)</code> → <code>7</code></p></td>
</tr>
</tbody>
</table>
