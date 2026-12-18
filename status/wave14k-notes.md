# Wave 14k: SQL cursors and portals

Branch `worktree-agent-a6143265675056b70`, from main 91d02d6, main merged up to 70e49f3 (14h and 14j included).
Scratch: `$LOUP_PG_SCRATCH/wave14-cursors/` ($S below).

## State

Written:
- Portals. `source/backend/utils/mmgr/portalmem.loup` (utils/mmgr/portalmem.c): the session's portal table,
  creation levels and subtransaction ownership, pinning, MarkPortalActive / Done / Failed, AtEndPortals,
  AtSubEndPortals, PreCommitPortals (held cursors are persisted at commit; a failed or pinned portal makes
  COMMIT fail as upstream), pg_cursor() behind pg_cursors (`portalmem_fmgr.loup`).
- `source/backend/commands/portalcmds.loup` (commands/portalcmds.c): DECLARE [BINARY] [INSENSITIVE] [[NO]
  SCROLL] CURSOR [WITH | WITHOUT HOLD] FOR ..., PerformPortalFetch (FETCH / MOVE and their tags), CLOSE and
  CLOSE ALL, with upstream's errors (DECLARE outside a transaction block, WITH HOLD / SCROLL / INSENSITIVE with
  FOR UPDATE, SCROLL and NO SCROLL together, non-SELECT statements, empty names, cursor does not exist, already
  in use, "cursor can only scan forward", "portal ... cannot be run" after a failure, WITH HOLD inside a
  security-restricted operation).
- `source/backend/tcop/pquery_fetch.loup` (tcop/pquery.c): PortalStart for cursors, PortalRunFetch,
  DoPortalRunFetch (every direction: NEXT, PRIOR, FIRST, LAST, ABSOLUTE, RELATIVE, FORWARD / BACKWARD n / ALL),
  DoPortalRewind, PortalRunSelect, PersistHoldablePortal. The executor runs forward only: a SCROLL cursor keeps
  the rows it has read in a tuple store with tuplestore's read-pointer semantics, so moving back and forth
  matches upstream (including the positions after running off either end). A held cursor's rows (and its own
  copy of the row type) are stored at commit. The planner materializes a SCROLL cursor's plan that cannot run
  backward (planner.c), as EXPLAIN shows.
- WHERE CURRENT OF: `source/backend/executor/execCurrent.loup` (executor/execCurrent.c) through the cursor's
  ExecRowMark (FOR UPDATE / SHARE, including inheritance children and a CTE's FOR UPDATE) or the scan node that
  produced the row; nodeTidscan.loup (TID Scan, CURRENT OF and ctid = / IN / = ANY quals),
  optimizer/path/tidpath.loup; heap_get_latest_tid. LockRows records each row's TID, reports upstream's
  junk-column errors, and skips rows a later command of this transaction updated or deleted (TM_SelfModified).
  InitPlan builds es_rowmarks before the subplans' states (execMain.c's order), so a LockRows under a CTE
  finds its marks.
- PL/pgSQL: OPEN (bound, unbound, FOR EXECUTE ... USING, SCROLL / NO SCROLL), FETCH / MOVE in all directions,
  CLOSE, FOR over a cursor, refcursor values passed around and returned, CURRENT OF a cursor variable
  (transformCurrentOfExpr's cursor_param), all on the same portals.
- SQL functions: DECLARE / FETCH / MOVE / CLOSE in a function body (both the one-shot path and 14h's call-site
  executor state).
- The extended protocol's named portals share the portal table (creation time, pg_cursors rows).
- Fixes found on the way: tid constants (planner datum images and executor constants), so `ctid = '(0,1)'`
  works at all; SQL-function inlining parses with the session's search path (temporary tables were "relation
  does not exist ... during inlining"); inheritance children's row marks take the parent's strength
  (select_rowmark_type).

Shared files touched: xact.loup (pre-commit and subtransaction portal hooks), execMain.loup / execnodes.loup
(ExecRowMark, ExecRowMarkList, CurrentOfResolver; es_rowmarks built before the subplans), execScan /
nodeAppend / nodeIndexonlyscan / execProcnode / execTypes / execAmi, heapam.loup (heap_get_latest_tid,
heap_lock_tuple_test), planner / createplan / setrefs / allpaths / clausesel / subselect_finalize,
inherit.loup, plannerenv.loup, inline_hooks.loup, datumimage.loup, parse_expr.loup, simple_query.loup,
sqlfunc_session.loup, fmgrsession.loup, fmgrtab_record.loup + gen_fmgrtab.py (pg_cursor), pl_exec*.loup,
plpgsql.loup. fmgr: 2106 of 3149 implemented (main's 2105 + pg_cursor).

## Measurements

regress_each (diff lines; `tests/harness/regress_each.sh`). Before = bin-0 (main 91d02d6). main+14i = the
lead's int-14i binary (main 70e49f3 + wave 14i). After = bin-3 (this branch at f264d24, main 70e49f3 merged).
Logs: `$S/regress-before/summary.txt`, `$S/regress-main14i.log`, `$S/regress-after3.log`.

| Test | Before | main+14i | After |
| --- | ---: | ---: | ---: |
| portals | 1769 | 1769 | 18 |
| portals_p2 | 156 | 156 | 0 |
| plpgsql | 155 | 147 | 25 |
| hash_index | 18 | 10 | 8 |
| tidscan | 254 | 254 | 9 |
| with | 164 | 164 | 164 |
| rowsecurity | 603 | 435 | 314 |
| updatable_views | 126 | 126 | 126 |
| select_views | 903 | 903 | 903 |
| tablesample | 351 | 351 | 337 |
| transactions | 234 | 234 | 64 |
| prepare | 0 | 0 | 0 |
| join | | 3306 | 3306 |
| subselect | | 1093 | 1080 |
| aggregates | | 1802 | 1802 |
| triggers | | 67 | 67 |
| alter_table | | 956 | 978 |
| privileges | | 1685 | 1704 |
| matview | | 6 | 6 |

alter_table and privileges: every line After has more than main+14i is a 14i feature this branch does not
have yet (gist indexes, REINDEX, CREATE INDEX CONCURRENTLY), checked by diffing the two diffs; the cursor
lines of privileges (WITH HOLD in a security-restricted operation) are gone. None of the remaining lines of
with, rowsecurity, updatable_views, select_views or tablesample is about cursors.

Wire corpora: all 42 `tests/compat/wire/*.cases` identical to reference 19.0 with bin-3, the new
`cursors.cases` included (203 cases): `$S/wire-bin-3/summary.txt`.

Native memory (`$S/fetchleak.sh <bin> <passes> 3000`, RSS growth per pass, 4 passes):

| Phase | bin-3 | main+14i |
| --- | ---: | ---: |
| sql: 3000 FETCH / MOVE statements on open cursors | 22.7 MB (~7.6 KB a statement) | |
| one: 3000 `SELECT n` | 114 MB (~38 KB a statement) | 113 MB |
| hold: 50 WITH HOLD cursors declared, fetched, closed | 11.1 MB | |
| pl: FOR over a cursor, 100,000 rows | 79.3 MB | |
| plq: FOR over a query, 100,000 rows | 79.1 MB | 71.0 MB |
| plint: `FOR i IN 1..5000 LOOP s := s + i`, 100,000 iterations | 9.4 MB | 1.4 MB |

So a FETCH costs less than the pre-existing ~38 KB of every simple-protocol statement, and a FOR over a cursor
costs what a FOR over a query does.

**Open regression (plint row).** Natively this branch leaks the replaced Datum (~40 bytes) on every in-place
write of ParamListInfo.refs, so every PL/pgSQL assignment and every FOR-loop step does: lpa (`FOR ... LOOP
NULL`) 54 bytes an iteration against main's 14, lpb (`s := 1`) and lpc (`s := s + 1`) 93. That is also the
8 MB a pass between plq on bin-3 and on main. loup-llvm's IR shows why: main emits `__loup_p2_list_old` (release
the old element) at 29 sites, this branch at 13, and the 16 missing are exactly the ParamListInfo.refs writes,
in functions this wave did not change. What made loup-llvm stop proving those writes safe is not found.
Rewriting the branch's two new element reads of that field (d131059 with typed locals, 0ca5f88 with pushes
onto a local list) left the count at 13, so both are reverted (9647eda: the source is f264d24's again). Small
repros of each read shape keep the call. Details, numbers and how to look:
`status/loup-asks/native-paramlistinfo-refs-writes-not-released.md`. The EState change of ce0b729 is harmless
but was not the cause.

Unit tests: full suite on bf57ea2 (`$S/unit-full.log`): 173 passed, 0 failed, 80 timeouts at 300 s; the 80
rerun with `--timeout 2400` (`$S/unit-rerun.log`): 78 passed, 2 failed, both fixed and rerun on the final
source: lockrows (a CTE's FOR UPDATE, f264d24; `$S/ut-lockrows.log`) and indexes (`$S/ut-indexes.log`, passes
on the merged source: the failure was the pre-merge source). cursors, plpgsql_cursor, sqlfunc, matview, fmgr
pass after the last merge (`$S/ut-final.log`).

`loup check` exit 0 on the merged source (`$S/check-full2.log`); error_locations lint exit 0; no import
cycles; `tools/leakcheck/dupfuncs.py` lists the same 194 names as main.

## Left

- The native ParamListInfo.refs regression above: PL/pgSQL assignments leak ~40 bytes each natively. To find
  the trigger, bisect by building IR only (`$S/irbuild.sh`, ~75 min) and counting `__loup_p2_list_old`, or ask
  the Loup team with the two IRs.
- portals: a VOLATILE SQL function called from a cursor's query does not see rows inserted after the cursor
  was opened (count_tt1_v 1 against 2): SQL functions take no new snapshot per statement (the same gap as
  transactions' lines near 787 / 797). The Index Only Scan on onek needs create_index's indexes.
- tidscan: `pg_locks` shows no SIReadLock (serializable predicate locks are not modelled).
- transactions: read-only transactions (`transaction_read_only` and its errors).
- plpgsql: debug_parallel_query, a %TYPE notice.
- Pre-existing, not this wave: every simple-protocol statement grows the backend by ~38 KB natively, and a
  PL/pgSQL FOR over a query by ~700 bytes a row.
