# loup-postgresql roadmap

Generated from `tools/roadmap/roadmap_data.py` by `tools/roadmap/build_roadmap.py --markdown`; do not edit by hand.
The live board is project `loup-postgres` in Link-AI. Item ids appear once the board is built.

Title markers: `[Fix A<n>]` built-in fix, `[Optional B<n>]` opt-in improvement (both from `specs/postgresql-improvements.md`; its class C items are intentionally absent), `[Decision]` maintainer decision.

## Goal: loup-postgresql: 100% PostgreSQL 19.0 compatibility in Loup

Due 2028-06-30. Done when:

1. Core regression suite (src/test/regress parallel_schedule) passes 100% against the Loup server
2. Isolation suite (src/test/isolation) passes 100%
3. TAP suites (recovery, subscription, authentication, ssl, src/bin/*/t, src/test/modules) pass 100%
4. contrib and procedural-language suites pass 100%
5. Loup client tools (psql, pg_regress, isolationtester, pg_dump, initdb, pg_ctl) replace the C reference tools
6. Class A built-in fixes (specs/postgresql-improvements.md) shipped

## Epics

| Epic | Start | End | Segments | Items |
| --- | --- | --- | --- | --- |
| E00 Foundation: toolchain, upstream vendoring, test harness | 2026-12-07 | 2027-01-15 | 4 | 15 |
| E01 Server core: sessions, wire protocol, errors, configuration | 2026-12-14 | 2027-03-05 | 4 | 17 |
| E02 SQL front end: lexer, grammar, parse trees, analysis | 2026-12-14 | 2027-03-26 | 4 | 10 |
| E03 System catalogs, caches and bootstrap | 2027-01-04 | 2027-04-09 | 4 | 10 |
| E04 Storage engine: pages, buffers, heap, TOAST, locks | 2027-01-04 | 2027-04-30 | 4 | 12 |
| E05 Transactions, MVCC, vacuum and sequences | 2027-02-01 | 2027-05-21 | 4 | 12 |
| E06 WAL, checkpoints, crash recovery, archiving | 2027-03-01 | 2027-06-25 | 3 | 8 |
| E07 Executor | 2027-02-01 | 2027-06-11 | 5 | 13 |
| E08 Planner and optimizer (identical plans) | 2027-03-01 | 2027-08-20 | 4 | 11 |
| E09 Data types, operators and functions | 2027-01-11 | 2027-08-13 | 6 | 21 |
| E10 DDL and utility commands | 2027-03-01 | 2027-07-30 | 5 | 17 |
| E11 Index access methods | 2027-04-05 | 2027-09-10 | 4 | 7 |
| E12 Server programming: fmgr, SPI, PL/pgSQL | 2027-05-03 | 2027-08-27 | 2 | 4 |
| E13 Replication and backup | 2027-06-07 | 2027-10-22 | 3 | 6 |
| E14 Client library and tools in Loup | 2027-06-07 | 2027-11-19 | 5 | 9 |
| E15 Contrib modules | 2027-07-05 | 2027-12-31 | 3 | 8 |
| E16 Procedural languages beyond PL/pgSQL | 2027-09-06 | 2028-02-25 | 2 | 5 |
| E17 Compatibility campaign: every upstream suite at 100% | 2027-08-02 | 2028-04-28 | 4 | 9 |
| E18 Optional improvements: storage and transactions (opt-in) | 2027-10-04 | 2028-05-26 | 2 | 6 |
| E19 Optional improvements: operations (opt-in) | 2027-11-01 | 2028-06-30 | 3 | 3 |

## E00 Foundation: toolchain, upstream vendoring, test harness

2026-12-07 to 2027-01-15 · `wi_30Y861BYB3P4`

### E00.s1 · Toolchain and build (2026-12-07 to 2026-12-16)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E00.1 | Install Loup Lite 1.36.0 and pin it for the project | task | p1 | wi_GDCDEDYFHE1N |
| E00.2 | Package manifest and build of the server binary `postgres` | task | p1 | wi_QX3XY5DVEWM3 |
| E00.3 | Coding conventions and upstream-mapping rules | task | p2 | wi_K4222SM0M270 |
| E00.4 | Continuous build-and-test script | task | p2 | wi_PATB10Q3GN5R |

- **E00.1** Install from code-craft-ai-company/loup-releases into ~/.local, verify SHA256SUMS. Record the pinned version in CLAUDE.md. Done when: `loup --version` reports 1.36.0 and a hello-world .loup builds host.native.

- **E00.2** loup-postgresql.lppkg with entry source/backend/main, mode host.native, permissions for fs/net/proc. Done when: `loup build` produces a `postgres` binary that prints its version like PostgreSQL 19.0 (`postgres --version`).

- **E00.3** docs/conventions.md: one Loup module per upstream .c file where sensible, naming, error-reporting helpers, how to cite the upstream file a module mirrors. Done when: reviewed and referenced from CLAUDE.md.

- **E00.4** tools/ci.sh: build, unit tests (loup test --strict tests/unit), the regress scoreboard. Done when: one command reproduces the status of main.

### E00.s2 · Upstream PostgreSQL 19.0 reference (2026-12-17 to 2026-12-26)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E00.5 | tools/fetch-upstream.sh: download and verify PostgreSQL 19.0 source | task | p1 | wi_DKTGMNS4EJAY |
| E00.6 | Vendor every upstream test suite into tests/upstream verbatim | task | p1 | wi_F16YD59V6TYY |
| E00.7 | Build the reference client tools (psql, pg_regress, isolationtester) | task | p1 | wi_N28EHZ60XM6Z |
| E00.8 | Build a reference PostgreSQL 19.0 server as the differential oracle | task | p2 | wi_624G5CPTYDED |

- **E00.5** Fetch postgresql-19.0.tar.bz2 from ftp.postgresql.org, verify the published sha256, unpack into third_party/postgresql-19.0. Idempotent.

- **E00.6** Copy src/test/{regress,isolation,modules,recovery,subscription,authentication,ssl,kerberos,ldap,...}, src/bin/*/t, contrib/*/{sql,expected,t,specs}, src/pl/*/{sql,expected} per specs/compatibility-target.md mapping. Done when: a manifest with file hashes is committed and --check verifies it.

- **E00.7** Configure third_party/postgresql-19.0 and build only the client side; install under third_party/pg-ref. Done when: the three tools run.

- **E00.8** A full upstream build used only for differential testing (same query, compare results). Never shipped. Done when: initdb + pg_ctl start it on a private port.

### E00.s3 · Test harness and scoreboard (2026-12-27 to 2027-01-05)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E00.9 | Regress runner: upstream pg_regress against the Loup server | task | p1 | wi_8ZB374YHHKZ5 |
| E00.10 | Isolation and TAP runners | task | p2 | wi_6ET1DA67QBBN |
| E00.11 | Compatibility scoreboard in tests/compat and Link-AI | task | p2 | wi_5D788G1AX27B |
| E00.15 | Loup implementations of the regress suite's C helper library (regress.so) | feature | p1 | wi_9MVEH8GDBBM2 |
| E00.12 | Differential SQL testing against the reference server | task | p3 | wi_1QX98X6QSGDG |

- **E00.9** tests/harness/regress.sh runs pg_regress --use-existing (or a Loup temp-instance mode) with parallel_schedule; collects per-test pass/fail. Done when: it runs to completion against the Loup server, all tests failing is acceptable at this point.

- **E00.10** isolationtester runner for src/test/isolation; TAP runner with PostgreSQL::Test::Cluster pointed at the Loup initdb/pg_ctl/postgres. Done when: both run end to end.

- **E00.11** Dated JSON + markdown report per suite (passed/failed/total), a diff against the previous run, posted to #coordination. Done when: one run is recorded.

- **E00.15** test_setup.sql and others CREATE FUNCTION ... AS '$libdir/regress' (src/test/regress/regress.c: binary_coercible, test_atomic_ops, widget_in/out, interpt_pp, reverse_name, ...). The Loup server maps that library name to built-in Loup implementations with identical behaviour. Done when: test_setup passes against the Loup server.

- **E00.12** Run the same statements on Loup and the oracle (E00.8) and compare result sets, errors (SQLSTATE + text) and notices; seed with the regress corpus and a random query generator.

### E00.s4 · Maintainer decisions (2027-01-06 to 2027-01-15)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E00.13 | [Decision] On-disk and WAL compatibility with real PostgreSQL 19.0 | task | p1 | wi_P8A8S21XJ42D |
| E00.14 | [Decision] C extension ABI and embedded procedural languages | task | p1 | wi_5WCKN030423D |

- **E00.13** Must a PostgreSQL 19.0 data directory and WAL stream be compatible (pg_upgrade from PostgreSQL, physical replication, pg_basebackup interchange)? Recommended: no. Gates B1, B7, B8 and the storage format work in E04/E06. See specs/postgresql-improvements.md.

- **E00.14** Rewrite contrib and the PLs in Loup with no C ABI (recommended), or also provide a C-ABI shim for third-party extensions. Gates E17.

## E01 Server core: sessions, wire protocol, errors, configuration

2026-12-14 to 2027-03-05 · `wi_QJ8RYH5QFQHG`

### E01.s1 · Session runtime and process model (2026-12-14 to 2027-01-02)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E01.1 | [Fix A2] Task-per-connection server: sessions as Loup tasks, not processes | feature | p1 | wi_18YGF3XES70J |
| E01.2 | Postmaster lifecycle: startup, shutdown modes, signals, pid file, sockets | feature | p1 | wi_1MDM4A5F1B2S |
| E01.3 | [Fix A3] Built-in connection pooling falls out of the task model | feature | p2 | wi_CGG51M940P1H |
| E01.4 | Query cancel and backend termination | feature | p1 | wi_WNFYKA7YPS2D |
| E01.5 | [Fix A4] Contain a failing session instead of restarting the server | feature | p2 | wi_Z267VPKDZZ22 |

- **E01.1** Upstream: src/backend/postmaster, tcop/postgres.c. Accept loop over net.tcp, one task per session, session-local state. Keep visible behaviour: per-session virtual pids for pg_backend_pid()/pg_stat_activity.pid, BackendKeyData cancel keys.

- **E01.2** Smart/fast/immediate shutdown, postmaster.pid, Unix-domain socket and TCP listen_addresses/port, max_connections and reserved slots, background workers framework (as tasks). Tests: TAP start/stop, pg_ctl.

- **E01.3** Idle sessions cost a few KB; measure 10k idle connections. No SQL-visible change. Done when: benchmark recorded.

- **E01.4** CancelRequest packets, pg_cancel_backend, pg_terminate_backend, statement_timeout, lock_timeout, idle_in_transaction_session_timeout, transaction_timeout, idle_session_timeout. Tests: regress (e.g. timeouts in misc tests), isolation.

- **E01.5** A session failure aborts its transaction and releases its locks/buffers without killing other sessions or running crash recovery. The failing client sees PostgreSQL's error. Done when: a fault-injection test shows the other sessions survive.

### E01.s2 · Frontend/backend protocol v3 (2027-01-03 to 2027-01-23)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E01.6 | Startup, parameter status and simple query protocol | feature | p1 | wi_3B2FM9JAGWKB |
| E01.7 | Extended query protocol | feature | p1 | wi_1W8KWYF7AHAZ |
| E01.8 | COPY sub-protocol and function call | feature | p2 | wi_Q7R6T7XWT4T4 |
| E01.9 | Asynchronous messages: NoticeResponse, NotificationResponse, ParameterStatus changes | feature | p2 | wi_XRFHEW4J80M0 |

- **E01.6** Upstream: src/backend/libpq, tcop/postgres.c. StartupMessage, protocol 3.0 and 3.2 negotiation (NegotiateProtocolVersion), ParameterStatus, BackendKeyData, ReadyForQuery with transaction status, Query/RowDescription/DataRow/CommandComplete/EmptyQueryResponse.

- **E01.7** Parse/Bind/Describe/Execute/Close/Sync/Flush, unnamed and named statements and portals, binary and text formats, row limits and PortalSuspended, pipelining.

- **E01.8** CopyIn/CopyOut/CopyBoth responses (CopyBoth for replication), FunctionCall message.

- **E01.9** Field-exact notices (severity, SQLSTATE, message, detail, hint, position, context, schema/table/column/datatype/constraint, file/line/routine).

### E01.s3 · Authentication and transport security (2027-01-24 to 2027-02-12)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E01.10 | pg_hba.conf and pg_ident.conf: parsing, matching, reload, views | feature | p1 | wi_F1217MS9TCH8 |
| E01.11 | Authentication methods: trust, reject, password, md5, scram-sha-256, peer, cert | feature | p1 | wi_QQ5NKZT7G12K |
| E01.12 | TLS: SSL negotiation, direct SSL, certificates, CRLs, ssl_* GUCs | feature | p2 | wi_71EAFBH38PQB |
| E01.13 | GSSAPI, SSPI, LDAP and OAuth bearer authentication (19.0's supported set) | feature | p3 | wi_17P2WRGEKGN0 |

- **E01.10** Upstream: libpq/hba.c. All record types and options, pg_hba_file_rules and pg_ident_file_mappings views. Tests: regress hba tests, TAP authentication.

- **E01.11** SCRAM-SHA-256 and SCRAM channel binding, password_encryption, md5 deprecation warnings as in 19.0. Tests: src/test/authentication.

- **E01.12** Loup crypto/TLS (depends on Loup net.tls availability; otherwise a scoped host seam). Tests: src/test/ssl, sslinfo.

- **E01.13** Match PostgreSQL 19.0's supported set (OAuth validator modules added in 18). Tests: src/test/kerberos, ldap, modules/oauth_validator.

### E01.s4 · Error reporting, logging and GUC configuration (2027-02-13 to 2027-03-05)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E01.14 | Error reporting framework (ereport/elog equivalent) | feature | p1 | wi_BKYMRY62QB2Q |
| E01.15 | Server log: log_line_prefix, csvlog, jsonlog, logging collector, log rotation | feature | p2 | wi_60BJTE28J8JT |
| E01.16 | GUC framework: every 19.0 parameter, contexts, sources, SET/SHOW/RESET | feature | p1 | wi_CSBYN1YRKZEC |
| E01.17 | [Fix A8] Runtime-resizable shared resources | feature | p3 | wi_26NF4A4VZ09T |

- **E01.14** Upstream: utils/error/elog.c. Levels, SQLSTATE table (errcodes.txt), message/detail/hint/context, error positions, client_min_messages, log_min_messages, verbosity. Messages must be byte-identical to upstream (including translations later).

- **E01.15** Upstream: utils/error, postmaster/syslogger.c. Tests: TAP log checks.

- **E01.16** Upstream: utils/misc/guc*.c, guc_parameters. postgresql.conf and include directives, postgresql.auto.conf (ALTER SYSTEM), per-role/db settings, pg_settings, pg_file_settings, SET LOCAL, custom placeholders. Tests: regress guc, sysviews.

- **E01.17** No SysV/POSIX shared memory setup; buffer pool and other pools can grow/shrink at runtime internally while the GUCs keep their postmaster context and SHOW output. Done when: no restart needed internally; visible settings unchanged.

## E02 SQL front end: lexer, grammar, parse trees, analysis

2026-12-14 to 2027-03-26 · `wi_93EE8HBHB41A`

### E02.s1 · Lexer (2026-12-14 to 2027-01-07)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E02.1 | SQL lexer with scan.l parity | feature | p1 | wi_RRX8JAH6YNZ6 |
| E02.2 | Keyword table and pg_get_keywords() | feature | p2 | wi_85FKHNA6B6DB |

- **E02.1** Upstream: parser/scan.l, scansup.c. Identifiers and case folding, NAMEDATALEN truncation with NOTICE, quoted identifiers, string forms (E'', U&'', dollar quoting, standard_conforming_strings, escape_string_warning), numeric literals incl. 0x/0o/0b and underscores, operators, comments.

- **E02.2** Upstream: include/parser/kwlist.h. Reserved/unreserved/col_name/type_func_name categories identical.

### E02.s2 · Grammar (2027-01-08 to 2027-02-02)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E02.3 | Full gram.y coverage: DML | feature | p1 | wi_95XRB9H4RHYW |
| E02.4 | Full gram.y coverage: DDL and utility statements | feature | p1 | wi_2ZVXEEWBRBRJ |
| E02.5 | Syntax errors identical to upstream | feature | p1 | wi_M22WHADJ9MJ5 |

- **E02.3** SELECT (all clauses, set ops, WITH incl. RECURSIVE/SEARCH/CYCLE, LATERAL, window, GROUPING SETS), INSERT/UPDATE/DELETE/MERGE incl. RETURNING OLD/NEW, VALUES, TABLE, locking clauses.

- **E02.4** Every CREATE/ALTER/DROP form, GRANT/REVOKE, COPY, EXPLAIN, VACUUM/ANALYZE, transaction control, PREPARE/EXECUTE, cursors, LISTEN/NOTIFY, etc.

- **E02.5** "syntax error at or near ..." with the same cursor position and the same LINE n: context lines. Tests: regress errors and many others.

### E02.s3 · Parse nodes (2027-02-03 to 2027-02-28)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E02.6 | Node types with copy/equal/out/read | feature | p1 | wi_TN37GEGRFYT3 |

- **E02.6** Upstream: nodes/*. nodeToString/stringToNode must be identical because pg_node_tree is visible (pg_get_expr, pg_rewrite.ev_action, defaults).

### E02.s4 · Parse analysis (2027-03-01 to 2027-03-26)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E02.7 | Name resolution, scopes and the range table | feature | p1 | wi_4A7GDFVY8A04 |
| E02.8 | Type resolution: functions, operators, coercions, UNION/CASE/ARRAY | feature | p1 | wi_XG1SS1ZX2716 |
| E02.9 | Collation derivation | feature | p2 | wi_6TKSD5B9Z2T0 |
| E02.10 | Parse analysis of utility statements and DDL transformations | feature | p2 | wi_S498BQFSJGDN |

- **E02.7** Upstream: parser/analyze.c, parse_relation.c, parse_target.c, parse_clause.c. search_path resolution, ambiguity errors, column references.

- **E02.8** Upstream: parse_func.c, parse_oper.c, parse_coerce.c. Implicit/assignment/explicit casts, unknown-literal resolution, polymorphic types, variadic and named arguments, default arguments. Tests: regress polymorphism, typed_table, case, union.

- **E02.9** Upstream: parse_collate.c. Implicit/explicit collations and conflicts. Tests: regress collate*.

- **E02.10** Upstream: parse_utilcmd.c. CREATE TABLE LIKE, serial/identity expansion, constraint and index transformations.

## E03 System catalogs, caches and bootstrap

2027-01-04 to 2027-04-09 · `wi_6DTETB2N65QX`

### E03.s1 · Catalog definitions and bootstrap (2027-01-04 to 2027-01-27)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E03.1 | Generate catalog definitions from upstream .dat/.h files | feature | p1 | wi_P9613YADGX55 |
| E03.2 | Bootstrap mode and initdb's catalog population | feature | p1 | wi_VJ41TA3FRNXM |
| E03.3 | Catalog sanity parity | feature | p1 | wi_WW2KEE6EB35D |

- **E03.1** Upstream: include/catalog/*.dat and pg_*.h, genbki.pl. A generator producing Loup catalog definitions with identical OIDs, column order and contents.

- **E03.2** Upstream: bootstrap/, catalog/system_functions.sql, system_views.sql, information_schema.sql. Done when: a fresh cluster's catalog contents match the reference cluster row for row (excluding volatile columns).

- **E03.3** Tests: regress opr_sanity, type_sanity, misc_sanity, oidjoins, sanity_check.

### E03.s2 · Caches and invalidation (2027-01-28 to 2027-02-20)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E03.4 | Syscache, catcache, relcache, typcache, plan invalidation | feature | p1 | wi_VJFZT8EXKW2W |
| E03.5 | [Fix A5] Shared, versioned catalog caches across sessions | feature | p2 | wi_FH9DNVGAGMFS |

- **E03.4** Upstream: utils/cache/*. Invalidation messages at the same transaction boundaries as upstream.

- **E03.5** One MVCC-aware cache shared by all sessions instead of per-backend copies; DDL visibility timing must stay identical. Done when: new-connection first-query latency and per-session memory measured below upstream.

### E03.s3 · Namespaces, dependencies and object addressing (2027-02-21 to 2027-03-16)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E03.6 | Schemas, search_path, pg_temp and pg_catalog handling | feature | p1 | wi_230G32RKN4GB |
| E03.7 | Dependency tracking: pg_depend, pg_shdepend, DROP ... CASCADE/RESTRICT | feature | p1 | wi_T3D83Q2NCNWQ |
| E03.8 | Object addresses, comments, security labels, pg_describe_object | feature | p2 | wi_57P14YAKMN6T |

- **E03.6** Upstream: catalog/namespace.c. Tests: regress namespace, temp.

- **E03.7** Upstream: catalog/dependency.c, pg_shdepend.c. Exact NOTICE lists for cascades. Tests: regress drop_if_exists, dependency.

- **E03.8** Upstream: catalog/objectaddress.c. Tests: regress object_address, security_label.

### E03.s4 · System views (2027-03-17 to 2027-04-09)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E03.9 | System views and information_schema | feature | p1 | wi_965E36CT1H0X |
| E03.10 | [Fix A7] Session-local catalog overlay for temporary objects | feature | p3 | wi_7EXWTM31FTJH |

- **E03.9** system_views.sql, information_schema.sql, pg_get_* deparsing functions (ruleutils.c: pg_get_viewdef, pg_get_constraintdef, pg_get_indexdef, ...). Tests: regress sysviews, rules (view definitions), create_view.

- **E03.10** Temp tables' pg_class/pg_attribute/... rows live in a per-session overlay merged into catalog scans; the owning session sees them exactly as upstream. Done when: a temp-table-heavy workload leaves no catalog bloat and regress temp passes.

## E04 Storage engine: pages, buffers, heap, TOAST, locks

2027-01-04 to 2027-04-30 · `wi_W3HFXHXS6QR9`

### E04.s1 · Files, pages and relation forks (2027-01-04 to 2027-02-01)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E04.1 | Storage manager: relation files, segments, forks, tablespaces | feature | p1 | wi_3VJ8MRHMD6A2 |
| E04.2 | Page layout, item pointers, checksums | feature | p1 | wi_ETT6R4AX68PS |
| E04.3 | Free space map and visibility map | feature | p2 | wi_SC3SR9HNCZDQ |

- **E04.1** Upstream: storage/smgr, storage/file. Main/FSM/VM/init forks, 1 GB segments, relfilenumbers, tablespace symlinks. Format per decision E00.13.

- **E04.2** Upstream: storage/page/bufpage.c, checksum. data_checksums on by default in 19.0's initdb as in 18+. Visible via pageinspect and ctid.

- **E04.3** Upstream: storage/freespace, access/heap/visibilitymap.c. Tests: pg_freespacemap, pg_visibility.

### E04.s2 · Buffer manager and I/O (2027-02-02 to 2027-03-02)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E04.4 | Buffer pool: pinning, replacement, ring strategies, dirty tracking | feature | p1 | wi_A8AY2TWJ8QZ5 |
| E04.5 | [Fix A9] Direct I/O and asynchronous I/O from the start | feature | p2 | wi_4A1439W1DAA2 |
| E04.6 | Background writer and checkpointer I/O paths | feature | p2 | wi_YTSNWX5ZF88Q |

- **E04.4** Upstream: storage/buffer. Clock-sweep semantics affect pg_buffercache and stats; keep observable counters identical in kind.

- **E04.5** Upstream 18+ has AIO (io_method) with direct I/O developer-only. Build the I/O layer around Loup async tasks with direct I/O, removing double buffering; keep the io_* GUCs and pg_stat_io/pg_aios views.

- **E04.6** Upstream: postmaster/bgwriter.c, checkpointer.c (WAL side in E06).

### E04.s3 · Heap access method and TOAST (2027-03-03 to 2027-03-31)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E04.7 | Table AM API and the heap AM | feature | p1 | wi_1NQWQ51WGF24 |
| E04.8 | TOAST: out-of-line storage, pglz and lz4 compression | feature | p1 | wi_7FNQ9CVMKF3W |
| E04.9 | Tuple descriptors, heap tuple deforming, expanded objects | feature | p1 | wi_GFA3FF1FJJMR |

- **E04.7** Upstream: access/table, access/heap. Tuple format, null bitmaps, heap insert/update/delete, HOT chains, pruning, ctid. Tests: regress create_am, update, delete.

- **E04.8** Upstream: access/common/toast_*, detoast.c. default_toast_compression, column STORAGE/COMPRESSION. Tests: regress compression, toast tests.

- **E04.9** Upstream: access/common/heaptuple.c, tupdesc.c, utils/adt/expandeddatum.c.

### E04.s4 · Locking (2027-04-01 to 2027-04-30)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E04.10 | Heavyweight lock manager, fast-path locks, deadlock detection | feature | p1 | wi_TRGBAZFPWGZC |
| E04.11 | Advisory locks and row-level lock waits | feature | p2 | wi_Q431Z4VDZ59W |
| E04.12 | Large objects | feature | p3 | wi_2BXC6QSWRQYH |

- **E04.10** Upstream: storage/lmgr. All lock modes and conflicts, pg_locks view, deadlock_timeout, exact deadlock error DETAIL. Tests: isolation deadlock-*, regress lock.

- **E04.11** Tests: regress advisory_lock, isolation.

- **E04.12** Upstream: storage/large_object, libpq lo_* functions. Tests: regress largeobject.

## E05 Transactions, MVCC, vacuum and sequences

2027-02-01 to 2027-05-21 · `wi_HZ3M3V715P64`

### E05.s1 · Transaction system (2027-02-01 to 2027-02-27)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E05.1 | Transaction IDs, commit log, subtransactions, multixacts | feature | p1 | wi_57D482MPSCFX |
| E05.2 | Snapshots and tuple visibility | feature | p1 | wi_PV2EA3X9YTAV |
| E05.3 | Savepoints, subtransactions and command IDs (combocids) | feature | p1 | wi_HFAKSYZVSCTM |
| E05.4 | Two-phase commit (PREPARE TRANSACTION) | feature | p2 | wi_6NMVEH8CTMNZ |

- **E05.1** Upstream: access/transam (xact.c, clog.c, subtrans.c, multixact.c, varsup.c). SQL-visible xid/xid8 behaviour identical.

- **E05.2** Upstream: utils/time/snapmgr.c, access/heap/heapam_visibility.c, procarray.c. Tests: isolation.

- **E05.3** Tests: regress transactions, combocid.

- **E05.4** Upstream: access/transam/twophase.c. Tests: regress prepared_xacts, TAP recovery 2PC.

### E05.s2 · Isolation levels (2027-02-28 to 2027-03-27)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E05.5 | READ COMMITTED with EvalPlanQual rechecks | feature | p1 | wi_R0DW3K0TVDRE |
| E05.6 | REPEATABLE READ and SERIALIZABLE (SSI predicate locking) | feature | p1 | wi_Z9ASC6R6HV68 |

- **E05.5** Upstream: executor/execMain.c EPQ. Tests: isolation eval-plan-qual and friends.

- **E05.6** Upstream: storage/lmgr/predicate.c. Serialization failure errors identical. Tests: isolation serializable/ssi specs.

### E05.s3 · VACUUM and ANALYZE (2027-03-28 to 2027-04-23)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E05.7 | VACUUM: pruning, freezing, index cleanup, truncation, parallel vacuum | feature | p1 | wi_CTX6SA5G03SN |
| E05.8 | Autovacuum launcher and workers (as tasks) | feature | p2 | wi_ZTQ8KE4P8KXE |
| E05.9 | ANALYZE and pg_statistic | feature | p1 | wi_SHN1HVCKMMAS |

- **E05.7** Upstream: access/heap/vacuumlazy.c, commands/vacuum*.c. Tests: regress vacuum, vacuum_parallel, VACUUM VERBOSE output.

- **E05.8** Upstream: postmaster/autovacuum.c. Same thresholds and GUCs.

- **E05.9** Upstream: commands/analyze.c. Sampling must match upstream's algorithm so estimates and plans match. Tests: regress stats_ext.

### E05.s4 · Sequences, row locks, notifications (2027-04-24 to 2027-05-21)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E05.10 | Sequences | feature | p1 | wi_A355ADYBZMYK |
| E05.11 | Row-level locking: FOR UPDATE/NO KEY UPDATE/SHARE/KEY SHARE, SKIP LOCKED, NOWAIT | feature | p1 | wi_WWVQA5J62EVJ |
| E05.12 | LISTEN/NOTIFY | feature | p2 | wi_MWWGSG3JF5B6 |

- **E05.10** Upstream: commands/sequence.c. Tests: regress sequence, identity.

- **E05.11** Tests: isolation.

- **E05.12** Upstream: commands/async.c. Tests: regress async, isolation async-notify.

## E06 WAL, checkpoints, crash recovery, archiving

2027-03-01 to 2027-06-25 · `wi_X5VE5SSQ8CTJ`

### E06.s1 · Write-ahead log (2027-03-01 to 2027-04-08)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E06.1 | WAL insertion, flushing, segments, full-page writes | feature | p1 | wi_HEKHCBXSXAYF |
| E06.2 | Resource-manager WAL records for every subsystem | feature | p1 | wi_7Y6AXCYFNKEH |
| E06.3 | Checkpoints, restart points, control file | feature | p1 | wi_ZW68RVGAQPQZ |

- **E06.1** Upstream: access/transam/xlog*.c. wal_level, synchronous_commit, commit_delay, wal_compression. Record format per decision E00.13.

- **E06.2** Upstream: each rmgr's redo/desc. Heap, btree, xact, smgr, dbase, etc.

- **E06.3** Upstream: checkpointer.c, pg_control. pg_control_* functions, pg_controldata.

### E06.s2 · Recovery (2027-04-09 to 2027-05-17)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E06.4 | Crash recovery and redo | feature | p1 | wi_HW0SA6PD5GG8 |
| E06.5 | Archiving, PITR, recovery targets, timelines | feature | p2 | wi_MRNJ7E179X4K |
| E06.6 | WAL summarization and incremental backup support | feature | p3 | wi_6D011907APYQ |

- **E06.4** Tests: TAP recovery suite (crash scenarios).

- **E06.5** archive_command/archive_library, restore_command, recovery_target_*, standby.signal/recovery.signal, timeline history. Tests: TAP recovery.

- **E06.6** Upstream: postmaster/walsummarizer.c (17+). Tests: pg_walsummary, pg_combinebackup TAP.

### E06.s3 · Statistics durability (2027-05-18 to 2027-06-25)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E06.7 | Cumulative statistics system (pg_stat_* views) | feature | p1 | wi_5B1RMMBD6S7E |
| E06.8 | [Fix A11] Persist cumulative statistics periodically so a crash does not lose them | feature | p3 | wi_3RG0WBXQCCN2 |

- **E06.7** Upstream: utils/activity/pgstat*.c. Tests: regress stats.

- **E06.8** Upstream discards them on crash recovery. Keep pg_stat_reset semantics; no default-visible change other than counters surviving crashes.

## E07 Executor

2027-02-01 to 2027-06-11 · `wi_N6D2EC4NCV0E`

### E07.s1 · Executor framework and expressions (2027-02-01 to 2027-02-26)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E07.1 | Executor framework, tuple slots, projections | feature | p1 | wi_G1ETFP3Z3Q9S |
| E07.2 | Expression evaluation (ExprState interpreter) | feature | p1 | wi_TH0Z2KF5KBW4 |
| E07.3 | Constraint checking, triggers firing, foreign-key enforcement | feature | p1 | wi_VHPW4ABG4QBS |

- **E07.1** Upstream: executor/execMain.c, execProcnode.c, execTuples.c.

- **E07.2** Upstream: executor/execExpr*.c. Strictness, short-circuit and error ordering identical.

- **E07.3** Upstream: commands/trigger.c, utils/adt/ri_triggers.c. Deferred constraints, transition tables. Tests: regress triggers, foreign_key, constraints.

### E07.s2 · Scan nodes (2027-02-27 to 2027-03-24)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E07.4 | Seq, index, index-only and bitmap scans | feature | p1 | wi_1M8NP5E41ATS |
| E07.5 | TID, TID range, function, table function, values, CTE, worktable, subquery, sample scans | feature | p1 | wi_3EYNPAS80XH1 |

- **E07.4** Upstream: executor/node{Seqscan,Indexscan,Indexonlyscan,Bitmap*}.c.

- **E07.5** Tests: regress tidscan, tidrangescan, tablesample, with, rangefuncs.

### E07.s3 · Joins (2027-03-25 to 2027-04-19)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E07.6 | Nested loop, merge and hash joins (batching, parallel hash) | feature | p1 | wi_J94GH2DV3CF2 |
| E07.7 | Memoize | feature | p2 | wi_8754BT7DAA5Y |

- **E07.6** Tests: regress join, join_hash.

- **E07.7** Tests: regress memoize.

### E07.s4 · Aggregation, sorting, set operations, modification (2027-04-20 to 2027-05-15)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E07.8 | Aggregation (hashed/sorted/mixed, spilling), window functions | feature | p1 | wi_FYEA0MRYSD18 |
| E07.9 | Sort, incremental sort, limit, unique, setop, append/merge append, recursive union | feature | p1 | wi_HFDCR947ZQB8 |
| E07.10 | ModifyTable: INSERT/UPDATE/DELETE/MERGE, ON CONFLICT, RETURNING OLD/NEW | feature | p1 | wi_H9X75TVYRWQ3 |
| E07.11 | Cursors and portals | feature | p1 | wi_5P6Q9K7BHHYF |

- **E07.8** Tests: regress aggregates, groupingsets, window.

- **E07.9** Tests: regress tuplesort, incremental_sort, union, limit.

- **E07.10** Tests: regress insert, insert_conflict, update, delete, merge, returning.

- **E07.11** Upstream: tcop/pquery.c, commands/portalcmds.c. Tests: regress portals.

### E07.s5 · Parallelism and memory governance (2027-05-16 to 2027-06-11)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E07.12 | Parallel query: Gather, Gather Merge, parallel workers as tasks | feature | p2 | wi_JCZQ47N265EH |
| E07.13 | [Fix A10] Server-wide memory budget for sorts, hashes and aggregation | feature | p2 | wi_FT3387XF9005 |

- **E07.12** Same plans and worker-count semantics as upstream. Tests: regress select_parallel, write_parallel.

- **E07.13** Operators spill before the server runs out of memory; planning still uses work_mem/hash_mem_multiplier exactly as upstream so plans do not change.

## E08 Planner and optimizer (identical plans)

2027-03-01 to 2027-08-20 · `wi_0YZ9BR2Y6HH6`

### E08.s1 · Query preprocessing (2027-03-01 to 2027-04-12)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E08.1 | Subquery pull-up, flattening, sublink conversion, constant folding | feature | p1 | wi_39PY9TH2A0RC |
| E08.2 | Inheritance and partition expansion | feature | p1 | wi_1J87QWW3R4BC |

- **E08.1** Upstream: optimizer/prep, util/clauses.c. Tests: regress subselect.

- **E08.2** Upstream: optimizer/util/inherit.c.

### E08.s2 · Paths, costing and selectivity (2027-04-13 to 2027-05-25)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E08.3 | Path generation and the cost model (costsize.c identical) | feature | p1 | wi_5FARXB16275B |
| E08.4 | Selectivity estimation and extended statistics | feature | p1 | wi_GTVJ1J4Z4KBJ |
| E08.5 | Index path selection incl. skip scan, OR-clause transformations | feature | p1 | wi_HWYMYGYCTTV8 |

- **E08.3** Every cost formula and GUC identical, so EXPLAIN plans and costs match.

- **E08.4** Upstream: utils/adt/selfuncs.c, statistics/. Tests: regress stats_ext, stats_import.

- **E08.5** Match 19.0's B-tree skip scan (18+) and OR-to-ANY behaviour.

### E08.s3 · Join search and advanced planning (2027-05-26 to 2027-07-07)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E08.6 | Join order search, GEQO | feature | p1 | wi_XJ6XGTHXH29A |
| E08.7 | Partition pruning, partitionwise join and aggregate | feature | p1 | wi_W3SN0SPSGFG6 |
| E08.8 | Parallel plans | feature | p2 | wi_TGRV90F1GDRJ |

- **E08.6** Upstream: optimizer/path/joinrels.c, geqo/. GEQO's random seed behaviour identical.

- **E08.7** Tests: regress partition_prune, partition_join, partition_aggregate.

- **E08.8** Tests: regress select_parallel.

### E08.s4 · Plans, EXPLAIN and plan caching (2027-07-08 to 2027-08-20)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E08.9 | Plan creation and setrefs | feature | p1 | wi_S5QS5CFVJGVZ |
| E08.10 | EXPLAIN: all options and formats (text, JSON, XML, YAML) | feature | p1 | wi_ZTAY4RAYAWER |
| E08.11 | Plan cache: PREPARE/EXECUTE, generic vs custom plans | feature | p1 | wi_K4Q3BXAPQ9NE |

- **E08.9** Upstream: optimizer/plan.

- **E08.10** Byte-identical output. Tests: regress explain.

- **E08.11** Upstream: utils/cache/plancache.c. Tests: regress plancache, prepare.

## E09 Data types, operators and functions

2027-01-11 to 2027-08-13 · `wi_R1V08BCX63V2`

### E09.s1 · Numeric and boolean types (2027-01-11 to 2027-02-14)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E09.1 | bool, int2, int4, int8, oid | feature | p1 | wi_885ZKDT8PHSN |
| E09.2 | float4, float8 with shortest-exact output | feature | p1 | wi_SE5MFC84HGGJ |
| E09.3 | numeric (arbitrary precision) and money | feature | p1 | wi_SNDH1Z9RFMX3 |

- **E09.1** Upstream: utils/adt/{bool,int,int8,oid}.c. Tests: regress boolean, int2, int4, int8, oid.

- **E09.2** Upstream: float.c, common/ryu. extra_float_digits. Tests: regress float4, float8.

- **E09.3** Upstream: numeric.c, cash.c. Tests: regress numeric, numeric_big, money.

### E09.s2 · Character, binary and identifier types (2027-02-15 to 2027-03-22)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E09.4 | text, varchar, char, name and string functions | feature | p1 | wi_7PBRZJEP749M |
| E09.5 | bytea, bit, varbit, uuid | feature | p1 | wi_WHM8K08WQ1JJ |
| E09.6 | Regular expressions (Spencer engine), LIKE, SIMILAR TO | feature | p1 | wi_1Q51PAQR314Z |

- **E09.4** Upstream: varchar.c, varlena.c, name.c. format(), concat, regexp_*, string_agg etc. Tests: regress char, varchar, text, name, strings.

- **E09.5** Tests: regress bit, uuid, strings (bytea).

- **E09.6** Upstream: backend/regex. Tests: regress regex, strings.

### E09.s3 · Date and time (2027-03-23 to 2027-04-27)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E09.7 | date, time, timetz, timestamp, timestamptz, interval | feature | p1 | wi_6ZTQ87KNSPZ2 |
| E09.8 | Time zone database and abbreviations | feature | p1 | wi_A78WHS2K5J4G |
| E09.9 | to_char, to_timestamp, to_date, to_number, make_*, date_trunc, extract | feature | p1 | wi_M3E5Z00J83YZ |

- **E09.7** Upstream: datetime.c, date.c, timestamp.c. DateStyle/IntervalStyle, infinity, BC dates. Tests: regress date, time, timetz, timestamp, timestamptz, interval, horology.

- **E09.8** Upstream: src/timezone. Bundle tzdata as upstream does; timezone_abbreviations sets.

- **E09.9** Upstream: formatting.c. Tests: regress horology.

### E09.s4 · Structured and special types (2027-04-28 to 2027-06-02)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E09.10 | Arrays, composite/row types, domains, enums | feature | p1 | wi_Z8R78C24MXV0 |
| E09.11 | Range and multirange types | feature | p1 | wi_9SP5K368XGCJ |
| E09.12 | Geometric types | feature | p2 | wi_ERN6VXJXGSWJ |
| E09.13 | Network types: inet, cidr, macaddr, macaddr8 | feature | p2 | wi_CYRVNFHTN9MQ |
| E09.14 | OID alias types (reg*), pg_lsn, tid, xid/xid8, pg_snapshot, txid functions | feature | p1 | wi_HJR8AJEW2FRY |

- **E09.10** Tests: regress arrays, rowtypes, domain, enum.

- **E09.11** Tests: regress rangetypes, multirangetypes.

- **E09.12** Tests: regress point, lseg, line, box, path, polygon, circle, geometry.

- **E09.13** Tests: regress inet, macaddr, macaddr8.

- **E09.14** Tests: regress regproc, pg_lsn, txid, xid.

### E09.s5 · JSON and XML (2027-06-03 to 2027-07-08)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E09.15 | json and jsonb with operators, functions, GIN support | feature | p1 | wi_Q500WQAGF9S2 |
| E09.16 | jsonpath and SQL/JSON (JSON_TABLE, JSON_QUERY, JSON_VALUE, JSON_EXISTS, constructors) | feature | p1 | wi_K19927KV54DX |
| E09.17 | xml type, XPath, XMLTABLE, SQL/XML publishing functions | feature | p2 | wi_K628JRJZP32M |

- **E09.15** Upstream: json*.c. Tests: regress json, jsonb, json_encoding.

- **E09.16** Tests: regress jsonpath, jsonb_jsonpath, sqljson, sqljson_queryfuncs, sqljson_jsontable.

- **E09.17** Upstream depends on libxml2; needs a Loup XML/XPath implementation with identical output. Tests: regress xml, xmlmap.

### E09.s6 · Text search, encodings and collations (2027-07-09 to 2027-08-13)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E09.18 | Full-text search: tsvector, tsquery, parsers, dictionaries, Snowball stemmers, ranking | feature | p2 | wi_N0HEEJ6ZKNCM |
| E09.19 | Server encodings and conversions | feature | p1 | wi_QWBJ6PJ278VF |
| E09.20 | Collation providers: libc, ICU and builtin semantics | feature | p1 | wi_9EPR9N8XBQQE |
| E09.21 | [Fix A6] Versioned collation tables shipped with the server | feature | p2 | wi_VT79BVJH9GV3 |

- **E09.18** Upstream: backend/tsearch, backend/snowball. Tests: regress tsearch, tsdicts, tstypes.

- **E09.19** Upstream: utils/mb. Every server encoding and conversion. Tests: regress conversion, encoding tests, unicode.

- **E09.20** Tests: regress collate, collate.icu.utf8, collate.linux.utf8, collate.utf8.

- **E09.21** Sort order cannot change under an OS glibc/ICU upgrade; collation version changes are detected and reported (pg_collation.collversion), never silent.

## E10 DDL and utility commands

2027-03-01 to 2027-07-30 · `wi_XW2ZBX0EE8MG`

### E10.s1 · Tables and constraints (2027-03-01 to 2027-03-30)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E10.1 | CREATE TABLE and ALTER TABLE (every subcommand) | feature | p1 | wi_CK5ANDR40ZAQ |
| E10.2 | Constraints: check, not null, unique, primary key, foreign key, exclusion, NOT ENFORCED | feature | p1 | wi_V1P5ZE52NXKE |
| E10.3 | Identity, generated columns (stored and virtual) | feature | p1 | wi_XB67XKZDDMA5 |

- **E10.1** Upstream: commands/tablecmds.c. Tests: regress create_table, alter_table.

- **E10.2** Tests: regress constraints, foreign_key.

- **E10.3** Tests: regress identity, generated_stored, generated_virtual.

### E10.s2 · Indexes, views, rules (2027-03-31 to 2027-04-29)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E10.4 | CREATE/DROP INDEX, CONCURRENTLY, REINDEX, CLUSTER | feature | p1 | wi_4WBH7EMPF5TA |
| E10.5 | Views, updatable views, materialized views | feature | p1 | wi_GVVBSCSTG2BA |
| E10.6 | Rule system and query rewriting | feature | p1 | wi_2B3JK514XCJ5 |

- **E10.4** Upstream: commands/indexcmds.c, cluster.c. Tests: regress create_index, cluster, reindex_catalog.

- **E10.5** Tests: regress create_view, updatable_views, matview.

- **E10.6** Upstream: backend/rewrite. Tests: regress rules.

### E10.s3 · Functions, types and extensibility objects (2027-04-30 to 2027-05-30)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E10.7 | Functions, procedures, CALL, SQL-language functions | feature | p1 | wi_0M5BY4G7KG86 |
| E10.8 | Types, domains, operators, operator classes/families, casts, aggregates, collations, conversions | feature | p1 | wi_62W9GEXYCS7N |
| E10.9 | Extension framework (CREATE EXTENSION with Loup-implemented modules) | feature | p1 | wi_7R0ECSFJ4EBJ |
| E10.10 | Foreign data wrappers, servers, user mappings, foreign tables, IMPORT FOREIGN SCHEMA | feature | p2 | wi_BNS7RBCX9CQ9 |

- **E10.7** Tests: regress create_function_sql, create_procedure.

- **E10.8** Tests: regress create_type, create_operator, create_cast, create_aggregate, alter_generic, alter_operator.

- **E10.9** Control files, versions, update scripts, extension membership; modules implemented in Loup per decision E00.14. Tests: modules/test_extensions.

- **E10.10** Tests: regress foreign_data.

### E10.s4 · Security (2027-05-31 to 2027-06-29)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E10.11 | Roles, membership, GRANT/REVOKE, default privileges, predefined roles | feature | p1 | wi_931T1KCPKM3J |
| E10.12 | Row-level security and policies | feature | p1 | wi_F8834ENM365V |
| E10.13 | Event triggers | feature | p2 | wi_FPRYB80MR5SS |

- **E10.11** Tests: regress create_role, privileges, init_privs, roleattributes.

- **E10.12** Tests: regress rowsecurity.

- **E10.13** Tests: regress event_trigger, modules/test_ddl_deparse.

### E10.s5 · Utility commands (2027-06-30 to 2027-07-30)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E10.14 | COPY: text, CSV, binary, FROM/TO file and PROGRAM, ON_ERROR, LOG_VERBOSITY | feature | p1 | wi_CSR5C198KB3Y |
| E10.15 | Databases and tablespaces: CREATE DATABASE strategies, templates, ALTER/DROP | feature | p1 | wi_MCKENRWE6Z14 |
| E10.16 | TRUNCATE, LOCK, DISCARD, COMMENT, SECURITY LABEL, misc utility commands | feature | p2 | wi_SZK1R4S5KDHJ |
| E10.17 | Partitioned tables: range/list/hash, routing, attach/detach (CONCURRENTLY), default partitions | feature | p1 | wi_1PDMEWJAFQ4J |

- **E10.14** Upstream: commands/copy*.c. Tests: regress copy, copy2, copydml, copyselect.

- **E10.15** Tests: regress database, tablespace.

- **E10.16** Tests: regress truncate, lock, misc.

- **E10.17** Tests: regress create_table (partitions), alter_table, hash_part, partition_info, indexing.

## E11 Index access methods

2027-04-05 to 2027-09-10 · `wi_N2Y8Y7EXSFXM`

### E11.s1 · B-tree and hash (2027-04-05 to 2027-05-13)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E11.1 | B-tree: deduplication, suffix truncation, skip scan, unique checks, parallel build | feature | p1 | wi_3TAQK8Z8F2RJ |
| E11.2 | Hash indexes | feature | p2 | wi_8R2S0C8MTY6X |

- **E11.1** Upstream: access/nbtree. Tests: regress btree_index, amcheck.

- **E11.2** Upstream: access/hash. Tests: regress hash_index.

### E11.s2 · GiST and SP-GiST (2027-05-14 to 2027-06-22)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E11.3 | GiST framework and built-in opclasses | feature | p1 | wi_5E4Z1JRBZK2R |
| E11.4 | SP-GiST framework and built-in opclasses | feature | p2 | wi_ZMFF7DTBC9ZJ |

- **E11.3** Upstream: access/gist. Tests: regress gist.

- **E11.4** Upstream: access/spgist. Tests: regress spgist.

### E11.s3 · GIN and BRIN (2027-06-23 to 2027-08-01)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E11.5 | GIN with fast update and pending list | feature | p1 | wi_WE7Z0ZVKZN43 |
| E11.6 | BRIN: minmax, minmax-multi, bloom, inclusion | feature | p2 | wi_YPNTDH49CTMC |

- **E11.5** Upstream: access/gin. Tests: regress gin.

- **E11.6** Upstream: access/brin. Tests: regress brin, brin_bloom, brin_multi.

### E11.s4 · Index AM API completeness (2027-08-02 to 2027-09-10)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E11.7 | Index AM API, amvalidate, index-only scan support, opclass options | feature | p1 | wi_KAZVTBBMZY5S |

- **E11.7** Tests: regress create_am, opr_sanity (am checks).

## E12 Server programming: fmgr, SPI, PL/pgSQL

2027-05-03 to 2027-08-27 · `wi_7623BX0H9NWA`

### E12.s1 · Function manager and SPI (2027-05-03 to 2027-06-29)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E12.1 | Function manager: built-in function table, call conventions, SRFs | feature | p1 | wi_WM0MMDJPTZ1F |
| E12.2 | Server Programming Interface (SPI) for Loup-implemented modules | feature | p1 | wi_7TR0A2S4VNRW |

- **E12.1** Upstream: utils/fmgr, funcapi.c. Built-ins dispatched by pg_proc OID.

- **E12.2** Upstream: executor/spi.c.

### E12.s2 · PL/pgSQL (2027-06-30 to 2027-08-27)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E12.3 | PL/pgSQL parser and compiler | feature | p1 | wi_W1Y3QC5GCEXQ |
| E12.4 | PL/pgSQL executor: exceptions, cursors, dynamic SQL, triggers, DO blocks, plpgsql.* settings | feature | p1 | wi_E7T3YF29QN1N |

- **E12.3** Upstream: pl/plpgsql/src/pl_gram.y, pl_comp.c. Exact compile errors.

- **E12.4** Upstream: pl_exec.c. Tests: regress plpgsql, src/pl/plpgsql/src/sql/*.

## E13 Replication and backup

2027-06-07 to 2027-10-22 · `wi_V4Q690E9N21Z`

### E13.s1 · Physical replication (2027-06-07 to 2027-07-22)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E13.1 | Walsender, walreceiver, streaming replication, replication protocol commands | feature | p1 | wi_J1P8PF3X08TZ |
| E13.2 | Replication slots (physical, logical, failover/synced slots) | feature | p1 | wi_H6A4767MVKY7 |
| E13.3 | Hot standby: conflicts, feedback, synchronous replication | feature | p1 | wi_BKC75Z2Q7KWW |

- **E13.1** Upstream: replication/walsender.c, walreceiver*.c, repl_gram.y. Tests: TAP recovery.

- **E13.2** Upstream: replication/slot*.c, logical/slotsync.c.

- **E13.3** Upstream: storage/ipc/standby.c, replication/syncrep.c. Tests: TAP recovery.

### E13.s2 · Logical replication (2027-07-23 to 2027-09-06)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E13.4 | Logical decoding and output plugins (pgoutput, test_decoding) | feature | p1 | wi_3TJSMFZDXRW4 |
| E13.5 | Publications and subscriptions, apply workers, tablesync, conflict handling | feature | p1 | wi_FJ2Q8WC918Z6 |

- **E13.4** Upstream: replication/logical, contrib/test_decoding. Tests: test_decoding suites.

- **E13.5** Tests: regress publication, subscription; TAP src/test/subscription.

### E13.s3 · Backup (2027-09-07 to 2027-10-22)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E13.6 | Base backup (server side), incremental backup, backup manifests | feature | p2 | wi_FDW52D9XVBV5 |

- **E13.6** Upstream: backend/backup. Tests: pg_basebackup, pg_verifybackup TAP.

## E14 Client library and tools in Loup

2027-06-07 to 2027-11-19 · `wi_MQRBH4KHXDDN`

### E14.s1 · libpq (2027-06-07 to 2027-07-09)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E14.1 | libpq client library in Loup | feature | p1 | wi_2XYP9H056X2Q |

- **E14.1** Connection strings/URIs, service files, .pgpass, multi-host/target_session_attrs, SSL, SCRAM, pipelining, COPY, async API. Tests: modules/libpq_pipeline, interfaces/libpq/t.

### E14.s2 · psql (2027-07-10 to 2027-08-11)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E14.2 | psql in Loup: every meta-command and output format | feature | p1 | wi_FCMSMQPVCG32 |

- **E14.2** Upstream: src/bin/psql. \d family queries identical, \pset formats, variables, \if, \gset, \gexec, \crosstabview, tab completion. Tests: regress psql, psql_crosstab, psql TAP. Done when: the regress suite passes with Loup psql.

### E14.s3 · Server administration tools (2027-08-12 to 2027-09-13)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E14.3 | initdb, pg_ctl, postgres command-line options, single-user mode | feature | p1 | wi_Q78FYJQ5TSS6 |
| E14.4 | pg_controldata, pg_resetwal, pg_checksums, pg_waldump, pg_walsummary, pg_archivecleanup | feature | p2 | wi_N755KZKJ3GTF |
| E14.5 | pg_basebackup, pg_receivewal, pg_recvlogical, pg_verifybackup, pg_combinebackup, pg_rewind | feature | p2 | wi_XHZ0DH3MHFEX |

- **E14.3** Tests: src/bin/initdb/t, pg_ctl/t.

- **E14.4** Tests: their TAP suites.

- **E14.5** Tests: their TAP suites.

### E14.s4 · Dump, upgrade and scripts (2027-09-14 to 2027-10-16)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E14.6 | pg_dump, pg_dumpall, pg_restore (plain, custom, directory, tar; parallel) | feature | p1 | wi_MJ4YZJK5WNFT |
| E14.7 | pg_upgrade (scope per decision E00.13) | feature | p2 | wi_PX7KSRAHEP2Z |
| E14.8 | pgbench, createdb/dropdb/createuser/dropuser, vacuumdb, reindexdb, clusterdb, pg_isready, pg_amcheck | feature | p2 | wi_6SM052THEXVZ |

- **E14.6** Tests: src/bin/pg_dump/t.

- **E14.7** Tests: src/bin/pg_upgrade/t.

- **E14.8** Tests: their TAP suites.

### E14.s5 · Test tools in Loup (2027-10-17 to 2027-11-19)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E14.9 | pg_regress and isolationtester in Loup, retiring the C reference tools | feature | p2 | wi_SPDSWZEC6PDV |

- **E14.9** Done when: every suite gives identical verdicts with the Loup tools and the C reference tools are no longer needed.

## E15 Contrib modules

2027-07-05 to 2027-12-31 · `wi_F3X1HAAYHMQS`

### E15.s1 · Introspection and monitoring modules (2027-07-05 to 2027-09-02)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E15.1 | pg_stat_statements, auto_explain, pg_buffercache, pg_prewarm | feature | p1 | wi_ZRJZFQ17NERV |
| E15.2 | pageinspect, pgrowlocks, pgstattuple, pg_visibility, pg_freespacemap, pg_walinspect, pg_logicalinspect, pg_surgery, amcheck | feature | p2 | wi_JW5GTW699DPP |
| E15.8 | pg_plan_advice, pg_stash_advice, pg_overexplain | feature | p2 |  |

- **E15.1** Tests: contrib suites.

- **E15.2** Tests: contrib suites.

- **E15.8** Tests: contrib suites, src/test/modules/test_plan_advice.

### E15.s2 · Type and function modules (2027-09-03 to 2027-11-01)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E15.3 | hstore, ltree, citext, cube, seg, isn, intarray, earthdistance | feature | p2 | wi_QDK06QNRH36Y |
| E15.4 | pg_trgm, fuzzystrmatch, unaccent, dict_int, dict_xsyn, btree_gin, btree_gist, bloom | feature | p2 | wi_12SABS9T7NZG |
| E15.5 | pgcrypto, uuid-ossp, tablefunc, tcn, lo, tsm_system_rows, tsm_system_time, xml2, intagg | feature | p2 | wi_CCG3QHREVNXY |

- **E15.3** Tests: contrib suites.

- **E15.4** Tests: contrib suites.

- **E15.5** pgcrypto on Loup crypto packages. Tests: contrib suites.

### E15.s3 · Integration and operations modules (2027-11-02 to 2027-12-31)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E15.6 | postgres_fdw, dblink, file_fdw | feature | p1 | wi_R1ZWJDFZ1MSJ |
| E15.7 | passwordcheck, auth_delay, basic_archive, basebackup_to_shell, sslinfo, sepgsql, oid2name, vacuumlo | feature | p3 | wi_WPR1PJSH8JFR |

- **E15.6** Built on the Loup libpq (E14.1). Tests: contrib suites.

- **E15.7** Tests: contrib suites.

## E16 Procedural languages beyond PL/pgSQL

2027-09-06 to 2028-02-25 · `wi_JHSV5FH4F9AP`

### E16.s1 · Embedded-interpreter strategy (2027-09-06 to 2027-11-30)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E16.1 | Design: hosting Python, Perl and Tcl interpreters from a Loup server | task | p2 | wi_RC78QTYWS017 |

- **E16.1** Depends on decision E00.14. Options: a narrow, capability-gated host seam per interpreter, or out-of-process interpreters. Done when: design.md approved.

### E16.s2 · PL/Python, PL/Perl, PL/Tcl (2027-12-01 to 2028-02-25)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E16.2 | PL/Python (plpython3u) | feature | p3 | wi_77V5WSWVA58Y |
| E16.3 | PL/Perl (plperl, plperlu) | feature | p3 | wi_1PQVGP2BAAA4 |
| E16.4 | PL/Tcl (pltcl, pltclu) | feature | p3 | wi_PDKWGGXS84XZ |
| E16.5 | Transforms: hstore_plpython, jsonb_plpython, ltree_plpython, bool_plperl, hstore_plperl, jsonb_plperl | feature | p3 | wi_S48QJ1NMR4XJ |

- **E16.2** Tests: src/pl/plpython suites.

- **E16.3** Tests: src/pl/plperl suites.

- **E16.4** Tests: src/pl/tcl suites.

- **E16.5** Tests: contrib transform suites.

## E17 Compatibility campaign: every upstream suite at 100%

2027-08-02 to 2028-04-28 · `wi_J2328TNNQHC1`

### E17.s1 · Core regression and isolation (2027-08-02 to 2027-10-07)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E17.1 | Core regression suite at 100% (parallel_schedule) | task | p1 | wi_0863J2G1J0XV |
| E17.2 | Isolation suite at 100% | task | p1 | wi_969AHN75HFNN |

- **E17.1** Track per-test status in tests/compat; every failure becomes a bug item in its subsystem's epic.

- **E17.2** src/test/isolation, every spec and permutation.

### E17.s2 · TAP and module suites (2027-10-08 to 2027-12-14)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E17.3 | TAP suites at 100%: recovery, subscription, authentication, ssl, kerberos, ldap, src/bin/*/t | task | p1 | wi_HS2WAFJQXKC8 |
| E17.4 | src/test/modules at 100% (test_* extensions reimplemented in Loup) | task | p2 | wi_JJARZ4CNDYKK |

- **E17.3** Run through the TAP harness (E00.10) with the Loup initdb/pg_ctl/postgres; every failure becomes a bug item in its subsystem's epic.

- **E17.4** Test-only modules (test_decoding, test_regex, test_rbtree, injection_points, ...) are rewritten in Loup so their suites run.

### E17.s3 · Extensions, PLs and translations (2027-12-15 to 2028-02-20)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E17.5 | contrib and PL suites at 100% | task | p1 | wi_2S9A275MMPZ1 |
| E17.6 | Message translations (NLS): identical translated messages for lc_messages | feature | p3 | wi_4HJQRZDNNRGB |

- **E17.5** contrib/*/sql+expected+t and src/pl/*/sql+expected; every failure becomes a bug item in E15/E16/E12.

- **E17.6** Upstream .po files; error text must match per locale.

### E17.s4 · Hardening and performance (2028-02-21 to 2028-04-28)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E17.7 | Differential fuzzing campaign against the reference server | task | p2 | wi_18M85TWGB2Z9 |
| E17.8 | [Fix A1] Memory-safety and robustness audit | task | p2 | wi_1Q080S5XW4XJ |
| E17.9 | Performance parity: pgbench, TPC-B/TPC-H style workloads within an agreed factor of upstream | task | p2 | wi_ZGMMH343JF0N |

- **E17.7** SQLsmith-style generated queries compared with E00.12; every divergence filed.

- **E17.8** No unsafe regions in server code without review; fuzz every type input function and the protocol parser. Done when: fuzzers run clean for a set budget.

- **E17.9** Profile and fix the top hot spots per subsystem.

## E18 Optional improvements: storage and transactions (opt-in)

2027-10-04 to 2028-05-26 · `wi_VKWMN2ZES9GX`

### E18.s1 · Transaction IDs and vacuum (2027-10-04 to 2028-01-29)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E18.1 | [Optional B1] 64-bit transaction IDs internally; no wraparound, no freezing | feature | p2 | wi_7AN1SY55FHVR |
| E18.2 | [Optional B2] Smarter autovacuum scheduling | feature | p3 | wi_TGKWNG98J0EK |
| E18.3 | [Optional B2] Undo-log table access method (non-default) | feature | p4 | wi_8VWQMZ1PTCNN |

- **E18.1** SQL-visible xid stays 32-bit (epoch-split like xid8); age()/relfrozenxid semantics preserved in default mode. Gated by decision E00.13.

- **E18.2** Internal scheduling driven by measured bloat and XID age; same GUCs and default-visible counters.

- **E18.3** A zheap-style AM selectable with CREATE TABLE ... USING; heap stays default.

### E18.s2 · Write amplification and storage limits (2028-01-30 to 2028-05-26)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E18.4 | [Optional B3] Reduce index write amplification on non-HOT updates (non-default) | feature | p3 | wi_YXJPRWG6S21B |
| E18.5 | [Optional B8] Wider TOAST value identifiers and larger value limits | feature | p3 | wi_19TECQ29RH46 |
| E18.6 | [Optional B7] Versioned, self-describing on-disk format for in-place major upgrades | feature | p3 | wi_8E2WJA399C5W |

- **E18.4** Opt-in per table; visible only through pageinspect-level tools.

- **E18.5** Gated by decision E00.13.

- **E18.6** Gated by decision E00.13.

## E19 Optional improvements: operations (opt-in)

2027-11-01 to 2028-06-30 · `wi_53PEQ4VE08B7`

### E19.s1 · High availability (2027-11-01 to 2028-01-20)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E19.1 | [Optional B4] Built-in consensus-based failover | feature | p3 | wi_P7K0M06MENDV |

- **E19.1** Configured outside SQL; replication views and functions unchanged by default. Replaces Patroni+etcd setups.

### E19.s2 · Plan stability (2028-01-21 to 2028-04-10)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E19.2 | [Optional B5] Plan baselines and hints under a loup. prefix | feature | p3 | wi_7JVXJ2DT5CSJ |

- **E19.2** Off by default; default planning and EXPLAIN output stay identical.

### E19.s3 · Logical replication of DDL (2028-04-11 to 2028-06-30)

| Key | Item | Tag | Priority | Board id |
| --- | --- | --- | --- | --- |
| E19.3 | [Optional B6] Opt-in DDL replication for publications | feature | p3 | wi_5PE6203DNJPX |

- **E19.3** Default publication/subscription view output unchanged.
