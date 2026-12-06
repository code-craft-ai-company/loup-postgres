# Current work — 2026-12-05

## NOW
- Project scaffold: directory tree created (mirrors PostgreSQL `src/`). Git initialised, nothing committed.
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
6. Calling a fn-typed struct field on a value from `opt!` does not lower natively: status/loup-asks/fn-field-call-after-force-unwrap.md.

## NEXT
1. Person accepts roadmap rm_RQ350PHWXCFM in Link-AI → `python3 tools/roadmap/build_roadmap.py --link`.
2. E01.6 + E01.2: accept loop + startup/simple-query protocol in Loup, so `run_regress.py --target loup` can connect.
3. E00.10 isolation/TAP runners; E00.11 scoreboard posting; E00.15 regress.so helpers in Loup.
4. E02.1 lexer.
