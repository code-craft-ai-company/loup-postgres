# Just completed — 2026-12-05

- **E00.1** Loup Lite 1.36.0 installed in `~/.loup` (`--no-modify-path`, checksum verified against the release's SHA256SUMS);
  `tools/env.sh` pins it and sets `LOUPPATH`. A scaffolded hello-world builds native and runs.
- **E00.2** `loup-postgresql.lppkg` + `source/backend/main/main.lphc` + `source/common/pg_version.loup`; `tools/build.sh`
  builds `build/postgres`. `postgres --version` / `-V` print `postgres (PostgreSQL) 19.0`. `postgres --help` is byte-identical
  to upstream: checked by compiling upstream `help()` from `third_party/postgresql-19.0/src/backend/main/main.c` alone
  (`_()` = identity, USE_SSL defined, PACKAGE_* from configure.ac) and diffing the outputs.
  Known deviation: progname comes from the resolved executable path, not argv[0].
- Link-AI roadmap: goal + 20 epics + 75 segments + 201 work items built from `tools/roadmap/roadmap_data.py`.
- **E00.5** `tools/fetch-upstream.sh`: PostgreSQL 19.0 source fetched + sha256-verified into `third_party/postgresql-19.0`.
- **E00.6** `tools/vendor_tests.py`: 3,196 upstream test files vendored verbatim into `tests/upstream/` at upstream paths
  (243 regress tests in parallel_schedule, 139 isolation tests, 301 TAP scripts, 599 SQL files, 57 contrib modules);
  `--check` verifies them against `tests/upstream/MANIFEST`.
- **E00.7 / E00.8** `tools/build-reference.sh`: reference PostgreSQL 19.0 (server + all client tools + pg_regress,
  isolationtester) built into `third_party/pg-ref` in ~4 min; bison/flex/m4 unpacked from Ubuntu .debs, no root.
- **E00.9** `tests/harness/run_regress.py`: upstream pg_regress (installcheck mode) against any server; scoreboard JSON in
  `tests/compat/`. Validated: reference 19.0 passes 243/243 in 20 s.
- Docs: PostgreSQL 19.0 manual as 1,063 markdown pages in `docs/postgresql-19/`; 105 upstream design READMEs + errcodes in
  `specs/upstream-design/`; `docs/external-specs.md` (links only).
- Link-AI: roadmap rm_RQ350PHWXCFM accepted; all 202 items linked to segments.
- **E01.6 (slice)** task-per-connection postmaster, protocol v3 startup (SSL/GSS 'N', cancel, 3.2 negotiation,
  32-byte keys, auth-then-FATAL order with upstream F/L/R), simple-query framing; upstream psql connects. Golden:
  `tests/compat/wire/reference-startup.txt`.
- **E00.10 (part)** isolation suite in `run_regress.py --suite isolation`: reference 139/139 in 33 s.
- **E09.1** bool/int2/int4/int8/oid (+int2vector/oidvector): I/O, operators, casts, in_range; result-or-ErrorData
  API for soft errors; 10,043 reference-derived expectations (`tests/harness/tools/diff_types.py`). Merged 008a2ea.
- **E03.1** `tools/catalog/genbki.py` (port of genbki.pl + Catalog.pm): all 70 outputs (postgres.bki, schemapg.h,
  system_fk_info.h, syscache_*.h, system_constraints.sql, 64 pg_*_d.h) byte-identical to upstream; 1,334 OID constants
  equal. Loup data in `source/backend/catalog/generated/` (95 modules, 10,812 bootstrap rows as one string per row,
  1.34 MB); `--check` detects stale files. The Loup data re-renders postgres.bki byte for byte.
- **E02.1/E02.2** lexer (`source/backend/parser/scan.loup`, `parser.loup` lookahead filter), keyword table generated
  from kwlist.h with bison token numbering (527 codes = reference gram.h), `pg_get_keywords()` identical (499 rows).
  Every scan.l error checked against the reference (SQLSTATE, message, hint, position, location). All 244 regress .sql
  files lex identically interpreted and native (780,771 tokens; native 0.9 s).
- **E03.2/E03.4 (slice)** in-memory catalog store (`source/backend/catalog/catstore.loup`, `catboot.loup`): after
  bootstrap all 64 catalogs (12,788 rows) equal a bootstrap-only reference cluster column for column (except on-disk
  relpages/relallvisible/relallfrozen); syscache/lsyscache/namespace lookups; shared immutable versions + per-transaction
  overlay (fix A5 design, `specs/catalog-store.md`). Native bootstrap 0.33 s, 50 MB. Post-bootstrap initdb SQL rows need
  the executor.
- `tools/errcodes/gen_errcodes.py`: all 269 SQLSTATEs in `backend.utils.errcodes`, identical to upstream errcodes.h.
- **E09.2** float4/float8 (`source/backend/utils/adt/float.loup`): Ryu shortest output (d2s/f2s), strtod/strtof
  with direct decimal→binary32 rounding, %g output for extra_float_digits <= 0, all float.c errors with upstream
  locations; 26,927 reference-derived cases (outputs at extra_float_digits 1, 0, -15, 3, -1, -5). Native lane: all
  pass except math functions (Loup's native libm; follow-up agent porting exact implementations).
- **E02.3/E02.5 (engine)** `source/backend/parser/gram.loup` runs bison 3.8.2's tables for gram.y (verified equal to an
  independent LALR(1) build, bison's XML report and the reference gram.c: 6,574 states, 3,477 rules); syntax errors,
  positions and statement splitting identical to the reference on 46,469 regress queries and 200,000 mutations
  (`tests/harness/tools/diff_syntax.py`). Native parse ~0.16 ms for a 26-token query.
- Server parses every simple query: lexical/syntax errors and scanner NOTICEs over the wire identical to the reference
  (`tests/harness/diff_psql.sh`, 21 cases).
- **E09.4** text, varchar(n), char(n), name, "char" and the string functions (format(), quoting, md5, padding/trim,
  case mapping under C, ...) with collation-OID-aware comparisons (C/POSIX/default now); 10,884 reference-derived cases
  pass interpreted and native. Open: send/recv, hashing, LIKE/regex, array-returning functions.
- **E02.6** `tools/nodes/gen_node_support.py` (port of gen_node_support.pl): all 11 upstream outputs byte-identical;
  Loup node classes (upstream field names, NodeList, Bitmapset, value nodes) with one generated `walk` per node driving
  nodeToString/stringToNode/copyObject/equal; 874 pg_node_tree / debug_print trees (248 node types) round-trip byte for
  byte natively. Server build with nodes linked: ~104 s, ~990 MB peak.
- `tools/test.sh` (parallel unit tests, `--quick` ~30 s, full ~2 min).
- **E12.1** function manager (`source/backend/utils/fmgr/{datum,fmgrapi,fmgr}.loup`): one Datum (by-value int word,
  by-ref enum, NULL flag apart — chosen by native benchmark), generated `fmgrtab` by pg_proc OID replacing the per-type
  tables (`tools/fmgr/gen_fmgrtab.py --check/--report/--verify-fmgroids`), fmgroids identical to upstream (3,415),
  soft errors via InputFunctionCallSafe, value-per-call SRFs (generate_series int4/int8). `specs/fmgr.md`.
- **E09.2 follow-up** pure-Loup libm (`source/port/`, licences in `source/port/LICENSES.md`): both lanes identical; 15/23
  functions bit-exact with glibc 2.43; sin/cos/tan/asin/acos/atan/atan2 correctly rounded (differ from glibc's LGPL IBM
  code on 0.01-0.2% of inputs, 1 ulp); cbrt differs on ~51% (glibc's is not correctly rounded). `tools/native_test.sh`.
- **E02.3/E02.4/E02.5** all 3,476 gram.y actions translated by `tools/gram/gen_actions.py` (0 overrides);
  `raw_parser()` trees byte-identical to debug_print_raw_parse on 246,672 queries incl. all action errors.
- **E09.3** numeric + money: 27,657 reference cases natively (`tools/numeric_native_check.sh`).
- **E09.7/E09.8** date/time types + src/timezone port: 83,998 reference cases natively (`tools/datetime/check.sh`);
  zone files from the reference install for now (`specs/timezone.md`).
- **E07.1/E07.2** executor (`source/backend/executor/`): slots, EState/ExprContext, ExprState step interpreter, Result,
  ProjectSet, ValuesScan, FunctionScan, SubqueryScan, Limit, Sort (PG19 radix/quick/bounded-heap order), Agg (plain,
  sorted), Append, SeqScan over the catalog store (`access/table/tableam.loup`), SubPlan/initplans, printtup. Runs the
  reference's PlannedStmts: 172/204 identical natively (`tests/harness/tools/diff_execute.py`). ~1 µs/row executor-only.
- **E08 (core)** planner (`source/backend/optimizer/`): standard_planner → createplan → setrefs, eval_const_expressions
  through fmgr, costsize/clausesel/selfuncs; 1,408/2,744 regress-corpus plans byte-identical incl. costs (all table-free;
  `tests/harness/tools/diff_plan.py`). Not yet: joins, pathkeys/sort, aggregates, set ops, CTEs, sublinks, subquery
  pull-up, ProjectSet, windows, catalog scans (need preprocess_relation_rtes + stats), EXPLAIN.
- **E02.7/E02.8** parse analysis (`source/backend/parser/analyze.loup`, parse_*.loup, nodes/nodeFuncs.loup):
  25,825 identical Query trees + 369 identical errors of 31,999 regress queries natively
  (`tests/harness/tools/diff_analyze.py`, checker `tests/harness/tools/analyze_check.lpscr`); ~850 queries/s native.
  Merge note: both analysis and planner ported var.c/tlist.c; tlist.loup kept the planner's (superset), the analysis
  var.c port became `optimizer/util/vars_parser.loup` (over nodeFuncs' walkers) — unify the walker families later.
- **Native memory**: parser leaks fixed (flat over 5 passes of 3,000 statements), PgLocale cached per collation (texteq
  0 B/call), catcache/syscache lookups 0 B/call; `tools/leakcheck.sh [parse backend numeric datetime float]`; 10 Loup asks.
- **E09.10 arrays**: Datum.Array (two lanes, boxed ref lane for a Loup bug), array I/O over any element type, operators,
  functions, array_agg, executor ScalarArrayOp/ArrayExpr/ArrayCoerce/SubscriptingRef; 176/176 reference cases.
- **E09.14 / E09.5**: reg* types (search-path lookups, to_reg*), bytea (hex/escape, encode/decode, sha2), bit/varbit,
  uuid; 8,196/8,196 reference cases (`tools/bytea/check.sh`); diff_analyze 26,194 → 27,857 identical.
- **E01.6 server query path** (`source/backend/tcop/simple_query.loup`, `utility.loup`, `access/transam/xact.loup`,
  `utils/misc/guc*.loup` generated from guc_parameters.dat): exec_simple_query semantics, implicit blocks, TBLOCK
  states, SET/SHOW/RESET/DISCARD, catalog bootstrapped once per postmaster (~2.1 s) and shared; wall clock from
  `system.time.realtimeNs()`; responses sent in one write (avoids a 40 ms delayed-ACK stall per query).
- **E09.6 regex + LIKE + aggregate support**: Spencer engine port (`source/backend/regex/`), regexp.c functions, LIKE/
  ILIKE/SIMILAR TO, 62 aggregate transition/final/inverse functions (internal states as handles released by Agg);
  fmgr 1,158/3,149; test_regex 694 + diff_regex 29,632 + diff_aggs 1,955 cases identical natively (`tools/regex/check.sh`).
- **Regex/LIKE native speed**: the old bench timed a constant-folded reference; per row, regex is now 1.7-5× the reference
  (compile 14×: spread over the whole compiler), LIKE 3.3×. Matcher state + DFAs kept per compiled regex, ASCII subjects
  scanned in place, epoch-based DFA state resets. Numbers in specs/fmgr.md; ask native-per-call-object-costs.md.
- **E08 planner (wave 5)**: relations + catalog stats, index/bitmap paths and plans (helper), parameterized nestloops,
  Memoize, pull-up of subqueries/VALUES, aggregates (plain/sorted/hashed), GROUP BY/HAVING, DISTINCT, window functions,
  ordered aggregates; 8,322/15,328 corpus plans identical (corpus now includes catalog queries and per-test SETs).
- **E07 executor nodes (wave 5)**: NestLoop, MergeJoin, HashJoin (multi-batch), Material, Agg all modes + grouping sets,
  WindowAgg (all frames, run conditions), Unique, Group, SetOp, RecursiveUnion/WorkTableScan, CteScan, MergeAppend,
  IncrementalSort, abbreviated keys + HyperLogLog abort; diff_execute 542/593 (rest: builtins, catalog content).
  tests/compat/wire/planner.cases 35/35 identical through the server (joins, aggregates, windows end to end).
