# loup-postgresql
*Work-In-Progress*

A complete PostgreSQL replacement written in Loup (Code Craft AI's language, `code-craft-ai-company/loup`).

**Goals:**
- 100% compatible with PostgreSQL **19.0**: the same SQL, the same wire protocol, the same
catalogs, errors and output. Compatibility is measured by the upstream PostgreSQL 19.0 test
suites, which are vendored in this repository unchanged and must pass.
- Stress the language syntax and semantics and show it capabilities and help form the foundations of the Loup language.

## Layout

The tree under `source/` mirrors PostgreSQL's `src/`, so each upstream subsystem and the
tests that exercise it have one obvious home. The full upstream-to-Loup mapping is in
[`specs/compatibility-target.md`](specs/compatibility-target.md).

| Path | What it holds |
| --- | --- |
| `source/backend/` | the server: postmaster, wire protocol, parser, planner, executor, storage, catalogs, data types |
| `source/common/`, `source/port/` | code shared by server and clients (upstream `src/common`, `src/port`) |
| `source/fe_utils/` | client-side helpers shared by the bin tools |
| `source/interfaces/libpq/` | the client library |
| `source/pl/plpgsql/` | PL/pgSQL |
| `source/bin/` | `initdb`, `pg_ctl`, `psql`, `pg_dump`, `pg_basebackup`, `pg_upgrade`, `pgbench` |
| `contrib/` | the contrib modules |
| `tests/upstream/` | the PostgreSQL 19.0 test suites, vendored verbatim |
| `tests/harness/` | scripts that run the upstream suites against the Loup server |
| `tests/unit/` | Loup unit tests (`*_test.lpscr`, run with `loup test --strict`) |
| `tests/compat/` | pass/fail reports per suite over time |
| `specs/` | requirements and design, one folder per feature |
| `specs/upstream-design/` | PostgreSQL's in-tree design notes (the `README`s under `src/` and `contrib/`) and the SQLSTATE table, as markdown |
| `docs/postgresql-19/` | the complete PostgreSQL 19.0 manual as markdown, one file per upstream HTML page ([index](docs/postgresql-19/README.md)); [`docs/external-specs.md`](docs/external-specs.md) lists the outside standards it follows |
| `status/` | the live picture of the work |
| `tools/` | developer scripts (fetching upstream, building reference client tools, reports) |
| `third_party/` | the pinned PostgreSQL 19.0 source used as the reference (not committed) |

## Testing

While the Loup client tools are being written, the upstream suites run with the real `pg_regress`,
`psql` and `isolationtester`, built from the pinned PostgreSQL 19.0 source. They connect to the
Loup server over the frontend/backend protocol. See [`tests/README.md`](tests/README.md).
