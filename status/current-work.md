# Current work — 2026-12-05

## NOW
- Committed on main. Server: protocol v3 startup matches reference 19.0; psql connects; every query is lexed and
  parsed: lexical/syntax errors and scanner NOTICEs match the reference byte for byte
  (`tests/harness/diff_psql.sh tests/compat/wire/syntax-errors.cases`); valid statements return 0A000.
  Scoreboard: regress 0/243, isolation 0/139 (reference 243/243, 139/139).
- Parallel agents in worktrees (`.claude/worktrees/`, branches `worktree-agent-*`); the lead reviews, merges with
  --no-ff, runs `tools/test.sh` + `tools/build.sh` (+ native checks) on main, resolves the Link-AI item, removes the worktree.
  Running (wave 3, each verified against the reference's debug_print_parse / debug_print_plan / results):
  - E09.10 arrays (ADT + executor ScalarArrayOp/ArrayExpr/subscripting)
  - E01.6 server query path: raw_parser → analysis → planner → executor in exec_simple_query, xact block states,
    SET/SHOW/GUC table, catalog bootstrapped once per postmaster; tests/compat/wire/select-basics.cases
  - E09.14 reg* types + E09.5 bytea/bit/varbit/uuid (input functions that stop ~1,500 analysis queries)
  RAM: 15 GB total; native builds peak 5-6 GB → at most 3 agents, each waits for 7 GB available before building.
  Merged so far: parse analysis (E02.7/E02.8: 81.9% of 31,999 regress queries give the reference's Query tree or
  error natively; most of the rest need type input functions: jsonb, regclass, arrays, json, bytea, tsvector...; SQL/JSON
  not ported; system views missing; var.c for the parser is optimizer/util/vars_parser.loup, the planner's is vars.loup),
  native memory fixes (parse flat, texteq 0 B/call, catcache lookups 0 B/call; `tools/leakcheck.sh`; numeric/datetime/
  float/bootstrap still grow: Loup disables Result payload release program-wide — native-result-payload-release-disabled.md),
  planner core (1,408/2,744 regress plans identical incl. costs; native = interpreted after the
  typed-unwrap workaround; native runner build peaks at 4.9 GB — watch the server build), executor (E07.1/E07.2: 172/204 reference plans identical natively; rest = missing catalog rows,
  functions, arrays, joins, Unique), lexer, grammar (tables + all actions: raw trees identical), node types, catalog generator + store,
  errcodes, fmgr (one Datum, fmgrtab by OID), types: bool/int/oid, float4/8 (+ pure-Loup libm), text family,
  numeric/money, date/time + time zones.

## Loup asks to file (Loup → `loup` repo issues / Link-AI liaison with loup:lead)
1. libOS lane use-after-free: `bytesFromInts(self.data)` returns bytes sharing a class field's list; when the object is
   released (loop iteration end), the bytes read freed memory. Repro: OutMsg.finish() before the copy workaround
   (source/backend/libpq/pqformat.loup). 1.36.0, `loup build --runtime libos`.
2. net.tcp: Unix-domain socket endpoints ("not supported by this host yet") and IPv6 — PostgreSQL clients default to a
   Unix socket in /tmp; until then the server listens on 127.0.0.1 only.
3. Stage0 native build cannot lower net.tcp; the C-companion route of `loup build` cannot lower runtime.entropy().
4. Native `args()` excludes argv[0]; only `executablePath()` (symlink-resolved) is available.
5. `bnot` of INT64_MIN throws under `loup run` (Stage0 correct): status/loup-asks/bnot-int64-min.md.
8. Module-level `let` initialised from an imported const sees None: status/loup-asks/module-let-imported-const.md.
9. `list.reverse()`, `list[int].join()`, `byteLength()` on a matched Option[string] don't lower natively: status/loup-asks/native-unlowered-list-string-methods.md.
10. core.math pow inexact / libOS math inaccurate / float32 widening under reinterpret: status/loup-asks/core-math-pow.md,
   libos-core-math-accuracy.md, reinterpret-widened-float32.md.
11. Native: objects in a generic class's list[V] never freed; `as`-narrowed values pushed to a list not retained:
   status/loup-asks/native-generic-list-leak.md, native-downcast-not-retained.md.
12. A user class named List/Array/Dict/Tuple/Map is miscompiled natively: status/loup-asks/native-class-named-list.md.
13. Interpreter resolves a local named `D` in `D | H` as a type: status/loup-asks/interp-local-named-D-bor.md.
14. Inherited field read through an aliased class import fails natively (E_OWN_UNKNOWN_TYPE): status/loup-asks/inherited-field-of-aliased-import.md.
15. libOS over-releases a Path still referenced (planner native unusable): status/loup-asks/libos-path-over-release.md.
16. Built-in `Result` shadows an imported class named Result: status/loup-asks/imported-class-named-result.md.
17. Native leak/over-release family: native-result-payload-release-disabled.md (most important), native-same-name-function-leak.md,
   native-struct-field-method-arg-leak.md, native-downcast-call-result-leak.md, native-for-over-call-result-field-leak.md,
   native-returned-call-list-literal-leak.md, native-closure-capture-leak.md, native-list-element-store-leak.md,
   native-reassign-some-upcast.md, native-untyped-let-cast-reassigned.md.
7. `loup build` cache misses edits to imported modules outside the package: status/loup-asks/build-cache-external-imports.md.
6. Calling a fn-typed struct field on a value from `opt!` does not lower natively: status/loup-asks/fn-field-call-after-force-unwrap.md.

## OPEN INVESTIGATIONS
- Native per-call growth in every fmgr function returning a by-reference Datum (numeric ~2.4 KB/case): loup-llvm turns
  off Result payload release program-wide once any function trips its analysis
  (status/loup-asks/native-result-payload-release-disabled.md). Needs a Loup fix; our side cannot avoid the
  `Ok(n) => Datum.Numeric(n)` shape. 85 same-named top-level functions remain (tools/leakcheck/dupfuncs.py) — rename
  when touched (same-name functions disable release for their callers).
- Wall clock: `system.time.realtimeNs()` works interpreted and natively on libOS (runtime.clock is interpreted-only);
  tcop/simple_query.loup GetCurrentTimestamp() feeds now() / statement_timestamp() / 'now' (verified on the native server).

## NEXT
1. Merge lexer / catalog / float branches as they finish.
2. Grammar semantic actions (gram.y → parse nodes) once tables + nodes land; then parse analysis E02.7/E02.8.
3. E09.3 numeric, E09.4 text/varchar/char; E06 executor + E05 planner minimum to run `SELECT 1` → pg_regress past setup.
4. E01.7 extended query protocol; E00.10 TAP runner; E00.11 scoreboard posting; E00.15 regress.so helpers.
