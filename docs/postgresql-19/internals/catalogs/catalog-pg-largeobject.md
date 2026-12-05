<a id="catalog-pg-largeobject"></a>

# `pg_largeobject`

The catalog `pg_largeobject` holds the data making up “large objects”. A large object is identified by an OID assigned when it is created. Each large object is broken into segments or “pages” small enough to be conveniently stored as rows in `pg_largeobject`. The amount of data per page is defined to be `LOBLKSIZE` (which is currently `BLCKSZ/4`, or typically 2 kB).

Prior to PostgreSQL 9.0, there was no permission structure associated with large objects. As a result, `pg_largeobject` was publicly readable and could be used to obtain the OIDs (and contents) of all large objects in the system. This is no longer the case; use [`pg_largeobject_metadata`](catalog-pg-largeobject-metadata.md) to obtain a list of large object OIDs.

**`pg_largeobject` Columns**

<table>
<thead>
<tr>
<th><p role="column_definition">Column Type</p>
<p>Description</p></th>
</tr>
</thead>
<tbody>
<tr>
<td><p role="column_definition"><code>loid</code> <code>oid</code> (references <a href="catalog-pg-largeobject-metadata.md"><code>pg_largeobject_metadata</code></a>.<code>oid</code>)</p>
<p>Identifier of the large object that includes this page</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>pageno</code> <code>int4</code></p>
<p>Page number of this page within its large object (counting from zero)</p></td>
</tr>
<tr>
<td><p role="column_definition"><code>data</code> <code>bytea</code></p>
<p>Actual data stored in the large object. This will never be more than <code>LOBLKSIZE</code> bytes and might be less.</p></td>
</tr>
</tbody>
</table>

Each row of `pg_largeobject` holds data for one page of a large object, beginning at byte offset (`pageno * LOBLKSIZE`) within the object. The implementation allows sparse storage: pages might be missing, and might be shorter than `LOBLKSIZE` bytes even if they are not the last page of the object. Missing regions within a large object read as zeroes.
