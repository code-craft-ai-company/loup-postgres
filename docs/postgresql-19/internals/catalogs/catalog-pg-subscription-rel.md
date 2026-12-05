<a id="catalog-pg-subscription-rel"></a>

# `pg_subscription_rel`

The catalog `pg_subscription_rel` stores the state of each replicated table and sequence for each subscription. This is a many-to-many mapping.

This catalog contains tables and sequences known to the subscription after running: [`CREATE SUBSCRIPTION`](../../reference/sql-commands/sql-createsubscription.md), [ `ALTER SUBSCRIPTION ... REFRESH PUBLICATION`](../../reference/sql-commands/sql-altersubscription.md#sql-altersubscription-params-refresh-publication), or [ `ALTER SUBSCRIPTION ... REFRESH SEQUENCES`](../../reference/sql-commands/sql-altersubscription.md#sql-altersubscription-params-refresh-sequences).

**`pg_subscription_rel` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>srsubid</code> <code>oid</code> (references <a href="catalog-pg-subscription.md"><code>pg_subscription</code></a>.<code>oid</code>)</p>
<p>Reference to subscription</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>srrelid</code> <code>oid</code> (references <a href="catalog-pg-class.md"><code>pg_class</code></a>.<code>oid</code>)</p>
<p>Reference to table or sequence</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>srsubstate</code> <code>char</code></p>
<p>State code for the table or sequence.</p>
<p>State codes for tables: <code>i</code> = initialize, <code>d</code> = data is being copied, <code>f</code> = finished table copy, <code>s</code> = synchronized, <code>r</code> = ready (normal replication)</p>
<p>State codes for sequences: <code>i</code> = initialize, <code>r</code> = ready</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>srsublsn</code> <code>pg_lsn</code></p>
<p>Remote LSN of the state change used for synchronization coordination when in <code>s</code> or <code>r</code> states, otherwise null. For sequences, this instead holds the publisher sequence's page LSN as of the last synchronization, which does not track replication progress the way it does for tables; see <a href="../../admin/logical-replication/logical-replication-sequences.md#sequences-out-of-sync">Refreshing Out-of-Sync Sequences</a> for how it is used to detect out-of-sync sequences.</p></td>
</tr>
</tbody>
</table>
