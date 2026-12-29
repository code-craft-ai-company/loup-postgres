# Compatibility target

## Decisions (maintainer, 2026-12-05)

1. **Target release: PostgreSQL 19.0.** Its source tree, tests and expected outputs are the spec.
2. **Toolchain: Loup's `main`, with three commits of ours on top, at `tools/toolchain-commit`** (on the loup
   repository's branch `claude/upbeat-fermat-kkbd4s`; user decision 2026-12-28; it calls itself 1.36.2), built by
   `tools/build_toolchain.sh`. Before: 1.36.1 from 2026-12-06 on, 1.36.0.
3. **Test driver: the upstream `pg_regress` + `psql`** (and `isolationtester`), built from the
   PostgreSQL 19.0 source, run unchanged against the Loup server over the wire protocol.
   Loup versions of the client tools come later and must pass the same suites.

## What "compatible" means

The client sees no difference: the frontend/backend protocol v3, SQL syntax and semantics, the
system catalogs and `information_schema`, error codes (SQLSTATE), message text, `NOTICE`/`WARNING`
output, `EXPLAIN` output, GUC names and defaults, and the output formats of every data type.
The vendored upstream tests are the measure, and their expected output is never edited.

## Upstream-to-Loup mapping

| Upstream (`postgresql-19.0/`) | Here |
| --- | --- |
| `src/backend/<dir>` | `source/backend/<dir>` |
| `src/common`, `src/port`, `src/fe_utils` | `source/common`, `source/port`, `source/fe_utils` |
| `src/interfaces/libpq` | `source/interfaces/libpq` |
| `src/pl/plpgsql` | `source/pl/plpgsql` |
| `src/bin/<tool>` | `source/bin/<tool>` |
| `contrib/<module>` | `contrib/<module>` |
| every upstream test file (`src/test/**`, and `t/`, `sql/`, `expected/`, `specs/`, `input/`, `output/`, `data/`, `test/`, `tests/` directories under `src/` and `contrib/`, with their parent `Makefile`/`meson.build`) | `tests/upstream/<same relative path>`, e.g. `tests/upstream/src/test/regress/sql/int4.sql`, `tests/upstream/contrib/hstore/expected/hstore.out`; written by `tools/vendor_tests.py`, verified by its `--check` against `tests/upstream/MANIFEST` |

## Reference material in this repository

- [`docs/postgresql-19/`](../docs/postgresql-19/README.md): the PostgreSQL 19.0 manual as markdown
  (user-visible behaviour: SQL reference, protocol, catalogs, configuration, functions).
  Regenerate with `tools/docs/build-manual-md.sh`.
- [`specs/upstream-design/`](upstream-design/README.md): upstream's internal design documents
  (the `README` files beside the code: nbtree, MVCC, WAL, locking, planner, ...) and
  [`errcodes.md`](upstream-design/errcodes.md), every SQLSTATE. Regenerate with
  `tools/docs/convert_upstream_design.py`.
- [`docs/external-specs.md`](../docs/external-specs.md): the outside standards (ISO SQL, RFCs,
  Unicode, W3C) PostgreSQL follows, as links.
- Where the manual and the code disagree, the code and the tests in `third_party/postgresql-19.0`
  win: they are what the suites check.

## Open questions

- (none open)

## Decided: on-disk format (user, 2026-12-06)

Data files and WAL are NOT byte-compatible with PostgreSQL 19.0 on disk: no reading upstream data
directories, no pg_waldump of our WAL, no physical replication with a real PostgreSQL primary or standby.
What stays upstream's exactly is everything a client can observe: the heap PAGE LAYOUT as seen through
ctid, sequential-scan order, relpages/reltuples (plan costs, EXPLAIN) and pageinspect output; SQL results,
errors, catalogs, GUCs and the wire protocol. Persistence (file and WAL bytes) is ours; `specs/storage.md`
describes the smgr seam where it plugs in. Logical replication and pg_dump/pg_restore stay compatible (they
speak SQL and the protocol). Internal storage fixes in `specs/postgresql-improvements.md` (e.g. 64-bit
transaction IDs internally) are allowed when no client-visible behaviour changes.

## Decided: version() (wave 14a, 2026-12-13)

`version()` (pgsql_version) returns `PG_VERSION_STR` from `source/common/pg_version.loup`:
"PostgreSQL 19.0 on x86_64-pc-linux-gnu, compiled by Loup Lite 1.36.2, 64-bit". Upstream builds the string
from configure's host triple and `CC --version`; here the host triple is the one platform the native build
targets and the "compiler" is the Loup toolchain that built the server (update it with the toolchain). The
upstream suites only match it against patterns (`-linux[-,]` in collate.linux.utf8, `p(ower)?pc64[^,]*-linux`
in infinite_recurse); the postmaster's
"starting PostgreSQL ..." LOG line uses the same string, as upstream.
