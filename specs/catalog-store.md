# Catalog store and syscache (E03.2 / E03.4, first slices)

The system catalogs are held in memory as typed tuples. Bootstrap builds them from the generated BKI rows, and
upstream-shaped lookups (`SearchSysCache*`, lsyscache, namespace.c) read them. This file covers the design,
how the store is checked against PostgreSQL 19.0, and what is still missing.

| Piece | File | Upstream |
|---|---|---|
| Tuples, versions, overlays, snapshots | `source/backend/catalog/catstore.loup` | catalog heaps as the caches see them |
| Bootstrap: BKI rows → version 1 | `source/backend/catalog/catboot.loup` | `bootstrap/bootstrap.c`, `bootparse.y`, `catalog/heap.c`, `index.c`, `toasting.c`, `initdb.c` token substitution |
| Output (COPY text) of stored values | `source/backend/catalog/catstore_out.loup` | `array_out`, `aclitemout`, `oidvectorout`, ... |
| Key indexes | `source/backend/utils/cache/catcache.loup` | `utils/cache/catcache.c` |
| `SearchSysCache1..4`, `...Exists`, `GetSysCacheOid`, `SearchSysCacheList` | `source/backend/utils/cache/syscache.loup` | `utils/cache/syscache.c` |
| `get_typlen`, `get_opname`, `get_func_rettype`, `typeidTypeName`, ... | `source/backend/utils/cache/lsyscache.loup` | `utils/cache/lsyscache.c`, `parser/parse_type.c` |
| `get_namespace_oid`, `TypenameGetTypid`, `OpernameGetCandidates`, `FuncnameGetCandidates` | `source/backend/catalog/namespaces.loup` (`namespace` is a Loup keyword) | `catalog/namespace.c` |
| Store dump / reference diff | `tools/catalog/dump_catstore.lpscr`, `tools/catalog/diff_catalog.py` | — |
| Tests | `tests/unit/catalog/catstore_test.lpscr` | — |

## Data model

- **`Datum`**: one column value, typed by the column's type. `Int` holds oid, int2/4/8, xid, regproc and the
  other reg* types. `Bool`. `Float` holds float4/8. `Text` holds name, text, `"char"` and pg_node_tree. `IntArray`
  holds oidvector, int2vector, oid[] and int2[]. `TextArray` holds text[] and `"char"`[]. `Acl` holds aclitem[].
  `Null` is NULL. Input follows the types' input functions (`boot_input` → `OidInputFunctionCall`). Output
  (`catstore_out.loup`) is the text the type's output function gives, with reg* columns shown as OIDs.
- **`CatTuple`**: relation OID, tuple id (its heap position), and its values. It cannot change once its version is
  published.
- **`CatRelation`**: one catalog: its definition (generated `catalog_schema.loup`), its tuples in heap (insertion)
  order, and its key indexes.
- **`CatalogVersion`**: every catalog, found by relation OID or by name. Bootstrap makes version 1.

## Improvement A5: one shared, versioned catalog

Upstream gives every backend its own catcache and relcache, filled from the heaps on demand and kept current
by invalidation messages. Here (A5 in `specs/postgresql-improvements.md`):

1. **Shared versions.** A `CatalogVersion` cannot change and is shared by every session. Bootstrap (or, later,
   loading a cluster) builds version 1 once per server, not once per connection.
2. **Shared, lazy indexes.** A syscache is a `KeyIndex` (encoded key → tuple positions, in index order). It is
   built the first time a cache id is used with a given number of keys, and kept on the `CatRelation`, so
   every session reading that version uses it.
3. **Structural sharing.** A new version that changes one catalog replaces only that `CatRelation`. The other
   catalogs, and the indexes already built on them, carry over. Invalidation is per relation and per version,
   with no message queue.
4. **Transaction-local changes.** A transaction's uncommitted catalog changes live in a `CatalogOverlay`
   (inserted tuples, plus the ids of deleted base tuples). A `CatalogSnapshot` is a base version plus an
   optional overlay, and a `SysCache` reads a snapshot. Lookups hide deleted tuples, add matching inserted
   ones, and keep key order. A session sees its own DDL at once; others do not.
5. **Commit.** Committing will fold the overlay into a new version (copy the changed relations, rebuild their
   indexes lazily) and publish it through `CatalogStore.publish`, which only accepts the next version id.
   Which version a snapshot uses decides when DDL becomes visible, and that timing must stay upstream's.
   A snapshot taken before the commit keeps reading the old version. Old versions are freed when no snapshot
   holds them.

Steps 1–4 exist and are tested. Step 5 is only a hook: `publish` exists, but nothing builds versions from
overlays yet (E03 DDL work). Concurrency is not handled yet either: today one thread reads the store, and
publishing to sessions will need the libOS lane's shared-memory primitives.

## Bootstrap

`bootstrapCatalog(params)` replays `postgres --boot` over the generated rows, in `postgres.bki` order:

- **Tokens.** The tokens `initdb` replaces (`replace_token`) are substituted the same way: the first
  occurrence on a line only, bounded by whitespace, and skipped if the BKI quoting would change. These are
  NAMEDATALEN 64, SIZEOF_POINTER 8, ALIGNOF_POINTER `d`, FLOAT8PASSBYVAL `true`, POSTGRES (the superuser
  name), ENCODING 6, LC_COLLATE/LC_CTYPE `C`, DATLOCALE NULL, ICU_RULES NULL and LOCALE_PROVIDER `c`
  (`initdb --no-locale -E UTF8`). Values inside `proacl` (`{POSTGRES=X}`) are not substituted, as upstream; the
  aclitem input resolves them through pg_authid.
- **`create`.** As heap_create_with_catalog in bootstrap mode, this makes the pg_class row, the pg_attribute rows
  (user columns and the six system columns), and, for catalogs without `rowtype_oid`, a composite type and
  its array type. These OIDs come from the bootstrap OID counter, which starts at 10000; the array type is
  assigned first. Mapped catalogs get relfilenode 0, shared ones get tablespace 1664, and relfrozenxid and
  relminmxid are 3 and 1.
- **`insert`.** Each value goes through the column type's input function. pg_proc's `proargdefaults` becomes the
  `nodeToString` of a list of Const nodes (bool, int2/4/8, oid, float8, text, jsonb `{}` and text[] `{}`, the
  types the BKI uses). `pronargdefaults` is filled in the way bootstrap's "hack" does it.
- **`declare toast`.** This makes the pg_toast_<oid> table (namespace 99, reltype 0) and its primary index.
- **`declare index`.** This makes the pg_class, pg_attribute and pg_index rows. Index columns copy the heap
  column, except where the opclass has a key type: name_ops stores cstring.
- **`build indices`.** This sets relhasindex and reltuples: a table's row count (0 rows gives -1), and for an
  index its heap's count (0 rows gives 0).

Interpreted, it takes about 5 s and 250 MB under `loup run` (`loup test` loads it once per test file). Native
(libOS), it takes 0.31–0.34 s, and the whole benchmark process peaks at 50 MB RSS.

## Checked against PostgreSQL 19.0

Comparing against a normal `initdb` cluster is not useful on its own: initdb's post-bootstrap SQL adds and
changes thousands of rows. The check therefore uses two reference clusters, both under
`tests/harness/tmp_check/` (never committed):

- **catboot** is the bootstrap-only state. It is `initdb --no-locale -E UTF8` run with a `bin/postgres` wrapper
  that discards the `--single` (post-bootstrap) session and passes everything else to the reference
  postgres:
  ```sh
  #!/bin/sh
  for a in "$@"; do if [ "$a" = "--single" ]; then cat > /dev/null; exit 0; fi; done
  exec <repo>/third_party/pg-ref/bin/postgres "$@"
  ```
  (`pgboot/bin/{postgres,initdb}`, with `lib` and `share` symlinked to `third_party/pg-ref`.) Start it with
  `autovacuum=off`, then connect to `template1`.
- **catref** is a normal `initdb --no-locale -E UTF8` cluster, also with `autovacuum=off`.

```sh
LOUPPATH=source loup run --allow-all tools/catalog/dump_catstore.lpscr -- "$USER" > store.dump
python3 -I tools/catalog/diff_catalog.py --dump store.dump --boot-port 55051 --full-port 55050
```

`diff_catalog.py` keys each catalog by its first unique index, using a whole-row multiset for pg_depend and
pg_shdepend. It reports missing, extra and differing rows per column, and lists what initdb's post-bootstrap
steps add or change (boot → full).

**Result: all 64 catalogs match the bootstrap-only cluster, row for row and column for column (12788 rows).**
The only exceptions are the physical pg_class columns `relpages`, `relallvisible` and `relallfrozen`, which
describe on-disk pages; `--include-physical` shows them. Bugs this comparison found and fixed:

- `stxdexpr`'s type `_pg_statistic` is created during bootstrap, so it is looked up by name.
- `pronargdefaults` is filled from `proargdefaults`.
- An index's initial reltuples is 0, not -1.

### Gaps: what initdb adds after bootstrap (not in the store yet)

In the full cluster (catref), versus bootstrap-only (catboot):

| Catalog | Change | initdb step |
|---|---|---|
| pg_class / pg_type / pg_attribute | +163 / +320 / +1671 (151 views, information_schema tables and their toast tables, rowtypes) | `system_views.sql`, `information_schema.sql` |
| pg_rewrite | +153 view rules | same |
| pg_depend | +1770 | same, plus `system_functions.sql` |
| pg_constraint, pg_index | +194 NOT NULL / PK / unique constraints; 62 indexes become `indisprimary`; +4 toast indexes | `system_constraints.sql` |
| pg_proc | +16 functions; 45 get `prosqlbody` (SQL-standard bodies, `prosrc` emptied); 2 `procost` | `system_functions.sql` |
| pg_description / pg_shdescription | +854 / +2 | `setup_description` |
| pg_collation | +37 (`ucs_basic`, `pg_c_utf8`, `pg_unicode_fast`, `unicode`, plus the OS locales from `pg_import_system_collations`, which depend on the machine) | `setup_collation` |
| relacl / attacl / nspacl / datacl, pg_init_privs | 64 / 22 / 2 / 1 changed, +241 | `setup_privileges` |
| pg_namespace | +1 (information_schema) | `setup_schema` |
| pg_language, pg_extension, pg_proc | plpgsql | `load_plpgsql` |
| pg_ts_config / pg_ts_dict / pg_ts_config_map / pg_ts_template | +31 / +31 / +589 / +1 | `snowball_create.sql` |
| pg_statistic, reltuples, relfrozenxid, datfrozenxid | +417, 121, 99, 1 | `vacuum_db` (ANALYZE, VACUUM FREEZE) |
| pg_database | +2 (template0, postgres) | `make_template0`, `make_postgres` |

These need the SQL executor (CREATE VIEW, CREATE FUNCTION, GRANT, ANALYZE). Until it exists, the store matches
the bootstrap-only state.

### Other limits

- Arrays are one-dimensional only, which is all the BKI uses. float4[] and other non-int, non-text arrays are kept as
  element text. `proargdefaults` handles only the default types listed above.
- `FuncnameGetCandidates` does no variadic expansion, no default-argument candidates, no named arguments and no
  FGC_* flags, and has no temp-namespace special cases. The caller passes the search path as namespace OIDs.
- regproc and the other reg* columns are stored and dumped as OIDs. Turning them into names on output is a
  regproc-output job.
- Tuple order is heap insertion order, as bootstrap leaves it. Later UPDATEs reorder heaps upstream, and
  nothing here models that yet.
- The physical pg_class columns (relpages, relallvisible, relallfrozen) are left at 0.

## Performance

`tests/unit/catalog/catstore_test.lpscr` builds the store once per file. Measured with a native benchmark
(`loup build --runtime libos`):

| Operation | Native | Interpreted (`loup run`) |
|---|---|---|
| bootstrap (12788 rows) | 0.31–0.34 s, 50 MB RSS (whole process) | ~5 s, ~250 MB RSS |
| TYPEOID lookup (`get_typlen`) | ~1.6 µs | ~90 µs |
| first PROCNAMEARGSNSP list (builds the index) | 6.6 ms | 118 ms |
| `FuncnameGetCandidates("abs", 1)` | 6 µs | — |
| `OpernameGetCandidates("+", 'b')` (44 candidates) | 40 µs | — |
| `TypenameGetTypid("int4")` | 3 µs | — |

Partial-key (list) indexes sort only within each bucket. Duplicate candidates are checked only when the search
path has more than one schema, as upstream. An earlier version copied the candidate list on every add, which
made it quadratic, and sorted all of pg_proc on first use; native, these took about 5 ms per operator lookup
and 1.6 GB.

### Server start: the initdb cache

At every start the server bootstraps the catalog, runs `system_views.sql` and makes template0 and postgres
(initdb's post-bootstrap steps). Natively these take about 4.4 s, 2.1 s of it for `system_views.sql`. The result
is written once to `<binary>.initdb-cache` (`source/bin/initdb/initdb_cache.loup`, 2.8 MB) and read back by
later starts in about 0.32 s. The cache holds every catalog's tuples in order, with their tids, the version id and
the store's next tuple id. Server start falls from 4.6 s to 0.48 s, measured as `loup_server.sh start` wall
time. Clients see the same catalog either way: transaction and OID counters are reset after initdb in both
paths.

The cache is keyed by the superuser's name, a digest of `system_views.sql`, and the build fingerprint `loup
build` writes beside the binary (`<binary>.loupbuild.fp`). A binary without a fingerprint is hashed whole, which
takes 1.35 s. `tools/build.sh` deletes the cache after each build. `LOUP_PG_INITDB_CACHE=off` turns the cache off;
any other value is the path of the cache file.
