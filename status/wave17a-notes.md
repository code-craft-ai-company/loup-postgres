# Wave 17a: idle connections, Kerberos (2027-01-02, cloud session, branch claude/upbeat-fermat-kkbd4s)

- E01.3: an idle session costs about 40 kB and nothing per statement of the others: specs/performance.md "Idle
  connections", measured with tests/native/idle_connections.py.
- E01.13: the method "gss", GSSAPI encryption (GSSENCRequest), delegated credentials, pg_stat_gssapi, and libpq's
  gssencmode, gssdelegation, krbsrvname; design in specs/kerberos.md. SSPI is for Windows only: refused, as in an
  upstream built without it.
- The roadmap's gap "statements in functions get a generic plan at once" (wave15c-notes.md) is closed: five custom plans
  first, as upstream.
- A prepared statement that is analysed again reports its notices without the text of its query.
- Names again: a method or function called `octets`, `unwrap`, `of` or `on` kept nearly every list of Datum from being released
  (tools/lint/finalizers.py knows them now; tools/leakcheck/unfreed_types.sh found it).

- E17.9: by-reference columns are decoded when an expression reads them, short numerics are calculated as integers, a
  quicksort of texts compares bytes after the common beginning, rule trees are kept (specs/performance.md). Workload:
  tools/scale/tpch_*.
- CREATE VIEW on no table kept its pg_rewrite row for good: a list literal with calls in it, given straight to a call.
- Standard check of each build merged here: the whole parallel_schedule (243 of 243), src/test/modules, the isolation
  suite (139 of 139), contrib, the PL suites, and the Kerberos, SSL and LDAP suites with upstream's clients and ours.

## Sizes of values and rows (2027-01-02)
- pg_column_size of a whole row is that of the stored tuple (`flattenedRowSize`, CompositeType.storedSize): compressed
  values, dropped columns and missing values count as upstream counts them. Of a column of a row that was copied (sort,
  tuplestore, hash table, an aggregate's first row), short values have 1-byte headers (TupleTableSlot.kept).
- Left: a compressed value in such a copied row counts uncompressed, and pg_column_compression says NULL for it; a
  value that passes through a projection (a subquery with LIMIT, UNION ALL) counts with a 4-byte header.
