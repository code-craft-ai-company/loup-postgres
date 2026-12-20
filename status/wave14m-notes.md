# Wave 14m: the BRIN index access method (agent 14m)

Branch `worktree-agent-af561633c92083c43`. Scratch: `$LOUP_PG_SCRATCH/wave14-brin`.

## What works

- `source/backend/access/brin/` ports brin.c, brin_minmax.c, brin_inclusion.c (in brin_minmax.loup),
  brin_bloom.c, brin_minmax_multi.c, brin_revmap.c with brin_pageops.c (brin_revmap.loup), brin_tuple.c and
  the shared declarations (brin_private.loup). brin_xlog is not ported: our WAL design logs pages.
- Operator classes come from the catalog: the opcinfo function's prosrc picks minmax, inclusion, bloom or
  minmax-multi for every upstream type; the strategy operators are looked up per (subtype, strategy) once
  per scan (minmax_get_strategy_procinfo and its siblings); the distance functions of minmax-multi by
  prosrc.
- CREATE INDEX ... USING brin: pages_per_range, autosummarize (stored; autovacuum's summarize requests are
  not recorded), the opclass options n_distinct_per_range, false_positive_rate (real options, with
  reloptions.c's errors) and values_per_range. Build scans the heap range by range
  (`heapam_index_build_block_scan`, split out of `heapam_index_build_range_scan`).
- Inserts summarize into the existing range (brininsert); HOT updates: BRIN columns are "summarized"
  attributes (ExecOpenIndices), an update that changes only them stays HOT and calls
  ExecInsertSummarizingIndexTuples.
- brin_summarize_new_values, brin_summarize_range, brin_desummarize_range with upstream's errors and
  LOCATION lines; VACUUM summarizes new ranges (brinvacuumcleanup) and sets the index's relpages/reltuples.
- Bitmap scans return lossy pages; TIDBitmap keeps upstream's page semantics for union/intersection with
  exact TIDs; the bitmap heap scan reads every tuple of a lossy page and rechecks it. EXPLAIN ANALYZE shows
  `Heap Blocks: exact=N lossy=N` (show_tidbitmap_info; btree bitmap scans now show their exact pages too).
- brincostestimate (upstream's formula, correlation from pg_statistic), amutils properties for brin.
- Outside BRIN, found through brin.sql: a SET run by a PL/pgSQL or SQL function now reaches the planner for
  the statements the function plans next (the session rebuilt its planner settings only between top-level
  statements); INSERT ... RETURNING reads the new row's ctid, xmin, cmin and tableoid (it raised "cannot
  retrieve a system column in this context").
- pg_lsn_hash(_extended), hashvarlena(_extended) (bloom's hash support functions).
- Wire corpus `tests/compat/wire/brin.cases`; unit tests `tests/unit/storage/brin_sql_test.lpscr`,
  `brin_types_test.lpscr` (minmax, inclusion over every type), `brin_types_multi_test.lpscr` (minmax-multi,
  bloom over every type).

## Measurements

Regress diff lines (`tests/harness/regress_each.sh`). Before: wave 14n's final binary (dac8689, the code of main
6cd08a2; `$LOUP_PG_SCRATCH/wave14-privileges/bin-2`). After: this branch's final build (0a3603f, main 6cd08a2
merged; `$LOUP_PG_SCRATCH/wave14-brin/bin-4`). Logs: `wave14-brin/regress-main14n.log`, `regress-4.log`.

| test | before | after |
|---|---|---|
| brin | 438 | 0 |
| brin_bloom | 187 | 0 |
| brin_multi | 488 | 2 (TOAST) |
| amutils | 33 | 0 |
| create_index | 85 | 85 |
| gist / gin / spgist / btree_index / hash_index | 0 | 0 |
| alter_table | 934 | 934 |
| vacuum | 283 | 281 |
| opr_sanity | 37 | 37 |
| psql | 1189 | 1189 |
| stats | 1875 | 1839 |
| indexing | 82 | 63 |

Wire corpora: all 46 identical with the final build (`wire-all-4.log`; new `brin.cases`, 28 cases).

The one-statement-per-line split (18011ee) was rebuilt natively (`bin-5`, 18011ee): every regress count above
is the same (`regress-5.log`), the 46 wire corpora are identical (`wire-all-5.log`), BRIN bitmap growth 98.6 MB
per pass (`brinleak3-5.log`). Unit suite: 270 of 270 files pass (`loup test --strict --jobs 2 --timeout 2400
tests/unit` on 0a3603f, `unit-full-4.log`); the BRIN and TIDBitmap tests again on 18011ee (`ut-fmt.log`).
`loup check` exit 0 on 18011ee (`lc-5.txt`); `tools/leakcheck/dupfuncs.py` lists the same 258 names as main.

Native memory, one session, 500 queries per pass on a 20000-row table (`brinleak2.sh`), RSS growth per pass:
BRIN bitmap 98.8 MB, btree bitmap 91.6 MB (bin-4, `brinleak3-4.log`); seq scan 81.0 MB (bin-3); main c2e0628's
binary: btree bitmap 91.4 MB, seq scan 81 MB. Every query grows on main already; BRIN's extra is the per-range cost below.

## What is left

- brin_multi: 2 diff lines left, one 65 KB numeric value raises "row is too big" (no TOAST yet).
- autosummarize is stored but does nothing: there are no autovacuum work items (AutoVacuumRequestWork), so
  a full range is summarized only by VACUUM or brin_summarize_*.
- INSERT RETURNING system columns covers the plain INSERT only: partition-routed inserts, ON CONFLICT and
  UPDATE/DELETE RETURNING ctid still raise "cannot retrieve a system column in this context".
- The TIDBitmap is a sorted list of TIDs plus a sorted list of lossy pages, not upstream's hash table of
  page entries: there is no lossification under work_mem (tbm_lossify), so a btree bitmap never shows
  `lossy=` and `Heap Blocks` counts can differ from upstream's when work_mem is tiny.
- Native memory: every query grows the server by 38-180 KB on main already (see Measurements); a BRIN
  bitmap scan is in the same range as a btree bitmap scan. On top of that a BRIN scan grows by about
  40-50 bytes per range it checks (646 ranges at pages_per_range=1: 79 MB per 500 queries against 66 MB at
  pages_per_range=64; IS NULL keys, which skip the consistent function, grow nothing per range). Standalone
  probes of the consistent path (`$LOUP_PG_SCRATCH/wave14-brin/leakprog`, six modes: the strategy-operator
  call, the column helpers, virtual dispatch, a replica of the per-range loop) grow nothing, so the cause
  is not isolated; it is likely the program-wide Datum payload rule (CLAUDE.md) applied to the per-range
  Datums.

## One statement per line (user rule, 2026-12-19)

The user asked that every Loup statement have its own line (a debugger's address for it, and what a stack
trace names). This wave's code follows it: commit 18011ee split 352 lines (the BRIN modules, the unit tests and
the lines this wave adds to shared files; whitespace only, checked per line). `tools/lint/one_statement_per_line.py`
does the split (`--check` to list). The rest of the tree is not touched here: it holds 31301 such lines in
1006 files (source/ and tests/unit, generated fmgr tables excluded), and rewriting them in a wave branch would
conflict with every wave in flight; the lead can run the tool over the tree at a quiet merge point, teach
tools/fmgr/gen_fmgrtab.py the same, and add the rule to CLAUDE.md.

## Shared files touched

Outside `source/backend/access/brin/` (all small, additive):
- access: common/heaptuple (summarized attrs), hash/hashfunc (hashvarlena), heap/heapam_handler
  (block-range build scan), heap/vacuumlazy (amvacuumcleanup for brin), index/amapi, index/genam
  (TIDBitmap: lossy pages kept apart), index/indexam (BitmapFetcher.pageMaxOffset/fetchExact).
- catalog/index; commands: explain (Heap Blocks), indexcmds (brin reloptions/opclass options), sequence.
- executor: execIndexing (summarizing indexes), nodeBitmapHeapscan (lossy pages), nodeBitmapIndexscan
  (BRIN ntuples), nodeModifyTable (INSERT RETURNING system columns).
- optimizer/util: datumimage, plannerenv (plannerSettingNames moved here from simple_query).
- tcop: simple_query, utility (SET inside a function refreshes the planner settings).
- utils/adt: amutils, pg_lsn, selfuncs_index (brincostestimate); utils/fmgr: fmgrsession and the generated
  fmgrtab_array/int/reg; tests/unit/fmgr/fmgr_test.lpscr (implemented count 2173 after merging 6cd08a2),
  tests/unit/adt/adt_api_test.lpscr (int adapters 239: pg_lsn_hash, pg_lsn_hash_extended).
