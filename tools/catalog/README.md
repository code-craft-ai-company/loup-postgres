# tools/catalog — system-catalog generator

`genbki.py` is a Python port of upstream's `src/backend/catalog/genbki.pl` + `Catalog.pm`
(`catalog_model.py` holds the port; `genbki.py` the command line and the Loup emitter). It reads
PostgreSQL 19.0's `src/include/catalog/pg_*.h` (in the order of `CATALOG_HEADERS` in
`src/include/catalog/Makefile`, which is significant) and `pg_*.dat`, applies `BKI_DEFAULT`s, derives
`pronargs`/`relnatts`, autogenerates array types, resolves `BKI_LOOKUP` and `regproc`-style references
to OIDs, assigns OIDs from `FirstGenbkiObjectId` (per catalog, in upstream's order) and generates the
`pg_attribute` rows of the bootstrap catalogs and the `pg_description` / `pg_shdescription` rows.
Stdlib only.

## Regenerate (one command)

```sh
python3 -I tools/catalog/genbki.py
```

writes `source/backend/catalog/generated/` (and deletes `.loup` files there it no longer generates).
It reads the upstream tree from `third_party/postgresql-19.0` (falling back to the main checkout's
`third_party/` when run in a git worktree); `--upstream DIR` overrides.

```sh
python3 -I tools/catalog/genbki.py --check    # exit 1, listing the files, if generated/ is stale
python3 -I tools/catalog/genbki.py --verify   # compare with upstream's own genbki output (reference build)
python3 -I tools/catalog/genbki.py --bki out.bki        # postgres.bki
python3 -I tools/catalog/genbki.py --c-outputs DIR      # all 70 genbki.pl outputs
```

`--verify` compares every genbki.pl output — `postgres.bki`, `system_constraints.sql`, `schemapg.h`,
`system_fk_info.h`, `syscache_ids.h`, `syscache_info.h` and the 64 `pg_*_d.h` — byte for byte with
`third_party/pg-ref-build/src/include/catalog/` (`--reference DIR` overrides), checks every generated
integer `#define` of the reference `pg_*_d.h` and `syscache_ids.h` against the Loup constants, and
checks the Loup column attributes against `schemapg.h`. Status (19.0): all 70 outputs byte-identical,
1334 constants and 209 schemapg columns equal.

## What is generated (`source/backend/catalog/generated/`, all `@mode(host.dual)`)

| File | Contents | Upstream counterpart |
| --- | --- | --- |
| `pg_<catalog>_d.loup` (64) | `pub const` relation/rowtype/index/toast/other OIDs, `Anum_*`, `Natts_*`, the OID symbols of `.dat` rows (`BOOLOID`, `PG_CATALOG_NAMESPACE`, ...) | `pg_<catalog>_d.h` (its hand-written "Definitions copied from" section is not generated and not included) |
| `catalog_schema.loup` | `catalogDefs()`: every catalog (OIDs, flags, columns with type OID/typlen/typbyval/typalign/notnull, indexes with key columns and opclasses, toast tables); `sysCacheDefs()`; `foreignKeyDefs()`; `systemConstraints()` | `postgres.bki` create/declare commands, `schemapg.h`, `syscache_info.h`, `system_fk_info.h`, `system_constraints.sql` |
| `syscache_ids.loup` | `SysCacheIdentifier` values and `SysCacheSize` | `syscache_ids.h` |
| `pg_<catalog>_rows.loup` (28) | the catalog's bootstrap rows | the `insert` commands of `postgres.bki` |
| `bootstrap_rows.loup` | `bootstrapRows(catalog)`, `catalogsWithRows()` | |

The types are hand-written in `source/backend/catalog/catalog_defs.loup`; `source/backend/catalog/bki.loup`
renders `postgres.bki` from the generated data, and `tests/unit/catalog/bki_test.lpscr` checks that it is
byte-identical to upstream's.

**Row encoding.** A bootstrap row is one string, its column values separated by tabs
(`catalog_defs.splitRow`). Each value is the text bootstrap's `InsertOneValue` receives: `_null_` is NULL,
genbki's `\0` is the empty string, and initdb's tokens (`POSTGRES`, `ENCODING`, `NAMEDATALEN`, `LC_COLLATE`,
...) are left for bootstrap to substitute, as in `postgres.bki`. The generator fails if a value ever
contains a tab, newline or backslash. One string literal per row (not a list literal per row) keeps the
interpreter and the compiler fast: pg_proc's 3415 rows × 30 columns as nested list literals took 2.0 s and
208 MB to load under `loup test`, as row strings 0.46 s and 51 MB.

**Platform values.** In `catalog_schema.loup` the column attributes have the initdb tokens resolved for
the x86_64 target: `NAMEDATALEN` 64 (read from `pg_config_manual.h`), `SIZEOF_POINTER` 8,
`ALIGNOF_POINTER` `d`. The one column whose type is created during bootstrap
(`pg_statistic_ext_data.stxdexpr`, `pg_statistic[]`) has `typeOid` 0.

## Costs (Loup 1.36.0)

- `loup check` of each module: at most 0.4 s / 45 MB (`bki.loup`, which imports all of them: 0.9 s / 62 MB).
- `loup test --strict tests/unit/catalog`: about 13 s (the byte-for-byte `postgres.bki` test, 10 s of it,
  renders and checksums 977 KB interpreted).
- Native (`loup build --runtime libos`) of a program that renders `postgres.bki` from all the data: 29 s and
  0.82 GB peak (a trivial program: 22 s, 0.75 GB); +2.3 MB of binary; renders in 0.08 s. Each catalog's
  schema is its own function: one function holding all the schema literals cost 1.45 GB.
