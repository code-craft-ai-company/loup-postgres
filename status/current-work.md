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

## Loup asks
Filed on Link-AI as asks of project `loup` (user approved 2026-12-06): see status/loup-asks/FILED.md for ask IDs.
25 open (the per-project cap); 13 pending, filed as answers come in (one needs splitting: over 8,000 chars).
Not yet written up as repro files: net.tcp Unix-domain sockets and IPv6; argv[0] unavailable; Stream.writeAll sends
part by part and libOS has no TCP_NODELAY (40 ms delayed-ACK stall per response unless buffered).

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
