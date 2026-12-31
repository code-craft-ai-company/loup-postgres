# Wave 15d: Loup's main as the toolchain (2026-12-28)

- The toolchain is Loup's `main` with three commits of ours (`tools/toolchain-commit`, `tools/build_toolchain.sh`):
  a string from an override of a throwing method is released once
  (status/loup-asks/throwing-base-method-double-release.md), loup-llvm no longer copies whole-program tables for each
  function, and `LOUP_LLBE_MAP` for the profiler.
- SIMD: files are read and written into the lists in place, CRC, SHA-256, page checksums and AES-GCM by the processor's
  instructions (`tools/simd/`, specs/performance.md). Constants for vector code lie in `fixedWords` memory
  (status/loup-asks/global-list-argument-may-be-a-freed-copy.md).
- Block loops copy each block, so they are not used where speed matters
  (status/loup-asks/block-loop-copies-each-block.md).
- Incremental builds: `tools/build.sh --separate`. The server they give is half as fast
  (status/loup-asks/separate-builds-half-as-fast.md), so the normal build stays the whole program.
- Which of the older asks are answered: status/loup-asks/RECHECK-2026-12-29.md.

## After the merge of 62b848f (2026-12-29)
- Faster loops: texts in pages, copies and moves within pages, page-at-a-time filters and aggregates
  (`access/heap/page_batch.loup`, `executor/execBatch.loup`), index descent, index build, PL/pgSQL assignments, sorts.
  How they work and the two traps found on the way (lists given to function values are copied; a class object's header
  is larger in the whole server, so `simd_native.loup` looks for the page field at start): specs/performance.md.
- `byteAt` out of range ends the server and cannot be caught (status/loup-asks/native-byteat-out-of-range-is-fatal.md);
  a string cut in the middle of a character reached it through nondeterministic ICU collations (`utf8Extent`).
- Scoreboard: tests/compat/regress-each-2026-12-29.txt, 232 files, 184 identical, 12,491 diff lines, nearly all in
  waves 14o, 14p and 14q (eager and partial aggregation, COPY, pgstat, psql's info functions).
- rowtypes_alter differs in two places: a SQL function's plan is made anew after ALTER TYPE (upstream reuses it and
  raises), and expanded_record_identity gives a composite value, not an expanded record.

## Memory of replaced values (2026-12-29)
- Values replaced in rows, call frames and PL/pgSQL variables were never freed: a field named `minus` made the compiler
  give up on all lists of values. What the rule is and how to look: specs/performance.md, "Values that are never freed".
- Executor nodes share placeholder slots and states; a result relation's index, check and partition parts are set up
  when first used.
- `tools/scale/scale.py` compares how statements grow with size here and on a reference server.

## Upstream's TAP suites against the server (2026-12-29)
Run with Loup's `initdb`, `postgres` and client tools through PostgreSQL::Test::Cluster.
- **Pass:** initdb, pg_archivecleanup, pg_checksums, pg_config, pg_controldata, pg_ctl, pg_resetwal, pg_test_fsync,
  pg_test_timing, pg_verifybackup, scripts, oid2name, vacuumlo, dblink, bloom, auto_explain, pg_prewarm, pg_plan_advice,
  pg_stash_advice, pg_visibility 001, commit_ts, test_custom_rmgrs, test_extensions, test_shmem, test_escape,
  test_int128, test_json_parser, libpq 001-003 and 006, amcheck 001-004, pg_amcheck 001, 002, 004, 005,
  pg_combinebackup but 002 and 013, pg_dump 001, 004, 006, 010, 011, test_misc 001-004, 007-009, 013, recovery 002, 003,
  005, 008-010, 012, 014-016, 018, 021, 026, 032-034, 036, 037, 044, 045, 052-054, 056, 060, pg_basebackup 011, 012, 020
  and 030, pg_rewind but 007 and 008, authentication but 005 and 007, postmaster, icu, amcheck 006.
- **Wait for wave 14q** (pg_stat_*, psql's info functions): recovery 001, 004, 006, 007, 017, 019, 020, 023-025, 028-031,
  035, 038, 040-042, 046-051, 055, 057, 059; the subscription suite; pg_dump 002, 003, 005; pg_upgrade 002-004, 006, 007,
  009; psql 001, 020; pg_walsummary 002, 003; worker_spi; test_decoding 001; test_misc 005, 006, 010, 011, 015;
  test_slru 001; postgres_fdw 010; libpq_pipeline's "cancel"; pg_basebackup 010 (4 of 165 subtests) and 040; pg_rewind
  007, 008; authentication 007.
- **Wait for wave 14p** (COPY): recovery 027.
- **Cannot pass by design:** what writes or reads upstream's WAL and visibility map files (pg_waldump 001, recovery 039
  and 043, amcheck 005, pg_visibility 002), what kills one backend process with SIGKILL (recovery 013, 022: the sessions
  are threads of one process).
- ecpg is not on the roadmap; its preprocessor tests ran with upstream's binary only.

## After bed2bba (2026-12-30)
- Scoreboard: tests/compat/regress-each-2026-12-30.txt, 232 files, 190 identical, 9300 diff lines; what is left is in
  waves 14o, 14p and 14q but for a few lines.
- numeric adds in digit columns, texts and bytes are handled 16 at a time, a PL/pgSQL call site keeps its execution,
  CREATE TABLE AS in a function sees the function's variables, merge join selectivities are cached per clause.
- d41cc47 (b58): regress unchanged, isolation 135 of 139 (the same four), all wire case files. PL/pgSQL calls 6.5 to
  1.9 us. Memory: most statements of the leak list leave nothing behind now; texts had not been freed from 754bd02 to
  bed2bba (specs/performance.md, "Values that are never freed").
- 2 MB pages for the program's code and heap were tried and made no difference.
- One row by primary key takes 0.62 ms when the statement is parsed and planned each time and 0.13 ms when prepared (the
  reference: 0.06 and 0.04). 46% of it is the runtime (making, counting and freeing objects), 9% system calls, the rest
  is spread over thousands of functions, none above 2%.

## Differential fuzzing (E17.7, 2026-12-30)
- `tools/fuzz/diff_fuzz.py REFHOST REFPORT HOST PORT --kind K --seed N --queries N`: random typed queries on both servers,
  compared with SQLSTATE and LOCATION. Kinds: expr, input, query, dml, srf, json, poly.
- First campaign (about 45,000 queries against build b59): expressions, type input, set-returning functions, SQL/JSON
  and arrays differ nowhere but in the last digit of cbrt, erf, gamma and sin (glibc's own code is not ported) and in
  the ordered-set aggregates (wave 14o). Fixed: NULLs and dimensions of cstring[] typmods, text[] options and aclitem[];
  the pruning of a page that a uniqueness check visits (tables grew 3 times as large under rolled-back inserts).
- Every reference server table of the program has autovacuum off: ours has none yet (E05.8), and the plans follow the
  tables' sizes.
- The kinds `ddl` and `pl` (tables with CHECK constraints, generated columns, partitions; DO blocks) then found, all fixed:
  - PL/pgSQL cut expression text at byte offsets while counting characters, so any non-ASCII text in one failed to parse;
    COPY's error text made the same mistake.
  - CHECK constraints, generated columns, partition keys, trigger WHEN conditions, domain checks and ALTER TABLE's
    checks are folded before they are compiled (`executor/execPrepare.loup`, ExecPrepareExpr): a constant part that
    raises an error does so before any row is read, and a hidden one never does.
  - A PL/pgSQL query with variables is planned for their values in its first five runs, then with whichever kind of
    plan costs less (choose_custom_plan); it always had the plan for any values.
  - The NOTICE of a literal inside a PL/pgSQL query, a DO block or a SQL function's body points into that text
    (LINE and QUERY).
  - bit(int) and bit output of large values built several copies at 8 bytes a digit.
  - Selectivity of a boolean function call (function_selectivity), LOCATION lines of the regexp collation errors.
- A module that imports itself gives thousands of type-identity errors; `tools/lint/import_cycles.py` reports it now.
- The kinds `fn`, `trig` and `part` (SQL functions and prepared statements; triggers, updatable views and row security;
  partitioned tables): 900 scripts of the first two showed two bugs, both fixed: MERGE and ON CONFLICT DO UPDATE did not
  fire `UPDATE OF` statement triggers and gave row triggers only their own action's columns, and a PL/pgSQL expression
  that failed once in a transaction must report its later errors as SPI does. Partition key expressions are folded now.
- Builds b60 and b61, seeds 5, 7, 77 and 101 of every kind (about 25,000 scripts): SQL functions now plan for their
  arguments' values first, a row's NOT NULL columns are checked before its CHECK constraints are folded, a virtual
  column's expression is not folded for a table without rows, make_timestamp with the smallest year. What is left are the
  ordered-set aggregates (14o), plans that differ because the fuzz tables are bloated, and one NOTICE: upstream analyses a
  SQL function's body once per session, ours analysed it at every new call site, so a parse-time NOTICE came again (fixed
  in dca467f).
- Seeds 131 and 268 of kind `ddl`: CREATE INDEX folds the expressions of the table's extended statistics as upstream's
  plan_create_index_workers does (`checkIndexBuildStatistics`).

## After b63 (2026-12-30)
- Notices, warnings and infos carry the CONTEXT of the SQL and PL/pgSQL functions they come from, also while a function is
  inlined (`utils/error/error_context.loup`: one stack for all of them).
- rowtypes_alter: 34 to 24 diff lines with the per-session SQL function bodies.
- Isolation: 135 of 139, the same four as before (three need pg_stat_get_activity, wave 14q; deadlock-parallel reports
  its steps in another order).
- b64: isolation, regress and the wire cases as before. A one-row SELECT makes about 3,000 objects (4,600 on b63).
- A sweep of 400 statements for memory growth: caught errors, row values, `CREATE INDEX` with extended statistics and
  joins kept 130 to 1,900 bytes each. Four causes were in the compiler (`status/loup-asks/native-small-leaks-of-common-shapes.md`), the others in ad02a4a.
- Fuzz seeds 2001 and 2002 of eleven kinds (5,500 scripts, b64) found one difference: the columns of
  `select a from (select x from t order by x limit 1) s(a)` were named after the inner query (Limit and LockRows took
  their outer plan's descriptor instead of their own target list's).
- Fewer objects a statement: the parser's empty reductions, `GucSession.lookup`, small Bitmapsets and unions that equal
  one of their inputs, NodeList made with its cells.
- Three more kinds of fuzz scripts: `sess` (cursors, savepoints, sequences, prepared statements, settings), `nest`
  (derived tables with column aliases, plans, views) and `type` (enums, domains, composite and range types, altered and
  dropped). About 4,000 scripts on b64 showed: a table whose composite-type column went with `DROP TYPE ... CASCADE`
  could not be read any more (the relcache kept the old columns, RemoveAttributeById now changes the pg_class row);
  `to_jsonb` of a domain over date read the day number as a timestamp; GREATEST and LEAST of a domain found no
  comparison function; the constant part of a domain's CHECK is folded, and fails, when the domain is first looked at.

## After b66 (2026-12-31)
- Toolchain: Loup's `main` of this day (1.36.3) with one more fix (a `bytes` payload is a list of numbers): a statement
  with a row value kept 130 to 820 bytes, now none.
- `tools/fuzz/proto_fuzz.py` compares reply streams of damaged startup packets and message sequences. About 3,000 runs:
  what it found is in 6b2b581; what stays different is COPY (14p).
- A server without a data directory kept the WAL records of logical decoding for ever and copied them for every row;
  a failed WAL write is a PANIC at once, not at commit.
- All contrib suites on b66: as before, pg_plan_advice's `syntax` passes now.
- All 71 wire case files on b67: no difference but the reference's leftovers, OIDs, and 14o/14p/14q's functions.

## After b70 (2026-12-31)
- Toolchain: Loup's `main` of 2026-12-31 (block-based loops, SIMD). `tools/toolchain-commit` names the head of the loup
  branch, which adds two interpreter fixes: a program with one live finalizable object (an `io.buffer.Buffer`) marked its
  whole heap at almost every release. `loup test` of the server's modules now loads in about 2 minutes with 3.6 GB;
  `ruleutils_catalog_test` went from over 9 minutes to 2:41, `brin_types_test` from over 25 minutes to 8.
- Query identifiers were wrong for every query with a column (`Var.varnullingrels` was not read) and for DISTINCT FROM
  and NULLIF: found by a new fuzz kind `qid`, which compares the identifiers EXPLAIN VERBOSE shows. b71: 0 of 1,800 differ.
- Startup packets: 7,000 damaged ones showed one difference (a setting with bytes that are not UTF-8), fixed.
- System catalogs' TOAST tables grow with long comments and function bodies (test_decoding/rewrite reads their size).
- Contrib suites with `-D` on b70: what differs is 14o, 14p and 14q's, but for pg_stat_statements/parallel (a query
  runs without worker processes, so their counts are not there).
- b73 (57f8c2e): regress unchanged, isolation 135 of 139 (the same four), recovery TAP 25 of 58, each other one on the
  list above. A standby without a stream kept the WAL segment open that `restore_command` had replaced meanwhile, fixed.
- 114 unit files were run one by one, all pass now. The failures were outdated expectations or setups, but for the
  standby's segment.
- E17.7 again on b72: about 5,000 scripts and 600 message sequences; only ordered-set aggregates (14o) differ.
