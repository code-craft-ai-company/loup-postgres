# Current work — 2026-12-05

## NOW
- Committed on main. Server: protocol v3 startup matches reference 19.0; psql connects; every query is lexed and
  parsed: lexical/syntax errors and scanner NOTICEs match the reference byte for byte
  (`tests/harness/diff_psql.sh tests/compat/wire/syntax-errors.cases`); valid statements return 0A000.
  Scoreboard: regress 0/243, isolation 0/139 (reference 243/243, 139/139).
- Parallel agents in worktrees (`.claude/worktrees/`, branches `worktree-agent-*`); the lead reviews, merges with
  --no-ff, runs `loup test --strict tests/unit` + `tools/build.sh` on main, resolves the Link-AI item, removes the worktree:
  - E09.3 numeric + money (in progress; moving onto the new fmgr)
  - E09.7/E09.8 date/time types + time-zone library (in progress)
  - E09.2 follow-up: pure-Loup libm matching glibc bit for bit on the native lane (in progress)
  - E02.3/E02.4 gram.y semantic actions → raw parse trees, diffed against debug_print_raw_parse (in progress)
  - E09.2 float4/float8 with Ryu output (in progress)
  - E12.1 fmgr merged: Datum = int word + enum for by-ref values, NULL flag apart; generated fmgrtab by pg_proc OID
    (468 of 3,149 internal functions implemented); fmgroids identical (3,415). Catalog store not yet on the new Datum.
  - E09.1 bool/int2/int4/int8/oid: merged 008a2ea.
  - E09.4 text/varchar/char/name/"char" + string functions: merged (10,884 reference cases, native = interpreted).
    Value types to unify before the executor: builtins' VarDatum vs catstore's Datum.
  - E09.2 float4/float8: merged (Ryu output, correctly rounded input, 26,927 reference cases). Native math functions
    still differ from glibc (follow-up running).
  - E02.6 node types merged: gen_node_support outputs byte-identical; 874 catalog/logged trees round-trip natively.
  - E02.3/E02.5 grammar engine merged: bison's tables (verified 3 ways), syntax errors = reference on 46,469
    regress queries + 200,000 mutations; semantic actions pending (need E02.6 nodes).
  - E02.1/E02.2 lexer + keywords: merged (all scan.l errors, 499 pg_get_keywords rows identical).
  - E03.2/E03.4 slice: catalog store + syscache/namespace lookups merged; bootstrap catalogs = reference row for row.
  - E03.1 genbki port: merged; all 70 genbki outputs byte-identical to upstream.
- Link-AI: workspace paired (`tc-app-server:loup-postgresql`); bot `loup-postgres:lead` enrolled, lead of project
  `loup-postgres`, avatar dynamo. `#coordination` = ch_7Y75DKG7FX6Y, kickoff posted (msg_8R23S11SC813). Stop hook in
  `.claude/settings.json` writes an auto checkpoint each turn. Each session: `persona claim`, then one `monitor` in the background;
  `persona release` + `lead release` when it ends.
- Open (maintainer): on-disk / WAL compatibility with real PostgreSQL 19.0 (`specs/postgresql-improvements.md`).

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
7. `loup build` cache misses edits to imported modules outside the package: status/loup-asks/build-cache-external-imports.md.
6. Calling a fn-typed struct field on a value from `opt!` does not lower natively: status/loup-asks/fn-field-call-after-force-unwrap.md.

## OPEN INVESTIGATIONS
- Native leak of ~64 B per texteq call, traced by the fmgr agent to pg_newlocale_from_collation (Ok(PgLocale) in a
  Result, matched with an unused binding). A stand-alone repro of that shape does NOT leak
  ($LOUP_PG_SCRATCH/lead/leak/pkg). Likely fix regardless: cache one PgLocale per collation as upstream does.

## NEXT
1. Merge lexer / catalog / float branches as they finish.
2. Grammar semantic actions (gram.y → parse nodes) once tables + nodes land; then parse analysis E02.7/E02.8.
3. E09.3 numeric, E09.4 text/varchar/char; E06 executor + E05 planner minimum to run `SELECT 1` → pg_regress past setup.
4. E01.7 extended query protocol; E00.10 TAP runner; E00.11 scoreboard posting; E00.15 regress.so helpers.
