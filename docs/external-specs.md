# External specifications PostgreSQL implements

PostgreSQL 19.0 follows these outside standards. They are listed with links only: the ISO
documents are copyrighted and sold, so they are not copied into this repository. Where the
PostgreSQL manual already describes the behaviour PostgreSQL actually implements (including its
deviations from a standard), that local page is the reference to follow for compatibility.

**Free?** — *yes*: the published text can be read online at no cost; *no*: it must be bought;
*drafts*: only working drafts circulate freely.

## SQL language

| Specification | Used for | Free? | Link |
| --- | --- | --- | --- |
| ISO/IEC 9075-1 Framework, 9075-2 Foundation (SQL:2023) | the SQL language | no (drafts) | https://www.iso.org/standard/76583.html |
| ISO/IEC 9075-3 CLI, 9075-4 PSM | ODBC-style call interface; procedural SQL (PL/pgSQL is its own language) | no | https://www.iso.org/committee/45342/x/catalogue/ |
| ISO/IEC 9075-9 SQL/MED | foreign data wrappers, foreign tables | no | https://www.iso.org/committee/45342/x/catalogue/ |
| ISO/IEC 9075-11 Information and Definition Schemas | `information_schema` | no | https://www.iso.org/committee/45342/x/catalogue/ |
| ISO/IEC 9075-14 SQL/XML | `xml` type and XML functions | no | https://www.iso.org/committee/45342/x/catalogue/ |
| ISO/IEC 9075-2 SQL/JSON (SQL:2016 onward), JSON path language | `JSON_TABLE`, `JSON_QUERY`, `jsonpath` | no | https://www.iso.org/committee/45342/x/catalogue/ |
| ISO/IEC TR 19075 series (SQL technical reports, incl. Part 6 SQL support for JSON) | explanatory companions to 9075 | yes (ISO free-of-charge list) | https://standards.iso.org/ittf/PubliclyAvailableStandards/ |

Local references: [SQL Conformance](postgresql-19/appendixes/features/README.md),
[Supported Features](postgresql-19/appendixes/features/features-sql-standard.md),
[Unsupported Features](postgresql-19/appendixes/features/unsupported-features-sql-standard.md),
[XML Limits and Conformance to SQL/XML](postgresql-19/appendixes/features/xml-limits-conformance.md),
[SQL Key Words](postgresql-19/appendixes/sql-keywords-appendix/README.md).

## Data formats and types

| Specification | Used for | Free? | Link |
| --- | --- | --- | --- |
| RFC 8259 / RFC 7159 JSON | `json`, `jsonb` | yes | https://www.rfc-editor.org/rfc/rfc8259 |
| W3C XML 1.0 | `xml` type | yes | https://www.w3.org/TR/xml/ |
| W3C XPath 1.0 | `xpath()`, `XMLTABLE` | yes | https://www.w3.org/TR/xpath-10/ |
| W3C XML Schema Part 2: Datatypes | `table_to_xmlschema()` and SQL/XML mappings | yes | https://www.w3.org/TR/xmlschema-2/ |
| RFC 9562 UUIDs (obsoletes RFC 4122) | `uuid`, `gen_random_uuid()`, `uuidv7()` | yes | https://www.rfc-editor.org/rfc/rfc9562 |
| IEEE 754 floating point | `real`, `double precision` | no | https://standards.ieee.org/ieee/754/6210/ |
| Ryū shortest float-to-string (Adams, PLDI 2018) | float output | yes | https://dl.acm.org/doi/10.1145/3192366.3192369 |
| ISO 8601 and RFC 3339 date/time formats | date/time input and output | RFC: yes; ISO: no | https://www.rfc-editor.org/rfc/rfc3339 |
| IANA Time Zone Database | time zones (bundled, as upstream does) | yes | https://www.iana.org/time-zones |
| RFC 4291 IPv6 addressing, RFC 4632 CIDR | `inet`, `cidr` | yes | https://www.rfc-editor.org/rfc/rfc4291 |
| IEEE EUI-48 / EUI-64 | `macaddr`, `macaddr8` | yes (IEEE guidelines) | https://standards.ieee.org/products-programs/regauth/ |
| RFC 4648 Base64 / base16, RFC 2045 MIME | `encode()`/`decode()` | yes | https://www.rfc-editor.org/rfc/rfc4648 |
| RFC 4180 CSV | `COPY ... (FORMAT csv)` | yes | https://www.rfc-editor.org/rfc/rfc4180 |
| POSIX.1-2017 regular expressions (PostgreSQL uses Henry Spencer's engine, ARE flavour) | `~`, `regexp_*` | yes | https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap09.html |
| XQuery `fn:matches` flags | `LIKE_REGEX` in SQL/JSON path | yes | https://www.w3.org/TR/xpath-functions-31/#flags |

## Text, encodings and collation

| Specification | Used for | Free? | Link |
| --- | --- | --- | --- |
| The Unicode Standard and Unicode Character Database | encodings, `normalize()`, case mapping, the `builtin` collation provider | yes | https://www.unicode.org/versions/latest/ |
| UAX #15 Unicode Normalization Forms | `normalize()`, `IS NORMALIZED`, SASLprep | yes | https://www.unicode.org/reports/tr15/ |
| UTS #10 Unicode Collation Algorithm, Unicode CLDR | ICU collations | yes | https://www.unicode.org/reports/tr10/ |
| UTS #35 Locale Data Markup Language, BCP 47 (RFC 5646) | ICU locale names and collation options | yes | https://www.unicode.org/reports/tr35/ |
| RFC 3629 UTF-8 | `UTF8` encoding | yes | https://www.rfc-editor.org/rfc/rfc3629 |
| Snowball stemming algorithms | text search dictionaries (BSD-licensed sources) | yes | https://snowballstem.org/ |

## Protocol, authentication and security

| Specification | Used for | Free? | Link |
| --- | --- | --- | --- |
| PostgreSQL frontend/backend protocol 3.0 and 3.2 | the wire protocol | yes (local) | [Frontend/Backend Protocol](postgresql-19/internals/protocol/README.md) |
| RFC 5802 SCRAM, RFC 7677 SCRAM-SHA-256, RFC 5803 (stored verifiers) | `scram-sha-256` authentication | yes | https://www.rfc-editor.org/rfc/rfc7677 |
| RFC 5929 TLS channel bindings (`tls-server-end-point`) | SCRAM-SHA-256-PLUS | yes | https://www.rfc-editor.org/rfc/rfc5929 |
| RFC 4013 SASLprep / RFC 3454 stringprep | password normalisation in SCRAM | yes | https://www.rfc-editor.org/rfc/rfc4013 |
| RFC 8018 PBKDF2, RFC 2104 HMAC, FIPS 180-4 SHA-2, RFC 1321 MD5 | SCRAM key derivation, `md5`/`sha*` functions, legacy md5 auth | yes | https://www.rfc-editor.org/rfc/rfc8018 |
| RFC 8446 TLS 1.3, RFC 5246 TLS 1.2, RFC 6066 (SNI), RFC 7301 ALPN | SSL/TLS, direct SSL negotiation | yes | https://www.rfc-editor.org/rfc/rfc8446 |
| RFC 5280 X.509 PKI, RFC 6125 service identity, RFC 2253/4514 DN strings | certificate authentication and verification | yes | https://www.rfc-editor.org/rfc/rfc5280 |
| RFC 2743 GSS-API, RFC 2744 C bindings, RFC 4121 Kerberos 5 GSS mechanism | `gss` authentication and GSSAPI encryption | yes | https://www.rfc-editor.org/rfc/rfc2743 |
| RFC 4511 LDAP, RFC 4513 LDAP auth, RFC 4516 LDAP URLs, RFC 2782 DNS SRV | `ldap` authentication, LDAP service lookup | yes | https://www.rfc-editor.org/rfc/rfc4511 |
| RFC 6749 OAuth 2.0, RFC 6750 bearer tokens, RFC 7628 SASL OAUTHBEARER, RFC 8628 device authorization, RFC 8414 / RFC 9207 server metadata and issuer identification, OpenID Connect Discovery | `oauth` authentication (libpq device flow, server validators) | yes | https://www.rfc-editor.org/rfc/rfc7628 |
| RFC 1413 Ident | `ident` authentication | yes | https://www.rfc-editor.org/rfc/rfc1413 |
| RFC 3986 URIs | libpq connection URIs | yes | https://www.rfc-editor.org/rfc/rfc3986 |
| RFC 4880 OpenPGP | `pgcrypto` PGP functions | yes | https://www.rfc-editor.org/rfc/rfc4880 |

RADIUS authentication was removed in PostgreSQL 19.0, so RFC 2865 is no longer needed.

## Compression

| Specification | Used for | Free? | Link |
| --- | --- | --- | --- |
| LZ4 block and frame formats | TOAST `lz4`, `wal_compression`, base backups | yes | https://github.com/lz4/lz4/tree/dev/doc |
| RFC 8878 Zstandard | `wal_compression`, base backup compression | yes | https://www.rfc-editor.org/rfc/rfc8878 |
| RFC 1950/1951/1952 zlib, DEFLATE, gzip | `pg_dump` custom format, base backups | yes | https://www.rfc-editor.org/rfc/rfc1951 |
| pglz | TOAST default compression (PostgreSQL's own; see `src/common/pg_lzcompress.c`) | yes (source) | `third_party/postgresql-19.0/src/common/pg_lzcompress.c` |
