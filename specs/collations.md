# Collations

Roadmap E09.20 (providers) and E09.21 (versioned tables, improvement A6).

## Providers
`source/backend/utils/adt/pg_locale.loup` makes a `PgLocale` of a pg_collation or pg_database row on first use and keeps it
for the life of the server.

| Provider | Locales | Compares by | Classes and case |
|---|---|---|---|
| builtin | C, C.UTF-8, PG_UNICODE_FAST | code point | ASCII, or Unicode simple or full mapping (`common/unicode_*.loup`) |
| libc | C, POSIX, C.UTF-8 (what `locale -a` lists on the platform) | code point | as builtin's C and C.UTF-8 |
| ICU | every locale of ICU 74.2, with rules and attributes | ICU's collation algorithm | ICU's |

Databases in other encodings than UTF8: `specs/encodings.md`. Any other libc locale is refused with upstream's message for
a locale the system lacks.

## ICU without ICU
`source/port/icu` is a port of the parts of ICU 74.2 that PostgreSQL calls: collation (data-driven comparison and sort keys,
tailoring rules, attributes such as `ks` and `kn`), case mapping, character classes and locale names. Its tables are
generated from ICU's sources by `tools/icu/gen_icu_data.py` and are part of the server, so an update of the operating system
can't change the order of an index. `collversion` is ICU's (`153.121…`); it changes only when the tables do.

## Who uses it
- Comparison: `varstr_cmp`, equality and hashing of text and bpchar, LIKE, substring search, sorting, planner statistics.
- Character classes and case: `pg_locale_ctype.loup`, used by regular expressions, lower/upper/initcap/casefold, text search,
  ltree and pg_trgm.
- Nondeterministic collations: no btree deduplication, no pattern operator classes, no ILIKE and no regular expressions.

## Differences from upstream
- A collation is loaded once for the whole server, not once in each session, so the WARNING about a version mismatch comes
  once for each start of the server.
- Abbreviated sort keys are not used; `trace_sort` doesn't mention them.
