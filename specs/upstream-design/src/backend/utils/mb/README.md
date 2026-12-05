# src/backend/utils/mb/README

> Upstream PostgreSQL 19.0 design document `src/backend/utils/mb/README`, converted to markdown without rewording (code and diagrams in fenced blocks).

src/backend/utils/mb/README

Encodings
=========

conv.c:         static functions and a public table for code conversion
mbutils.c:      public functions for the backend only.
stringinfo_mb.c: public backend-only multibyte-aware stringinfo functions
wstrcmp.c:      strcmp for mb
wstrncmp.c:     strncmp for mb

See also in src/common/:

```text
encnames.c:     public functions for encoding names
wchar.c:        mostly static functions and a public table for mb string and
                multibyte conversion
```

```text
Introduction
------------
        http://www.cprogramming.com/tutorial/unicode.html
```
