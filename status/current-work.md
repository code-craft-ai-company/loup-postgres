# Current work — 2026-12-05

## NOW
- Committed on main. The server runs table-free SQL end to end (parse → analyze → plan → execute) over the wire,
  byte-identical to the reference on tests/compat/wire/{select-basics (1,633), types-session (23), syntax-errors (21)}.cases
  (`tests/harness/diff_psql.sh`). Transaction blocks, savepoints, SET/SHOW/RESET over 426 generated GUCs.
  Scoreboard: regress 0/243 (pg_regress stops at DROP DATABASE: needs storage), isolation 0/139.
  SELECT 1: 0.60 ms/query (reference 0.19); server RSS grows ~33 KB/query (Loup Result-payload release, below).
- Parallel agents in worktrees (`.claude/worktrees/`, branches `worktree-agent-*`); the lead reviews, merges with
  --no-ff, runs `tools/test.sh` + `tools/build.sh` + the wire corpora (+ native checks) on main, resolves the board
  item, removes the worktree. RAM: 15 GB; server build peaks 6.2 GB → at most 3 agents, each waits for 7 GB available.
  Merged: lexer, grammar (raw trees identical), nodes, catalogs, errcodes, fmgr (1,033/3,149 builtins), types
  (bool/int/oid, float + libm, text family, numeric/money, date/time + zones, arrays, reg*, bytea/bit/varbit/uuid),
  parse analysis (87% of 31,999 regress queries identical natively), planner core (table-free + function/VALUES scans,
  identical costs), executor (Result/ProjectSet/Values/Function/Subquery scans, Limit, Sort, Agg plain+sorted, Append,
  SeqScan over catalogs, SubPlans, array steps), server query path, native memory fixes (`tools/leakcheck.sh`).
- Running (wave 6): json/jsonb (E09.15); planner 2 (sublinks/SubPlans, outer joins, set ops, CTEs, SQL-function
  inlining, LATERAL); storage core in memory (exact 8 KB heap page layout, heap AM, xids/CLOG/snapshots/visibility).
- Storage decision split: the heap PAGE LAYOUT must be upstream's regardless (ctid, seq-scan order, relpages → plan
  costs are client-visible), so it is built now, held in memory behind smgr. Only persistence (file bytes, WAL bytes,
  i.e. reading upstream data dirs / pg_waldump / replicating with upstream) waits for the user's decision.
- Session state for functions: date/time settings and FmgrSession (catalogs, search_path, bytea_output) live in
  "running session" slots installed per statement (statements don't yield). Revisit if statement execution ever awaits.
- Waiting on the user: on-disk/WAL compatibility (blocks E04 storage, CREATE TABLE, pg_regress); filing Loup asks.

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
18. Native ICE E_OWN_UNKNOWN_TYPE on a Path carried across loop iterations (planner adjust_paths_for_srfs; worked
   around with a recursive helper): status/loup-asks/loop-carried-path-retain.md.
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
