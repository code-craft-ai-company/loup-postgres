# Time zone data

The server needs two kinds of data files, as upstream does:

- **Compiled zone files** (`share/timezone/<Area>/<City>`, TZif format), which upstream builds from the IANA tzdata
  sources with its own copy of `zic` (`src/timezone/zic.c`) at install time. `source/timezone/` (the port of
  `localtime.c` and `pgtz.c`) reads them.
- **Abbreviation sets** (`share/timezonesets/Default`, `Australia`, `India`, ...), text files that upstream
  copies unchanged from `src/timezone/tznames/`. `source/backend/utils/misc/tzparser.loup` reads them for
  `timezone_abbreviations`.

Both are found through `source/port/sharedir.loup` (`get_share_path()`): `LOUP_PG_SHAREDIR`, then a
process-wide `set_share_path()`, then `<checkout>/share` or the reference install's `third_party/pg-ref/share`
found from `LOUPPATH`, then `<executable>/../share` (upstream's `<bindir>/../share`).

## Decision (now)

Development and tests read the reference install's `third_party/pg-ref/share` (built by
`tools/build-reference.sh` from the same PostgreSQL 19.0 sources, so its zone files are exactly what upstream
compiles from its bundled tzdata, and its timezonesets are upstream's files). Nothing is copied into the
repository. Byte-for-byte compatibility only needs the same compiled data, which this guarantees.

## How the server will ship them (later)

1. **Abbreviation sets**: copy `src/timezone/tznames/*` into `share/timezonesets/` at install, as upstream does
   (text, about 120 KB; no build step).
2. **Zone files**: port `zic` (about 4,000 lines of C) to Loup as a build tool that compiles upstream's
   `src/timezone/data/tzdata.zi` into `share/timezone/`, with the same options upstream's Makefile passes
   (verify by comparing the output byte for byte with the reference install). Until that port exists, the fallback is to commit
   the reference install's compiled files (598 files, about 1.5 MB on disk) under `share/timezone/` and check them
   against a fresh reference build in CI. Either way `tools/build.sh` will install `share/` next to
   `build/postgres` so that `<executable>/../share` resolves.

The `--with-system-tzdata` configuration of upstream (reading `/usr/share/zoneinfo`) is equivalent to setting
`LOUP_PG_SHAREDIR` to a directory whose `timezone` is a link to the system zone directory; results then depend on
the system's tzdata version, as they do upstream.
