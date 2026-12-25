# Database encodings

Roadmap E09.19. A database may have any encoding that upstream allows for a server; `initdb` takes the default from `-E` or
the locale, as upstream does (SQL_ASCII for the locale C).

## Every string is UTF-8
Upstream's text values hold the bytes of the database encoding. A Loup string is UTF-8, so here each character of the
database encoding stands for exactly one code point (`source/backend/utils/mb/db_encoding.loup`):

| Encoding | Code point of a character |
|---|---|
| UTF8 | itself |
| SQL_ASCII, LATIN1 | byte n is U+00nn (in SQL_ASCII that only names the byte) |
| the others | that of upstream's conversion map when the map leads back to the same character, else one of the private planes 15 and 16 |

The number of characters, substrings, matching and equality then need no change. What depends on the bytes asks for them:
`dbTextInts`, `dbTextLength`, `dbTextOf`. Those are `octet_length`, `ascii`, `chr`, `md5`, hashing, the C collation's
order, the 63 bytes of a name, `convert_to` and `convert_from`, the size and the bytes of text on a page, and the sizes
that `work_mem` is compared with.

`GetDatabaseEncoding()` is that of the session whose statement runs; it is swapped with the client's conversion
(`swapClientConv`).

## The edges
- Clients: `client_encoding.loup` converts between the client's encoding and the database's.
- Escapes (`U&''`, `E'\u'`, JSON, jsonpath, `unistr`): `unicodeToServer`, with upstream's errors. `E'\351'` gives bytes of the
  database encoding, verified at the end of the literal.
- Code shared with client programs (the JSON lexer, libpq) uses `source/common/server_text.loup`: the server installs its
  functions there. So the server's own connections (dblink, postgres_fdw, subscriptions) ask for the database encoding.

## Differences from upstream
- A name in a shared catalog (a role, a database) is kept as code points: a session whose encoding lacks a character
  shows `?`, where upstream shows the bytes as they are. The names of a startup packet are read as UTF-8 first; what is
  not valid there, or names nothing, is read as a SQL_ASCII database would keep it (byte n is U+00nn).
- jsonb, tsvector, hstore and ltree values keep UTF-8 inside: outside UTF8, `pg_column_size` of one with other than ASCII
  characters differs, and so does `hstore_hash`.
- Ranges in a regular expression follow the code points (`[ア-ン]` in EUC_JP).
