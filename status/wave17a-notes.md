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
