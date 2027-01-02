# Current work — 2027-01-02

## Wave 17a (2027-01-02, cloud session, same branch)
- status/wave17a-notes.md: idle connections (E01.3), Kerberos (E01.13). Open: E17.7, E17.8 (fuzzing, robustness), E17.9
  (speed).

## Wave 16a (2027-01-01, cloud session, same branch)
- status/wave16a-notes.md: PL/Tcl (E16.1, E16.4).
- status/wave16b-notes.md: PL/Perl (E16.3).
- status/wave16c-notes.md: PL/Python (E16.2) and the transforms (E16.5). Next: E17 (see wave14opq-notes.md).

## Waves 14o, 14p, 14q and autovacuum (2026-12-31, cloud session, same branch)
- status/wave14opq-notes.md: written here by the user's decision, merged to main. Now open: E17.3 (TAP suites), E17.4
  (module suites), E17.7 and E17.8 (fuzzing, robustness), E17.9 (speed).
- Standard check of a build from now on: upstream's whole parallel_schedule against a cluster with a data directory, with
  autovacuum off and on, and the suites of src/test/modules.

## Wave 15d (2026-12-28, cloud session, same branch)
- status/wave15d-notes.md: the toolchain is Loup's main, SIMD, incremental builds, faster scans, sorts and index
  builds; upstream's TAP suites, suite by suite; scoreboard tests/compat/regress-each-2026-12-30.txt (190 of 232 files
  identical).
- Finished on this branch: roadmap items E01.2, E01.10, E01.11, E01.14-E01.16, E06.1-E06.6, E08.6, E09.17, E09.19-E09.21,
  E10.9, E12.4, E13.1-E13.6, E14.1-E14.9, E15.1-E15.5, E15.7, E17.6. Open: E17.7 (tools/fuzz/diff_fuzz.py, twelve kinds of
  queries; findings in wave15d-notes.md), E17.3 (TAP), E17.4 (module tests that need 14p or
  14q), E17.9 (speed, specs/performance.md).

## Wave 15c (2026-12-24, cloud session, same branch)
- status/wave15c-notes.md: replication and recovery against upstream's TAP suites, test by test.

## Wave 15b (2026-12-23, cloud session, same branch)
- status/wave15b-notes.md: XID limits, temporary files, EXPLAIN options, parallel query, plan advice, ICU collations
  (specs/collations.md); the native build and regress results are at its end.

## Wave 14u (2026-12-22, cloud session, same branch)
- status/wave14u-notes.md: isolation suite and regress fixes; not verified with a native server build yet.

## Wave 15a (2026-12-22, cloud session, same branch)
- status/wave15a-notes.md: server log, archiving and recovery, tools; not verified with a native server build yet.

## Waves 14s, 14t (2026-12-22, cloud session, same branch)
- status/wave14s-notes.md: what they contain, what to run after a build, and the plan for locks that wait (E04.10).

## Wave 14r (2026-12-22, cloud session, branch claude/upbeat-fermat-kkbd4s)
- What it contains, what is left and which wire cases to run: status/wave14r-notes.md. Scoreboard of a build from the
  middle of the wave: tests/compat/regress-each-2026-12-22.txt.

## HANDOFF (2026-12-13, lead)
- main aa8c0db = wave 13 complete (13a-13f), all verified (integration 540da3c: check, build, unit 235/235, 30/30 wire
  identical; regress join 3455/26 s, subselect 1377, with 455, partition_prune 774, partition_join 918). No agents
  running; all worktrees removed. origin = github.com/code-craft-ai-company/loup-postgres, pushed up to ec15ba5
  (ask the user before each push; GITHUB_TOKEN="" for gh/git push). Next: full regress_each scoreboard (243 tests,
  per-test 16 G cap; join needs --setup create_index) to pick wave 14. Candidates: Memoize cache, matview/CTAS/SELECT
  INTO, CREATE TYPE base types, MERGE, anonymous record types at run time, partial partitionwise aggregate,
  parallel plans.
- 2026-12-13 SCOREBOARD (tests/compat/regress-each-2026-12-13.txt; regress_each over all 242 tests, binary of
  540da3c = main's code): 32 identical, 240 ok, 2 DEAD, 126,663 diff lines in total (regress_each now counts against
  the closest expected variant, as pg_regress does). DEAD: lock (DROP VIEW lock_view3 CASCADE on a view dependency
  cycle runs to 16 G) and infinite_recurse (no stack-depth check; also version()/pgsql_version not implemented).
  Biggest: stats_ext 5911, geometry 5135, rowsecurity 5062, join 4492 (no create_index setup), tsearch 4122,
  collate.icu.utf8 3032, stats_import 2530, generated_virtual 2524, merge 2456, generated_stored 2426, tstypes 2340,
  foreign_data 2335, publication 2308, jsonb 2210, without_overlaps 2173, updatable_views 2101, privileges 2077.
- 2026-12-13: wave 14a MERGED (b12c7f7): DROP over view dependency cycles, stack depth limit (asm rsp probe;
  limit = max_stack_depth x 4 capped at 7 MB because native frames are ~128 kB per SQL-function level: runaway
  recursion stops after ~55-60 levels vs upstream's 4215; specs A12), LOCK TABLE + pg_locks (no waiting: a conflict
  with another session is refused), version() = "PostgreSQL 19.0 on x86_64-pc-linux-gnu, compiled by Loup Lite
  1.36.1, 64-bit", Memoize cache (LRU, EXPLAIN ANALYZE line), EXPLAIN inside PL/pgSQL. lock and infinite_recurse 0
  diff lines (were DEAD), memoize 422 -> 172. CLAUDE.md var-from-param rule narrowed. Lead verify on main 93997e3
  (full unit suite + full scoreboard with 14a's final binary, $LOUP_PG_SCRATCH/lead/verify-14a/): units 236/236
  (52 load timeouts all pass on rerun); scoreboard 241 ok + memoize TIMEOUT (it needs create_index: 172 lines/86 s
  with it, now in regress_each deps_of), 35 identical, 125,494 diff lines; no test newly hits 54001 (json/jsonb's
  4 "stack depth limit exceeded" are in upstream's expected output too); worse by >20 only brin_bloom/brin_multi
  (they now get create_index's tenk1_unique1 and run further).
- 2026-12-13: wave 14b MERGED (3b30254, tree = agent HEAD 42cbdd6): generated columns STORED/VIRTUAL (catalog, DDL,
  computation, virtual expansion, inheritance/partitioning) and MERGE (parse/plan/execute, all WHEN clauses,
  RETURNING merge_action()/OLD/NEW, EXPLAIN [ANALYZE], inherited/partitioned targets and sources, per-action
  triggers); RETURNING OLD/NEW in the executor. New wire corpus generated-merge.cases (111 cases). Agent-verified:
  check 0, native build of 83bad6a, 32/32 wire identical, units 234 + 2 rerun OK. Regress: generated_stored 2426 -> 85,
  generated_virtual 2524 -> 137, merge 2456 -> 309, with 455 -> 221, partition_prune 774 -> 650, triggers +2 (MERGE now
  reaches transition tables, not implemented). Left: transition tables, updatable views/RLS (14c), see
  status/wave14b-notes.md.
- 2026-12-13: scoreboard correction: regress_each ran each test after test_setup only, so tests that read objects of an
  earlier schedule group were overstated (geometry 5135 -> 4 with point..circle, horology 1940 -> 0, join 4492 -> 3434, select_views 1257 -> 903). regress_each now
  adds known setup tests itself (deps_of: geometry, horology, create_index, amutils, join, alter_table, brin*,
  create_am, select_parallel, with, select_views). Wave 14d text search (tstypes/tsearch/tsdicts; 560xx,
  wave14-textsearch) and 14e JSON/SQL-JSON (json, jsonb, sqljson*; 561xx, wave14-json) started from main f3995ae.
- 2026-12-14: wave 14c MERGED (6070d48, source = agent HEAD 9ac484d): row-level security (policies, pg_policy/
  pg_policies, row_security, BYPASSRLS, rewriter policies for SELECT/INSERT/UPDATE/DELETE/ON CONFLICT/MERGE with
  security-barrier order), auto-updatable views + WITH CHECK OPTION, INSTEAD OF triggers, ON CONFLICT through views,
  SELECT FOR UPDATE/SHARE plans (nodeLockRows; no tuple locks taken yet), information_schema created at initdb (its
  initdb-written tables are empty). Agent-verified on the merge with 14b: check 0, build 6, 34/34 wire identical,
  units 186 + 52 timeouts all passing on rerun. Regress: rowsecurity 5062 -> 670, updatable_views 2101 -> 373,
  privileges 2077 -> 1896, triggers 1048 -> 679, generated_stored 62, generated_virtual 114, merge 279. Left: MERGE
  on views (~300 of updatable_views' lines), tuple locks/EPQ/NOWAIT/SKIP LOCKED, transition tables, information_schema
  rows; status/wave14c-notes.md. updatable_views peaks ~650 MB higher: not leak-checked yet. Wave 14f started from
  9b45163: transition tables + MERGE on views (+ that leak check); 562xx, wave14-transition-merge-views.
- 2026-12-14: wave 14e MERGED (c6230ee, source = agent HEAD d3a899c, includes 14b+14c): record types for anonymous
  rows, composites in json(b), json(b)_populate_record(set)/to_record(set)/each(_text), jsonb subscripting, encoding
  functions (convert*, getdatabaseencoding, pg_client_encoding), record_in, SQL/JSON soft errors in ON ERROR/ON
  EMPTY (new opcode EEOP_JUMP_IF_SOFT_ERROR = 74), DISTINCT over several aggregate args, correlated ARRAY(SELECT)
  type. New wire corpus json-records (78 cases). Agent-verified: check 0, build 4, 35/35 wire identical, units 178 +
  63 timeouts all passing on rerun. Regress: json 1545 -> 336, jsonb 2210 -> 441, sqljson 672 -> 44,
  sqljson_queryfuncs 563 -> 39, sqljson_jsontable 455 -> 16, json_encoding/jsonb_jsonpath -> 0, rowtypes 906 -> 680.
  Left: composite constants ('(1,x)'::t), a lateral join-order planner difference, GIN, TOAST; wave14e-notes.md.
  New Loup repro native-and-guard-clobbers-bool.md (2nd case of the and-guard miscompile; CLAUDE.md rule added).
  Wave 14g started from 10cd098: foreign-data + publication/subscription DDL (foreign_data, publication,
  subscription; 563xx, wave14-fdw-pub). 14d must merge main (conflicts with 14e in execTypes, fmgr_test).
- 2026-12-14: wave 14f MERGED (9434074, tree = agent HEAD 7470871, includes 14e): trigger transition tables
  (REFERENCING NEW/OLD TABLE, ENRs in PL/pgSQL, restrictions on INHERIT/ATTACH), MERGE into views (rewriter + INSTEAD
  OF triggers + check options), SQL function plan cache, PL/pgSQL compiled per trigger, ANALYZE no longer clears
  relhastriggers/relhasrules (it silently disabled triggers and rules incl. FK triggers), ON CONFLICT on a never-used
  unique index ("list index 1 out of range"), native crash on MERGE DO NOTHING into a trigger-less view. Agent-
  verified: check 0, build 5, 37/37 wire identical (new transition-tables, merge-views), units 173 + 69 timeouts all
  passing on rerun. Regress: triggers 679 -> 71, updatable_views 373 -> 126, plpgsql 293 -> 155, insert_conflict
  456 -> 136, update 287 -> 203. Left: non-inlined SQL functions leak 12-20 KB per call (160 KB multi-statement;
  updatable_views grows ~0.9 GB per run): needs one executor state per call site; session_replication_role,
  CheckTableNotInUse, ALTER FUNCTION, CREATE TABLE AS/matviews; status/wave14f-notes.md.
  Wave 14h started from 7975dcd: that SQL-function leak first, then CTAS/SELECT INTO/matviews (564xx,
  wave14-sqlfunc-matview). 14d and 14g told to merge main (conflicts in trigger_exec / tablecmds_alter).
- 2026-12-15: wave 14d MERGED (a2363fa, source = agent HEAD 3720a9a, includes 14c/14e/14f): full-text search
  (tsvector/tsquery stored as binary datums, default parser, pg_ts_* catalogs + text search DDL, snowball english,
  simple/ispell/synonym/thesaurus dictionaries, ranking, headline, tsquerysel, json(b) text-search functions,
  pg_ts_*_is_visible for \dF*). Agent-verified on the merge with 14f: check 0, build 7, 38/38 wire identical (new
  textsearch.cases), units 180 + 68 timeouts all passing on rerun. Regress: tstypes 2340 -> 0, tsdicts 1039 -> 0,
  tsearch 4122 -> 168 (all GIN/GiST). Left: GIN/GiST, ts_typanalyze, other snowball languages; wave14d-notes.md.
  Agents shared this session's scratchpad (/tmp/claude-1000/...): 14f rewrote a wrapper there that 14d also used, so
  one 14d unit run ran 14f's tree; 14d's final results came from its own scripts. Briefs now say: scripts only in
  the agent's own $LOUP_PG_SCRATCH dir.
- 2026-12-15: wave 14g finished (agent HEAD f52f3d8): foreign_data 2304 -> 25, publication 2229 -> 59, subscription
  795 -> 48 (no walreceiver: commands that must reach a publisher fail after upstream's checks; logical replication
  is a compatibility goal per specs, so this is a gap). Conflicts with 14d in 6 files (object-type lists, fmgr tables)
  resolved by the lead in lead-integrate-14g 9d4f1a4 (fmgr regenerated: 2083 implemented).
- 2026-12-16: wave 14g MERGED (0623611, tree = lead-integrate-14g 9d4f1a4). Lead verify: check 0, build, 39/39 wire
  identical, regress as above, units 190 + 61 timeouts all passing on rerun. Harness fix bf4942c: loup_server.sh
  waits up to 300 s (LOUP_SERVER_START_SECS); a new binary's first start bootstraps the catalog in 52 s under load
  ~14, past the old 30 s, and regress_each left the half-started server running (14h's first verify reported every
  wire corpus as failing). 14h's verify (lead-integrate-14h 228d216 = 14g integration + 14h) rerunning.
- 2026-12-16: wave 14i finished (agent HEAD 60278a9, merged with main 91d02d6): GiST, SP-GiST (incl. inet/range
  ops), GIN (fastupdate, VACUUM, jsonb, array_ops, tsvector), hash/btree EXCLUDE, REINDEX, CREATE INDEX
  CONCURRENTLY, CHECKPOINT, amutils, opclass options, range/multirange ANALYZE + selectivity. Agent-verified: check 0,
  build 7, 40/40 wire identical (new index-am.cases), units 179 + 79 timeouts all passing on rerun. Regress: spgist
  40 -> 0, create_index_spgist 1154 -> 0, gist 248 -> 0, gin 173 -> 0, tsearch 168 -> 0, index_including_gist
  119 -> 0, btree_index 4 -> 0, create_index 1222 -> 316, amutils 192 -> 33 (BRIN only), rangetypes 321 -> 33,
  multirangetypes 726 -> 95, inherit 504 -> 420. Left: BRIN, DECLARE CURSOR (hash_index), jsonpath GIN ops scan
  everything; status/wave14i-notes.md. A 3rd and-guard case (regexp_replace replaced only matches at offset 0 in one
  build) added to native-and-guard-clobbers-var.md. Lead integration lead-integrate-14i 62f7484 (= 14h integration
  + 14i, no conflicts, fmgr 2087) being verified in $LOUP_PG_SCRATCH/lead/verify-int14i/.
  Wave 14k started from 91d02d6: SQL cursors (DECLARE/FETCH/MOVE/CLOSE, WITH HOLD, SCROLL, WHERE CURRENT OF,
  pg_cursors, PL/pgSQL cursors; portals 1769, portals_p2 156; 567xx, wave14-cursors).
- 2026-12-16: 14h integration verify (verify-int14h): check 0, build, 40/40 wire identical, regress matview 763 -> 6,
  select_into 49 -> 0, nothing worse; units 251/252. tests/unit/tcop/extended_test.lpscr fails to COMPILE on 14g+14h
  only (passes on main, on 14g's and on 14h's own trees): the Loup front end resolves the constructor `ScanKey()`
  (execIndexKeys.loup:163, nbtutils.loup:215) to an unrelated runtime built-in (isNan once, _host_mlog once). A
  helper agent is looking for a workaround and a repro (status/loup-asks/frontend-constructor-resolves-to-builtin.md);
  14h (and 14i on top of it) wait for it.
- 2026-12-17: wave 14h MERGED (b0a7af8, tree = lead-integrate-14h a7b9dc4). Workaround a7b9dc4: ScanKey's
  constructor used noScanFunction, declared after the class, as a value; declaring it above the class makes the
  check clean (renaming the class or a factory did not; experiments in the loup-asks file; not filed). CLAUDE.md rule
  added (cd829c7). With it: extended_test passes, server check 0, 6 index/matview unit tests pass; lead-integrate-14i
  checks clean with and without it. 14h itself: SQL functions keep one executor state per call site (leak
  12,404 -> 148 B/call, 164,195 -> 163 multi-statement), CTAS/SELECT INTO/matviews (matview 763 -> 6, select_into
  49 -> 0); left: information_schema rows grow (Datum payloads never freed); status/wave14h-notes.md.
  Wave 14l started from main 9078e93 + lead-integrate-14i: temporal constraints (WITHOUT OVERLAPS PK/UNIQUE,
  PERIOD foreign keys, FOR PORTION OF; without_overlaps 2173; 568xx, wave14-temporal).
- 2026-12-17: wave 14j MERGED (31ad905, tree = agent HEAD 79f9348 = main 5f2b385 + 14j): extended statistics
  (CREATE/ALTER/DROP STATISTICS, ndistinct, dependencies, MCV, expressions, selectivity), statistics import
  (pg_restore_*_stats / pg_clear_*_stats), array/tsvector typanalyze and selectivity, tsmatchsel's numbers cached
  (tsearch peak back to 1886 MB). Agent-verified: check 0, build b7, 41/41 wire identical (new statistics.cases),
  units 255/255. Regress: stats_ext 1747 -> 35, stats_import 2354 -> 15, subselect 1268 -> 1093, join 3402 -> 3306.
  Left: \dX under SET ROLE (search_path keeps schemas without USAGE), eager aggregation, pg_column_size, ANALYZE of
  tsvector grows ~2.3 MB/run (also on main); status/wave14j-notes.md. Second case of the front-end constructor bug
  (tsrank's DocRep/QueryRep bound to core.math built-ins in 4 unit tests, no forward reference involved): those
  tests import tsrank second; CLAUDE.md rule widened.
  14i integration merged with main (5 conflicts: analyze.loup per-slot element type unified on 14j's statypid +
  14i's range branch in computeColumnStats; range/multirange selectivity keeps 14i's histogram estimators, 14j's
  rangeStatFractions (notYet on a histogram) dropped; fmgr 2109); re-verifying in verify-int14i.
- 2026-12-18: wave 14k finished (agent HEAD 662fdde, with main 70e49f3): SQL cursors (DECLARE/FETCH/MOVE/CLOSE,
  SCROLL, WITH HOLD, WHERE CURRENT OF, pg_cursors, PL/pgSQL cursors/refcursor). Regress: portals 1769 -> 18,
  portals_p2 156 -> 0, plpgsql 155 -> 25, tidscan 254 -> 9, transactions 234 -> 64, rowsecurity 435 -> 314; 42/42
  wire identical (new cursors.cases). NOT merged: natively every PL/pgSQL assignment / FOR step now leaks ~94 B
  (main 14): the compiler frees the replaced ParamListInfo.refs element at 13 write sites instead of 29, all in
  functions 14k did not change (status/loup-asks/native-paramlistinfo-refs-writes-not-released.md in its branch).
  Sent back to bisect the trigger by IR and fix it.
- 2026-12-18: wave 14i MERGED (84ba340, = lead-integrate-14i 37be847) and wave 14l MERGED (ef7d6dc, tree = agent
  HEAD 6c41b68 = main 70e49f3 + 37be847 + 14l). Lead verify of 37be847 (verify-int14i): check 0, build, 42/42 wire,
  regress clean (spgist/gist/gin/tsearch/... 0, create_index 85, stats_ext 35); its unit rerun was stopped because
  14l's verification ran the full suite on 37be847 + 14l (263/263, 43/43 wire). 14l: without_overlaps 2151 -> 0,
  foreign_key 585 -> 401 (left: RI takes no FOR KEY SHARE locks, no EXECUTE check on the operator/cast function).
  MEMORY FINDING: a copied test binary without its .loupbuild.fp hashes the whole executable at every start, and
  `contentDigest(runtime.fs().read(exe))` leaked it natively: idle server 1.25-1.8 GB vs 257 MB with the .fp. So
  every regress_each peak-MB figure taken with a copied binary is inflated by ~1-1.5 GB (the +540 MB jump seen on
  14i+14j was this, not a regression). Fixed in main.lphc (read bound first); copy the .fp next to test binaries.
  Wave 14m started from c2e0628: BRIN (brin, brin_bloom, brin_multi, amutils' rest; 569xx, wave14-brin). Wave 14n
  started from c2e0628: privileges (privileges ~1685, RI EXECUTE checks from 14l; 554xx, wave14-privileges).
- 2026-12-18: wave 14k MERGED (d1e5e68, tree = agent HEAD a6cfa93 = main 5d83e4d + 14k). The leak trigger was an
  inherited-field read `self.state.es_param_list_info.refs[i]` in TidScanState.cursorParam (fixed 6c83ebf, rule in
  CLAUDE.md); FOR loop back to 14 B/iteration. bin-5: 44/44 wire, portals 18, portals_p2 0, plpgsql 25, tidscan 9,
  transactions 64; peak RSS 435-683 MB with the .fp next to the binary.
  Full per-test sweep of main 6949121 (14k's bin-5, same source) running: lead/sweep-6949121 (port 54390, 8G cap),
  to pick the next waves from fresh numbers (the 2026-12-13 scoreboard is stale). DONE: 242/242 ok (no
  OOM/DEAD/TIMEOUT), 66 at 0 diff lines, 54101 lines in all; tests/compat/regress-each-2026-12-18.txt. Biggest: join
  3306, eager_aggregate 1902, stats 1875, aggregates 1802, privileges 1677 (14n), select_parallel 1478, psql 1189,
  misc 1140, subselect 1080, join_hash 1043, rowtypes_alter 942, alter_table 934, select_views 903, copy2 902.
  Wave 14o started from main: planner joins + eager aggregation + aggregate planning (join, eager_aggregate,
  aggregates; 572xx, wave14-planner).
- 2026-12-19: wave 14n MERGED (4a131f8, tree = agent HEAD aeb044d = main bd2c60e + 14n). privileges 1677 -> 506,
  largeobject 577 -> 0, dependency 90 -> 0, create_role 11 -> 0, foreign_data 25 -> 0, matview 6 -> 0, rowsecurity
  314 -> 271, vacuum 373 -> 283; 45/45 wire; units pass (front-end constructor bug again: lockrows/inherits import
  gistproc second). Lead probe: non-superuser denied lo_import/lo_export/pg_read_file/pg_ls_dir. Left: "within
  security-restricted operation" errors, GRANT ON PARAMETER / has_parameter_privilege, LO read-only snapshot, RI FOR
  KEY SHARE (status/wave14n-notes.md).
  Wave 14p started from 6cd08a2: COPY completeness (CSV, BINARY, ON_ERROR/LOG_VERBOSITY/REJECT_LIMIT, COPY TO with
  RLS; copy, copy2, copyselect, copydml, copyencoding, misc; 575xx, wave14-copy).
- 2026-12-19: wave 14m MERGED (9d07955, tree = agent HEAD a0989f9 + main status): brin 438 -> 0, brin_bloom 187 -> 0,
  brin_multi 488 -> 2 (TOAST), amutils 33 -> 0, indexing 82 -> 63; 46/46 wire, units 270/270. TIDBitmap keeps lossy
  pages apart (offset-0 TIDs clashed with catalog row numbers). 14m split its own lines to one statement each
  (18011ee, whitespace-only, lead-checked) and added tools/lint/one_statement_per_line.py (not wired into tests);
  it called that "the lead's rule" but the lead never gave it: NOT a project rule unless the user says so; no
  tree-wide rewrite. 14m measured every query growing the server on main (seq scan ~8 B/row, 81 MB per 500 queries
  on 20k rows): the known per-row Datum/Result payload leak, filed, waits for Loup 1.36.2.
  Wave 14q started from 9d07955: cumulative statistics (pgstat, pg_stat_* functions; stats 1839) and psql's
  catalog-info functions (*_is_visible, pg_get_functiondef ...; psql 1189); 578xx, wave14-pgstat.
- 2026-12-20: 5d83e4d did NOT fix the copied-binary memory (main's binary without .fp: idle 1.8 GB). Cause:
  runtime.fs().read builds bytes as a list of 8-byte ints (hosted_tool_prims.c loup_tp_bytes), so reading the
  67 MB executable peaks ~1.5 GB, kept by the allocator. tests/harness/loup_server.sh now writes
  <bin>.loupbuild.fp (harness-sha256:..., rewritten when the binary is newer) when missing: idle 257 MB, key 0 ms.
  14p (COPY): its build 3 broke tsquery, its build 6 (one commit reverted) crashed nested loops over parameterized
  index scans, in code no wave touched; P2 field decisions identical; build 7 (merged tree, all commits) clean.
  A native build can break untouched code depending on the program's makeup: after merging two waves whose combined
  tree no agent built, the lead builds main natively and runs all wire corpora + the full regress sweep.
  Unit memory (14o measured, /usr/bin/time -v): a test that only imports the module graph peaks at 4.15 GB on main
  (~10.9 kB per source line, ~25 min on a loaded machine); catalog bootstrap adds nothing. Main's catalog tests ran
  at 99.5% of the old 4 GiB cap, so +5.5k lines killed 54 files: hence the 8 GiB cap (c26872f); 14o's +77 MB is
  code size, not per-query growth. A full unit run (jobs 2) now takes many hours; with three agents running suites
  at once it took 14q 17 h of wall clock. Draft ask (not filed): status/loup-asks/interp-frontend-load-cost.md.
  Agents piled up log watchers (14q: 85 copies of one waiter, polling every 15 s); told each to keep one.
- 2026-12-15: wave 14i started from 79455b9: index access methods/opclasses/index planning (create_index,
  create_index_spgist, gist, gin, tsearch's GIN/GiST, amutils...; 565xx, wave14-index-am). Wave 14j started: extended
  statistics + statistics import (stats_ext 5911, stats_import 2530; 566xx, wave14-stats).
- Wave 14 started 2026-12-13 from main 854ae81: 14a crashes/robustness (lock DROP CASCADE cycle, stack depth +
  max_stack_depth, version(), audit of the 11 var-from-param sites, Memoize cache; 557xx, wave14-robustness), 14b
  generated columns STORED/VIRTUAL + MERGE (558xx, wave14-generated-merge), 14c row-level security + updatable views
  (559xx, wave14-rls-views).

- 2026-12-12: wave 13f MERGED (478724e; tree identical to the agent-verified e7ad8b4 = main 655d75a + 13f): WITH
  RECURSIVE SEARCH/CYCLE (rewriteSearchCycle port), record compare/hash, row comparisons, random(), data-modifying
  WITH runs to completion, Materialize keeps param_info (lateral VALUES 865 s -> 2.2 s), btree = ANY descends per
  element (28.6 s -> 0.6 s). with 2975/16G OOM -> 455/19 s. regress_each.sh --setup "t1 t2" runs schedule
  prerequisites (join needs --setup create_index, else tenk1 has no indexes). Open (status/wave13f-notes.md): Memoize
  cache, anonymous record types at run time, MERGE, temp schema pg_temp_<pid> vs backend slot number.
  lead-integrate-13d now = main (13b, 13f) + 13d; unit on main+13b+13d was 0 failed (177 + 57 timeouts, rerun not run).
  Plan: merge 13e's branch into it when 13e reports, then verify once and merge to main.
- 2026-12-12: wave 13e DONE (5f6eaeb, includes main 655d75a): partition schemes, run-time pruning (Subplans
  Removed / never executed), partitionwise join (equal + merged bounds) and full partitionwise aggregate, ordered
  Appends. partition_prune 2212->770, partition_join 4167->918, partition_aggregate 1202->812, inherit 769->556.
  New Loup ask native-var-from-param-reassigned-some.md (+ CLAUDE.md rule; 11 unchanged sites listed in
  wave13e-notes.md). lead-integrate-13d 540da3c = main 3277849 (13b,13c,13f) + 13d + 13e + 2 CLAUDE.md rules,
  verifying in $LOUP_PG_SCRATCH/lead/verify-int13de/. When green: merge into main, remove the 13d/13e worktrees,
  then a full regress_each scoreboard (243 tests) to pick wave 14.
- 2026-12-12: wave 13b MERGED (7da0281; tree identical to the agent-verified 0d8c4af): COMMENT ON + initdb
  descriptions, CREATE TABLE LIKE, domains (NOT NULL/CHECK in the executor), CREATE/DROP CAST. Regress: domain
  2325->488, create_table_like 860->380, opr_sanity 2458->49, alter_table 1768->1143, indexing 862->311. Open
  (status/wave13b-notes.md): matview/CTAS/SELECT INTO, CREATE TYPE base types (create_cast), composite domains.
  diff_psql.sh now starts every run on a fresh copy of the reference template (a kept cluster leaked partitioning's
  tables into views in an all-corpora run).
- 2026-12-12: wave 13d DONE (merge-ready 3656184): the "join at 16 GB" was native heap corruption after "table name
  specified more than once" (loup#2648, raise edge frees a lent list field; new CLAUDE.md rule), fixed in
  parse_clause/analyze; hashed SubPlans ported (subselect 900 s timeout -> 21 s, 2764 -> 1476). Integration branch
  lead-integrate-13d ($LOUP_PG_SCRATCH/lead/integrate-13d, main + 13d + rule) verifying in
  $LOUP_PG_SCRATCH/lead/verify-int13d/ (a first verify-ee05eff was void: worktree lacked third_party links; an
  integration worktree needs `ln -s` of buildtools downloads pg-ref pg-ref-build postgresql-19.0). When green: merge it
  into main. Running: 13e partition planner (559xx), 13f join plans + SEARCH/CYCLE (557xx). All three agents were
  stopped once by an API login timeout and resumed.
- 2026-12-11: wave 13c MERGED (c319220; tree identical to the agent-verified 67a3879, native build6 of 6491d94 +
  status-only commits): partitioned/inherited UPDATE/DELETE + row movement, ON CONFLICT (no speculative insertion:
  dirty-snapshot arbiter check), COPY FROM routing, cloned row triggers and FKs. unit 231/231 (43 via --timeout 2400),
  27/27 wire identical. Regress diff lines: update 628->316, insert_conflict 1100->473, foreign_key 2241->857, inherit
  1772->769, triggers 1562->1185, partition_join 4804->4167, partition_prune 2708->2212. Open (status/wave13c-notes.md):
  run-time pruning (part_scheme never set), partitionwise join/aggregate, MERGE, COPY (query) TO, speculative
  insertion. New Loup ask: native-force-unwrap-of-non-optional.md (`!` on a non-optional crashes the native compiler).

- RAM UPGRADED (2026-12-09): 60 GB visible (`free -g`), 3 GB swap; CPU i5-6500T, 4 cores, the new limit. User
  decisions: at most TWO native builds at a time (tools/bin/loup: slots native-build.lock + native-build-2.lock),
  at most 3 agents (JOBS=2 each), full pg_regress run now on 1.36.1. The interim "everything heavy takes the build
  lock" rule is dropped: unit tests, `loup check`, servers run without a lock. Full pg_regress on a9004b0 started
  2026-12-09 (port 54390, binary + rss.log + regress.log in $LOUP_PG_SCRATCH/lead/regress-full-a9004b0/).
  RESULT: 18/243 in 530 s. The server was OOM-KILLED by the kernel at 20:25 at 51 GB anon RSS, during the
  20-test group geometry..encoding (it grows ~7 GB/min from ~20:18, same group that hit 12.9 GB on 15 GB). Every test from
  copy (61) on got "connection refused". Only postgres was killed (agents unharmed). Do NOT rerun the full
  schedule without a memory cap; next: find the test(s) in that group that balloon (single tests, capped, RSS logged).
- 2026-12-10: wave 12b MERGED (1fb5e90): predtest, partial/expression indexes, hash AM, expression-index ANALYZE
  stats, TRUNCATE. Lead verify on main 1fb5e90: native build OK, wire 22/23 identical + indexes (relpages line only),
  unit 224/224 (25 timed out under load; all pass with --timeout 600/2400, $LOUP_PG_SCRATCH/lead/verify-1fb5e90/). Regress diff
  lines: create_index 1830->1393, hash_index 74->18, predicate 104->84, truncate 595->226, indexing 2384->2594
  (partitioning now gates it). Open: pg_relation_size, pg_stats (row_security_active), hash dead-tuple marking,
  leakcheck on hash.
- 2026-12-10: wave 12a MERGED (ef7b95f; tree identical to agent-verified 805e79c): per-connection growth 174 KB -> ~0.9
  KB, per-statement -6..-19% (select1 46 -> 38 KB, join 524 -> 486 KB); session.py harness + census.patch. Remaining
  per-statement growth: parse (raw tree kept, 8 KB), executor start (plan-state trees), planner, and the Result/Datum
  payload bug (1.36.2). CLAUDE.md leak rule amended (escaping casts; loup-ask native-bound-cast-of-call-result-freed).
  Worktrees a, b and the TRUNCATE fork removed.
- 2026-12-10/11 (lead): main 4ada49b (12c) VERIFIED: build, unit 226/226 (27 needed --timeout 2400), wire 23/24 +
  indexes relpages line; regress plpgsql 451, triggers 2419, plancache 219 diff lines.
- INTEGRATION branch lead-integrate-12de (worktree $LOUP_PG_SCRATCH/lead/integrate) = main + 12d partitioning + 12e
  roles + an integration fix (partition routing called ExecBRInsertTriggers without `edits:`, broken by 12c's
  signature change; caught by `loup check`) + 12f catalog sizes/statistics. Merge conflicts resolved: DROP checks in
  upstream order, initdb privileges then plpgsql, fmgr count 1896, main.lphc imports. Verification of 4b8d66e running
  ($LOUP_PG_SCRATCH/lead/verify-4b8d66e/summary.txt); when green: fast-forward main, remove worktrees of 12d/12e/12f.
  12f: opr_sanity 750 MB (was OOM), type_sanity 423 MB (was 10 GB), all wire corpora identical incl. indexes; open:
  6 indexing statements now hit the param-nestloop notYet; Memoize always misses (EXPLAIN ANALYZE counts differ).
- 2026-12-11: wave 13a DONE (branch worktree-agent-ac624fd78dbafebb9, merge-ready 6ad1221, includes the integration
  branch): root cause of the param-nestloop crash = Loup native miscompile, `let x = o.f` of an INHERITED field takes no
  reference (one-file repro in the ask; not on the Loup tracker as of 2026-12-11). Fix: bms_copy in
  create_nestloop_plan; notYet removed. diff_plan 13747 -> 13761/15328; param-nestloop errors 0 (indexing, join, psql).
  NEW SERVER BUG (pre-existing, kills regress join at 16 G): after `select * from int4_tbl, int4_tbl;` fails ("table
  name specified more than once"), the next "column does not exist" error (`select nosuchcol from xx1;`) makes the
  server's memory run away. Repro $LOUP_PG_SCRATCH/wave13-param-nestloop/xx4.sql. Next agent item.
- Wave 13 started (agents merge lead-integrate-12de first): 13a param-nestloop native crash (557xx,
  wave13-param-nestloop), 13b DDL gaps COMMENT/LIKE/DOMAIN/CAST/CTAS (558xx, wave13-ddl), 13c partition DML
  UPDATE/DELETE/ON CONFLICT/COPY/clone triggers+FKs/run-time pruning (559xx, wave13-partition-dml).
- 2026-12-10: wave 12c (PL/pgSQL) MERGED (4ada49b; utility.loup import conflict): plpgsql 5335->606, triggers
  4190->2960, plancache 319->235 regress diff lines; PL call 89 us, row trigger 248 us. Open: ~3.3 KB leaked per PL
  call (not located), event triggers, CALL/COMMIT in procedures, transition tables, INSTEAD OF triggers, WHERE
  CURRENT OF, real plpgsql.* GUCs; unit files that bootstrap a catalog are slower (PL loads per session). Lead verify
  running ($LOUP_PG_SCRATCH/lead/verify-4ada49b/summary.txt). Wave 12f (catalog sizes + statistics, ports 556xx,
  scratch wave12-catalog-stats, notes wave12f-notes.md) started in its slot.
- 2026-12-10 OOM CAUSE FOUND (lead, regress_each.sh 16 G cap, binary 1fb5e90, $LOUP_PG_SCRATCH/lead/regress-each-1fb5e90/group):
  of the 19 tests of the group, 17 peak 1.2-1.7 GB; type_sanity peaks 11 GB (311 s); opr_sanity hits 16 G and is killed
  on the pg_proc self-join `p1.prosrc = p2.prosrc AND p1.oid < p2.oid ...`. Our plan: Nested Loop of two Seq Scans
  estimated rows=1 (cost 0.00..0.04) -> ~3,300^2 join-qual evaluations, each leaking (Result/Datum payload bug).
  Root cause: catalogs report 0 pages to the planner (relcache RelationGetNumberOfBlocksById returns the fallback
  relpages=0 for in-memory catalog relations; catboot "relpages is physical and not replicated"), while upstream
  catalogs have relpages/reltuples/relallvisible and pg_statistic from initdb's ANALYZE + VACUUM FREEZE. NEXT item
  (top priority, agent when a slot frees): catalog sizes and statistics as after upstream initdb; fixes these plans,
  the indexes wire relpages line, and catalog EXPLAIN costs. The per-row leak itself waits for Loup 1.36.2.
- 2026-12-10: running agents: (c) PL/pgSQL (553xx), (d) partitioning (554xx, scratch wave12-partitioning,
  notes status/wave12d-notes.md), (e) roles/privileges (555xx, wave12-roles, wave12e-notes.md). Lead: capped per-test
  run of the OOM group (tests/harness/regress_each.sh, 16 G cap) in $LOUP_PG_SCRATCH/lead/regress-each-1fb5e90/group.
- Wave 12 RESUMED (user, 2026-12-09) with 3 agents: (a) and (b) continue on their branches/worktrees after merging
  main; (b) merges the TRUNCATE fork; (c) PL/pgSQL in a new worktree (ports 553xx, scratch wave12-plpgsql).
- State: main 1bf1677 (waves 11d+e merged), no worktrees, no agents, no test servers.
- Verified on main 1bf1677 (2026-12-09): 221/221 unit files, native build, 22/23 wire corpora identical; indexes
  differs only by the known gaps (hash/expression/partial indexes, one pg_class_oid_index column (t vs f),
  predtest). Logs in $LOUP_PG_SCRATCH/lead/verify-1bf1677/.
- PAUSED (user, 2026-12-09): wave 12 agents stopped; WIP committed on their branches with notes in
  status/wave12a-notes.md / status/wave12b-notes.md there. No agents, servers or build-lock holders running. NOT merged: branches worktree-agent-a7b36b404c550e47f
  (a: per-statement RSS growth, session leak harness; ports 551xx, scratch wave12-session-leaks) and
  worktree-agent-acd2731023b1f62c2 (b: predtest, partial/expression/hash indexes, TRUNCATE; ports 552xx, scratch
  wave12-predtest-indexes). To resume: read the notes files on each branch, then either continue on the branch or
  review + merge --no-ff + verify as usual.
  (b) state: afe0551 WIP UNVERIFIED (only `loup check`): full predtest.c port, partial + expression indexes,
  relation_excluded_by_constraints; hash AM not started; notes a8a3cb4. Its TRUNCATE fork is a THIRD branch,
  worktree-agent-a844533ea9db50b8e (fb0395b, native build + unit 5/5 + truncate.cases OK; open: count(*) on a
  truncated inheritance parent hits "parallel bitmap heap scans is not supported yet"); merge it into (b) (expect a
  utility.loup conflict). Regress baselines on main: create_index 1830, hash_index 74, predicate 104, truncate 595,
  indexing 2384, foreign_key 3031, alter_table 2538.
  (a) state: 445f40a WIP UNVERIFIED (no unit/wire run; only the planner teardown was built + measured: SELECT 1
  46.3 -> 37.9 KB/stmt, join 524 -> 486 KB, insert 126 -> 117 KB; named Bind/Execute 11 KB, per connection 174 KB
  unchanged). tools/leakcheck/session.py (28 modes, --probe, --repeat), leakprobe.loup hooks (env
  LOUP_PG_LEAK_PROBE/REPEAT). NOT merge-ready: postgres.loup calls loup_arc_live()/__loup_runtime_vobj_live_count(),
  which `loup check` rejects (decide: RSS only, a leak-build patch, or a Loup census API). Main suspected cause: the
  known Loup bug (fixed in 1.36.2) that disables payload freeing for Result / fmgr Datum / catalog Datum program-wide
  -> re-measure on 1.36.2 before chasing call sites. Also: ServerContext.unregister only marks pid -1, so its lists
  grow per connection (fix written, not built). Data: $LOUP_PG_SCRATCH/wave12-session-leaks/.
  LESSON: never wrap `loup build` (or tools/build.sh) in an outer flock on native-build.lock: tools/bin/loup takes
  the same lock and deadlocks (agent b held it ~2 h on 2026-12-09). Run tools/build.sh bare. Agent (a) note: `byteLength()` on a match-bound string does not lower
  natively (status/loup-asks/native-unlowered-list-string-methods.md); `loup check` has no native/lowering mode, so
  it does not catch such errors before a build.
- Wave 10 merged at 93a560d (below).
- Verified on main 93a560d (2026-12-08 18:53): 208/208 unit files, native build (47.3 MB), all 15 wire corpora
  identical except indexes (74 lines, unchanged from 19e9d1d: MIN/MAX via index, hash AM). Logs in
  $LOUP_PG_SCRATCH/lead/verify-93a560d/.
- Wave 11a merged 2026-12-08 23:11 (9c524f8): subselect NOT IN crash fixed (empty safe_quals unwrapped in
  query_outputs_are_not_nullable), find_join_rel used an empty list, NOT VALID not-null no longer proves non-null;
  CREATE/DROP/ALTER SCHEMA, search_path recomputed on schema changes, CREATE TYPE AS + shell types, DROP
  TYPE/DOMAIN/FUNCTION/PROCEDURE/ROUTINE/AGGREGATE; wire schema-types identical. Regress diff lines: subselect
  1692 -> 1315, rangefuncs 1149 -> 844, alter_table 1957 -> 1791, create_type 266 -> 222, namespace 92 -> 31,
  create_schema 112 -> 77, drop_if_exists 240 -> 178. Open: views get system attributes in pg_attribute (upstream
  none); lateral PHV wrong rows in subselect (~expected line 2760, pre-existing); current_schemas, record_in;
  "predicate proofs not supported yet" on OR'd pg_depend quals; CREATE TABLE without a creation schema lacks the
  error position; invalidNotNullAtts scans all of pg_constraint per relation (planner cost). 9c524f8 natively:
  build clean (first attempt OOM-killed at 00:10 beside two agents' unit suites), wire corpora identical except
  indexes (same 74 lines); its unit tests folded into the bfbf46a run.
- Wave 11b merged 2026-12-09 ~02:20 (bfbf46a; utility.loup conflict resolved, DROP tags via DropCommandTag):
  CREATE [OR REPLACE]/DROP/ALTER RULE ... RENAME, ENABLE/DISABLE RULE, rewriter applies rules (multi-query
  statements take upstream's completion tag), pg_get_ruledef for INSERT/UPDATE/DELETE/NOTIFY actions,
  system_views pg_settings_u/_n now created; auto-updatable views, LOCAL/CASCADED CHECK OPTION, security_barrier,
  pg_relation/column_is_updatable; ALTER CONSTRAINT for CHECK [NOT] ENFORCED and not-null [NO] INHERIT; crash in
  pull_up_subqueries (rule action FROM subquery referencing OLD) fixed; wire rules (115) identical. Regress diff
  lines: rules 2288 -> 837, updatable_views 5473 -> 4465, inherit 3340 -> 3074, constraints 1366 -> 1335,
  alter_table 4089 -> 4029. NOT done: foreign keys (no trigger machinery: pg_trigger, after-trigger queue — plan
  triggers first, then FKs on them). Open: RETURNING old.*/new.* through a rule (whole-row record Var),
  session_replication_role for rules, ON CONFLICT on views, SQL functions lack CommandCounterIncrement between a
  rule's queries, non_strict(NULL) in alter_table gives "arithmetic overflow" (pre-existing).
  Verified on main bfbf46a: 212/212 unit files, native build, all 17 wire corpora identical except indexes (same
  74 lines).
- (Superseded by the RAM upgrade, see HANDOFF.) Memory rule until the RAM upgrade (lead, 2026-12-09): everything heavy took the build lock, not only builds:
  unit tests, `loup check`/`loup run`, test servers with their diff_psql/regress runs (start+queries+stop in one
  locked command): `flock $LOUP_PG_SCRATCH/native-build.lock <cmd>`. Builds peak ~10 GB (loup-llbe); two were
  OOM-killed on 2026-12-09 (00:10, 06:55) by tests, a `loup check` and a server running beside them.
- Wave 11c merged 2026-12-09 (bbe8cf9; fmgr_test count conflict -> 1,841): to_char/to_number (numeric, int, float;
  formatting_num.loup), to_char for timestamp/timestamptz/interval, extract/date_part numeric for all datetime
  types, inet/cidr/macaddr/macaddr8 (I/O, operators, functions, hashes, btree), MIN/MAX via index (planagg.loup),
  startup packet `-c name=value` options (pg_regress's IntervalStyle), CURRENT_DATE/TIME/TIMESTAMP/LOCALTIME[STAMP],
  float4/8 send/recv, generate_series(numeric). fmgr 1,736 -> 1,839 on the branch. Wire to-char (53) and network
  (45) identical; indexes 74 -> 59 lines (left: hash/expression/partial indexes, predtest, pg_class_oid_index
  relpages). Regress diff lines: numeric 1113 -> 69, int4/int8/date/time/timetz -> pass, float4 477 -> 339,
  float8 311 -> 289, timestamp 1542 -> 544, timestamptz 1687 -> ~563, interval 254 -> 111, horology 2273 -> 165,
  inet 1324 -> 70, macaddr 264 -> 11, macaddr8 539 -> 11. network_cmp returns glibc memcmp's raw value upstream
  (platform-dependent); modelled, 8/1,089 reference cases excluded from the data. Open: pg_sleep (no Loup sleep
  primitive), TRUNCATE, CREATE CAST / base types, avg(interval), GiST/SP-GiST inet, hash AM, inet_client_*/
  inet_server_*. New Loup ask written: status/loup-asks/native-bytelength-if-expression.md (not filed).
  Verified on main bbe8cf9: 217/217 unit files, native build, 18/19 wire corpora identical (indexes 59 lines).
- Wave 11e merged 2026-12-09 (ab32473, clean merge): triggers — pg_trigger, CREATE [OR REPLACE] [CONSTRAINT]
  TRIGGER, DROP/ALTER ... RENAME, ENABLE/DISABLE TRIGGER, pg_get_triggerdef, BEFORE/AFTER ROW/STATEMENT, WHEN,
  UPDATE OF, after-trigger queue with deferred events, SET CONSTRAINTS, savepoints; COPY FROM fires triggers.
  Foreign keys — REFERENCES/FOREIGN KEY in CREATE/ALTER TABLE, MATCH SIMPLE/FULL, all actions incl. SET NULL/DEFAULT
  column lists, DEFERRABLE, NOT VALID + VALIDATE, ALTER CONSTRAINT, DROP TABLE dependency/CASCADE, minimal SPI for
  the RI queries. Trigger functions that run: RI, suppress_redundant_updates_trigger, trigger_return_old; anything
  else (plpgsql) errors at firing. Wire triggers (79) and foreign-keys (84) identical. Regress diff lines: triggers
  2337 -> 2138, foreign_key 3454 -> 2000, constraints 698 -> 692, alter_table 1872 -> 1700, inherit 2237 -> 2186
  (rest: plpgsql, partitioning, roles, COMMENT, TRUNCATE, opfamilies). Open: INSTEAD OF / TRUNCATE triggers,
  transition tables, partitioned FKs, PERIOD FKs, FOR KEY SHARE in RI queries, session_replication_role, SET
  LOGGED/UNLOGGED with FKs; an OR on a key column in the referenced DELETE hits "predicate proofs not supported".
  Agent notes: `gen`, `del` are reserved words; multi-session unit tests need resetRelcache()/resetStorage().
- Wave 11d merged 2026-12-09 (1bf1677; conflicts: float4/8 send/recv on both sides, kept the pqformat MsgBuf one;
  fmgr regenerated, count 1,866): extended query protocol (Parse/Bind/Describe/Execute/Close/Sync/Flush, binary
  formats, row limits/PortalSuspended, skip-till-Sync, pipelines), plancache.loup (5 custom then generic,
  plan_cache_mode), portals, PREPARE/EXECUTE/DEALLOCATE, pg_prepared_statements, CREATE TABLE AS EXECUTE, EXPLAIN
  EXECUTE, errors/notices flushed at once mid-batch. diff_psql.sh: lines between `@begin`/`@end` run as one psql
  script. Wire extended (109) identical; raw protocol probe (~30 scenarios) byte-identical. Regress diff lines:
  prepare -> pass, psql 4382 -> 1219, psql_pipeline 404 -> 41, plancache 296 -> 197. Startup: initdb catalog cache
  `build/postgres.initdb-cache` keyed by the build fingerprint (tools/build.sh deletes it), 4.6 s -> 0.48 s;
  LOUP_PG_INITDB_CACHE=off disables it. OPEN, IMPORTANT: server RSS grows per statement — simple query ~77 KB (on
  main before 11d too), unnamed Parse/Bind/Execute ~116 KB, Bind+Execute prepared ~11 KB, SQL EXECUTE ~24 KB; cause
  unknown, leakcheck does not cover sessions; scripts in $LOUP_PG_SCRATCH/wave11-extproto/scripts/ (leak_ext.py,
  leak_run.sh). Agent notes: `portal`, `final`, `gen` reserved; natively `let d = obj.bytesField` copies all bytes.
- Wave 11 from NEXT below, at most 2 agents (worktree isolation, brief as in wave 10: build lock, ports 55xxx,
  scratch under $LOUP_PG_SCRATCH/<topic>, no full pg_regress, JOBS=2). Lead reviews, merges --no-ff, verifies (unit,
  native build, wire corpora), removes the worktree.
- Unchanged and waiting on the user: Link-AI monitor off (restart only when asked); native-and-guard-clobbers-var.md
  not filed; full pg_regress waits for Loup 1.36.2.
- RAM: upgraded 2026-12-09 to 64 GB (60 visible); decisions in HANDOFF.

## NOW
- 2026-12-06 (lead): toolchain Loup Lite 1.36.1 (user: better perf and memory; 1.36.0 kept in ~/.loup-1.36.0),
  verified: 149/149 unit files, build 33 min / 7.5 GB peak, wire corpora select-basics/types-session/planner/json/
  syntax-errors identical, numeric/datetime/bytea/regex native checks 0 mismatches, parse leakcheck ok.
  Node classes ResultPlan / StringValue (no class takes a Loup built-in name; tools/nodes/node_model.py, enforced
  by the generator). bin/initdb/initdb.loup: template0 + postgres databases (the storage merge had only template1).
  Storage clean-up merged: tools/lint/error_locations.py (run by tools/test.sh; baseline holds 178 wrong lines in
  other areas: optimizer 120, adt 31, executor 13, parser 6, fmgr 4, ...), ErrorData schema/table/column/datatype/
  constraint fields, xid/cid functions (fmgr 1,284/3,149). tables.cases: left only planner (inlining, RTE_SUBQUERY
  in INSERT ... SELECT) and executor (IndexScan) gaps.
  Planner 2 merged (e98d207): sublinks, outer joins, set ops, CTEs, LATERAL, PHVs, grouping sets, inlining, LIKE/regex
  index quals, table functions; 13,098/15,328 regress plans identical natively. Remaining plan gaps: 1,208 records
  need unimplemented fmgr functions; parallel_safe (SPI cursorOptions) 198; Sort/Unique startup cost 146; utility
  statements 43; eager aggregation 31. Parameterized nested-loop plans are fenced with notYet (native stack overflow
  in libOS release: status/loup-asks/native-release-recursion-param-nestloop.md).
  FIRST pg_regress score on main e98d207: 1/243 (md5). Causes: the server dies silently ~101 s into group 3
  (geometry/horology/regex/... 19 parallel), so ~180 later tests get "connection refused". Diagnosed: opr_sanity's
  pg_proc self-joins (9M row pairs) grow the native server to 7.8 GB (alone it answers correctly, 0 rows); with an
  agent's 7.5 GB build alongside, the kernel kills it. Cause: Loup never frees Result payloads natively
  (ak_18RDPN0DADN9); Loup fixed it on main (per-site verdict, loup#2500 VBP-2), ships in 1.36.2. Until then run
  pg_regress only when no native build is running, and re-measure on 1.36.2;
  test_setup fails (VACUUM x18, CREATE FUNCTION x8, INHERITS x5, CTAS, CreateRangeStmt, GRANT, opclass, tablespace,
  CREATE TYPE) so later tests lack its tables; missing builtins 1,574 (range_constructor2 353, multirange_in 116,
  pg_input_is_valid 97, range_in 71, extract_date 70, box_in 69, macaddr8/cidr_in 56, numeric_to_char/number 46).
  Wave 7: test_setup DDL merged (0a20eb5): VACUUM/ANALYZE (relpages/reltuples/relallvisible and pg_statistic match
  the reference for test_setup's tables), CTAS/SELECT INTO, INHERITS, CREATE FUNCTION (sql/internal; regress.so via a
  registry, only binary_coercible runs), btree/hash opclasses, GRANT/REVOKE, tablespaces (in place), enums, COPY via
  heap_multi_insert. test_setup diff 245 -> 62 lines (left: point_in/path_in, CreateRangeStmt). Full suite 2/243,
  no crash (run with the build lock free).
  Range/multirange merged (93658df): diff_ranges 924/1,123 identical; rangetypes regress diff 2,074 -> 409 lines,
  multirangetypes 3,804 -> 335; CREATE TYPE AS RANGE; pg_input_is_valid; fmgr 1,457. Not built natively after its
  last two fixes (multirange(anyrange), subtype_opclass). Open: range_typanalyze (ANALYZE on a range column may
  fail), range GiST/SP-GiST, DROP TYPE, pg_input_error_info (needs SRFs in FROM returning rows).
  Geometry merged (b6eebef): all of geo_ops.c; diff_geo 13,561/13,561 function cases, 524/588 SQL natively; circle
  passes; geometry diff 5,141 -> 32 lines; fmgr 1,695/3,149. First native build of the range merge was clean.
  Indexes merged (dfb5f0f): IndexScan/IndexOnlyScan/Bitmap* executor nodes (catalog index plans run), nbtree for
  heap tables, CREATE/DROP INDEX, maintenance + HOT, VACUUM of indexes, plancat. create_index 3,809 -> 3,300,
  btree_index 742 -> 670. Open: PRIMARY KEY/UNIQUE constraints, expression/partial indexes, MIN/MAX via index,
  predtest on x = ANY(array), REINDEX.
  2026-12-07 on main 75dce27 (native build 21 min, peak 10.4 GB): wire corpora select-basics, types-session,
  planner (53/53), json, syntax-errors, jsonpath identical; tables differs only on EXPLAIN and pg_get_expr; indexes
  only on known index gaps. tools/test.sh 196/196.
  Fixed: VALUES(n.*) over a zero-column table panicked the server (select.sql), which made every later regress
  test fail; native miscompile in lookupTypeCacheOperators (ANALYZE / DISTINCT on json, point) worked around with
  nested ifs (status/loup-asks/native-and-guard-clobbers-var.md, not filed yet).
  pg_regress: the full schedule was stopped by Claude Code for low memory (the server alone passes 12 GB in the
  opr_sanity group: the Result-payload leak fixed in Loup 1.36.2). Not restarted; last complete run (without
  opr_sanity, before the panic fix) 3/242. Link-AI monitor off since a memory stop; restart only when asked.
  diff_plan on 75dce27 (native plan runner, 14 min / 9.2 GB build): 13,599/15,328 regress plans identical (was
  13,098 at e98d207); left: 710 unimplemented fmgr functions, parallel_safe 198, Sort/Unique startup cost 146,
  utility statements 43, eager aggregation 31, time zone abbreviations MSK/VET 27, ICU collations 22.
  Wave 8 merged, verified on main b1c2349 (198/198 unit files, native build, wire corpora: select-basics,
  types-session, syntax-errors, planner, json, jsonpath, constraints (new, 62 cases), explain (new, 45 cases)
  identical; tables differs only on pg_get_expr; indexes only on the known index gaps):
  - E10.2 part (e0c6daf): CREATE TABLE PRIMARY KEY / UNIQUE (NULLS [NOT] DISTINCT, INCLUDE) / NOT NULL / CHECK, catalog
    rows, enforcement on INSERT/UPDATE/COPY. Regress diff lines: constraints 2,671 -> 2,129, create_table 1,436 -> 1,397,
    create_index 2,897 -> 2,875. Open: ALTER TABLE (none yet), deferred unique checks (checked per row), EXCLUDE, FK,
    pg_get_constraintdef.
  - E08.10 (49b2cd6): EXPLAIN all four formats, COSTS/VERBOSE/ANALYZE (TIMING/SUMMARY/BUFFERS OFF); ruleutils.loup
    deparser (deparse_expression/get_rule_expr). explain.sql 809 -> 801 lines (blocked on plpgsql explain_filter).
    Open: Sort Method/Memory, BUFFERS/WAL/SETTINGS/SERIALIZE, EXPLAIN EXECUTE, parallel, Heap Fetches; SELECT INTO
    fails; multi-statement queries send per-statement output (notice order differs from upstream).
  - Fixed (1e9d2eb, merged b09ef5e): btree page splits always took the leftmost split point (nbtsplitloc sorted a
    copy of the split-point list: lists are values in Loup), so each rising insert split and added a page: 6,000 rows
    gave 41,281 index pages (reference 19), O(index) time and memory per row. Now flat: 1,000 PK inserts 0.10-0.13 s,
    RSS +0.5 MB per batch; relpages equal the reference for rising/falling/scattered/duplicate/text/2-column keys.
    Still ~10x slower than upstream per row. Open: planner throws "parallel index scans is not supported yet" for
    indexes over 64 pages instead of skipping the partial path (indxpath.loup:468); index scans with heap fetches
    grow RSS ~117 bytes per fetch natively. The tcop unit files take ~160 s each (interpreted setup, not inserts).
  - ruleutils catalog deparsers (6d34967, merged c3253bd): pg_get_expr, pg_get_constraintdef, pg_get_indexdef (pretty
    mode), pg_describe_object (objectaddress.loup), format_type, pg_get_userbyid, pg_table_is_visible; wire tables and
    ruleutils (24 cases) identical; fmgr 1,719/3,149. psql \d t still fails: no pg_roles view (no views at all yet);
    \d+ needs col_description, \di+ pg_table_size; ARRAY(subquery) in a join gives "datum is Word, not Array".
  Verified on main b09ef5e: 199/199 unit files, native build, all wire corpora identical except indexes (known gaps).
  Wave 9: sequences merged (30b1372 -> e4587e5): CREATE/ALTER/DROP SEQUENCE, nextval/currval/setval/lastval,
  pg_sequence_last_value, pg_get_serial_sequence, serial/bigserial/smallserial, GENERATED AS IDENTITY, OVERRIDING;
  wire sequences (78 cases) identical. Regress diff lines: sequence 832 -> 231, identity 942 -> 610, delete 39 -> 4,
  returning 913 -> 728. Open: ALTER SEQUENCE RENAME/OWNER/SCHEMA (no ALTER TABLE yet), TRUNCATE RESTART IDENTITY,
  pg_sequence_parameters, pg_sequences view, privileges. indxpath (19b5993): partial index paths are dropped (no
  Gather) instead of failing; 120,000-row serial PK table inserts in 4.4 s natively and its index plans work.
  Verified on main ab1f65a: 200/200 unit files, native build, wire corpora identical except indexes (known gaps).
  Views merged (f2690ee -> 47b679d): CREATE [OR REPLACE] [TEMP] VIEW, DROP VIEW (CASCADE/RESTRICT
  over pg_depend), the _RETURN rule, rewriter view expansion, pg_get_viewdef/pg_get_ruledef, system_views.sql run
  at startup (99/102 commands: CREATE RULE pg_settings_u/_n and a column-privilege REVOKE fail). Also: fmgr_sql
  (non-inlined SQL functions, so psql's col_description/obj_description and \d+ work), ARRAY sublinks,
  CURRENT_USER/SESSION_USER/CURRENT_CATALOG, aclitem in heap tuples and Consts, pg_rewrite descriptions, SELECT INTO
  natively. Wire views (67 cases) identical with \d, \d+, \dv, \dt. Regress diff lines: create_view 2023 -> 1453,
  constraints 1348 -> 842, create_index 1490 -> 1354, inherit 3271 -> 2741, select_views 1511 -> 1179, create_table
  771 -> 771. Open: CREATE RULE, updatable views, security_barrier/check_option at run time, setup_privileges,
  COMMENT/initdb descriptions, pg_settings (SRF in FROM returning rows), pg_table_size. Startup is now ~4.3-4.5 s
  (bootstrap ~2.3 s + system_views ~2.1 s); loup_server.sh now waits up to 30 s (fc7328f). Still a problem to fix.
  Verified on main fc7328f: 206/206 unit files, native build, wire corpora identical except indexes (known gaps).
  pg_regress 2026-12-07 23:03 on fc7328f (full schedule minus opr_sanity): stopped at test 55 (pg_ndistinct), 4/55 ok
  (test_setup, md5, circle, comments), probably killed for low memory: server RSS 4 GB at 1 min, 11 GB at 3 min,
  12.9 GB at the end (scratch lead/regress-rss.log). So the leak is not only opr_sanity; type_sanity (140 s) and
  stats_import (79 s) are heavy. No JSON written; tests/compat latest is still the 3/242 run of 2026-12-07 10:41.
  Do not rerun the full schedule until Loup 1.36.2 (Result-payload release) or unless asked; meanwhile run it in
  groups with a server restart between them.
  Wave 10 merged 2026-12-08:
  - ALTER TABLE E10.1 (7120ea1, 358bfdc, 88dfb13 -> 19e9d1d): ADD COLUMN (missing values, rewrite for volatile
    defaults), DROP COLUMN, SET/DROP DEFAULT and NOT NULL, ADD/DROP CONSTRAINT CHECK/UNIQUE/PK/NOT NULL (NOT VALID +
    VALIDATE), ALTER COLUMN TYPE USING (rewrite, index/constraint rebuild), RENAME (also via ALTER INDEX/SEQUENCE/
    VIEW), SET SCHEMA, OWNER, SET/RESET options, STATISTICS/STORAGE, REPLICA IDENTITY, INHERIT/NO INHERIT; wire
    alter_table identical. Regress diff lines: alter_table 3089 -> 1953, inherit 2662 -> 2205, constraints 810 -> 676,
    sequence 229 -> 198. Open (fail with "not supported"): FK, partitions, identity/generated ALTERs, triggers, rules,
    RLS, ALTER CONSTRAINT (~60 uses in inherit/constraints), SET LOGGED/TABLESPACE/ACCESS METHOD, CLUSTER ON, OF.
  - SRFs E12.1 part (99cdd4e -> 93a560d): composite Datum with its own column types, record_out/ROW/field selection/
    whole-row Vars, funcapi get_call_result_type, materialize + value-per-call SRFs, FunctionScan column definition
    lists / ORDINALITY / ROWS FROM, SQL functions RETURNS SETOF/TABLE/OUT/record (check_sql_stmt_retval),
    pg_show_all_settings (pg_settings), current_setting/set_config, pg_input_error_info, pg_get_keywords; wire srf (52)
    identical. Regress diff lines: rangefuncs 2389 -> 1909, guc 486 -> 376, rangetypes 629 -> 510, int2 and boolean
    -> 0. System views returning rows: 11/86 (rest: pg_stat_get_* functions, eager aggregation, server introspection
    SRFs, a few small functions; pg_timezone_abbrevs hits "unrecognized node type: 6" in union pull-up). Open: SQL SRF
    inlining (EXPLAIN shows Function Scan), internal query position for body errors, CREATE TYPE (composite),
    DROP FUNCTION/TYPE, pg_typeof, pg_num_nulls.
  Verified on main 19e9d1d: 207/207 unit files, native build, wire corpora identical except indexes (known gaps).
  Verified on main 93a560d: 208/208 unit files, native build, wire corpora identical except indexes (known gaps).
  Verified on main bfbf46a (wave 11a+b): 212/212 unit files, native build, wire corpora identical except indexes.
  KNOWN CRASH on main: subselect's "No ANTI JOIN: inner side is nullable" query kills the server (every later
  regress test then fails): fix first in wave 11.
  E09.16 merged (7a54984): jsonpath 1,357/1,362 and sqljson 426/463 natively, JSON_TABLE end to end; jsonpath
  executor 12-20x slower than upstream (the jsonb builder in jsonb_util.loup dominates whole-object results);
  diff_analyze 30,672/31,999 identical. Native checker builds in diff_syntax now take the build lock (61ca3bc).
  Earlier: jsonpath/SQL-JSON (jsonpath
  1,354/1,362 natively but 17-40x slower than upstream; sqljson 362/463; to_timestamp/to_date 4,936/4,936).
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
- Decided by the user 2026-12-06: on-disk format is ours; one native build at a time (tools/bin/loup flock);
  Loup bugs go to Loup's lead as Link-AI asks.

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
Wave 12 (lead, 2026-12-09; resumed with 3 agents after the RAM upgrade: a, b, c = PL/pgSQL):
a. Server RSS grows per statement (simple query ~77 KB, unnamed extended round ~116 KB): a session-level leak
   harness (repeat N statements against build/postgres, RSS before/after) and the fixes it finds.
b. predtest.c (operator predicate proofs: partial-index use, "predicate proofs not supported" in pg_depend quals
   and the FK referenced-side DELETE), partial indexes, indexes on expressions, the hash AM; TRUNCATE.
Then (more agents after the RAM upgrade): PL/pgSQL (blocks most of triggers, plancache, many others),
partitioning, roles/privileges, COMMENT, pg_sleep.
Wave 11 (done 2026-12-09: 1-4 merged; 5 waits for Loup 1.36.2):
1. The subselect server crash (anti-join query above); CREATE SCHEMA / CREATE TYPE (composite) / DROP FUNCTION/TYPE
   (block much of rangefuncs and alter_table).
2. CREATE RULE + updatable views (E10.5/E10.6); ALTER CONSTRAINT; foreign keys (E10.2 rest).
3. to_char/extract (E09.9); network types (E09.13); MIN/MAX via index (preprocess_minmax_aggregates).
4. E01.7 extended query protocol; startup time (bootstrap + system_views.sql ~4.4 s).
5. On Loup 1.36.2: re-measure server RSS and run the full pg_regress schedule.
Later: E00.10 TAP runner; E00.11 scoreboard posting; E00.15 regress.so helpers.
