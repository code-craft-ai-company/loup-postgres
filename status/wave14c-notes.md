# Wave 14c: row-level security and updatable views

Branch `worktree-agent-a0a37d98259c5b82a`, from main 854ae81 (adc93ce). Scratch:
`$LOUP_PG_SCRATCH/wave14-rls-views/` ($S below).

## State

Written:
- Row-level security. `source/backend/commands/policy.loup` (commands/policy.c): CREATE / ALTER / DROP POLICY,
  ALTER POLICY ... RENAME, RelationGetRowSecurityPolicies (reverse name order, as the index scan + lcons gives),
  dependencies (AUTO on the table, NORMAL on what the expressions use), the errors with upstream's lines.
  `source/backend/utils/misc/rls.loup` (utils/misc/rls.c): check_enable_rls, the running row_security setting.
  `source/backend/rewrite/rowsecurity.loup` (rewrite/rowsecurity.c): get_row_security_policies for SELECT /
  INSERT / UPDATE / DELETE / ON CONFLICT / MERGE (security quals, WITH CHECK options, restrictive policies,
  default deny), hooked into fireRIRrules with the policy recursion error. ALTER TABLE ENABLE / DISABLE / FORCE /
  NO FORCE ROW LEVEL SECURITY. The executor's WITH CHECK kinds (RLS insert / update / conflict, MERGE, view
  conflict) and execMain.c's messages. Plans are invalidated when the role or row_security changes
  (plancache dependsOnRLS). row_security_active(oid / text). COPY FROM refused under RLS (copy.c:253); COPY TO
  under RLS reports "not supported yet" (it needs COPY (query) TO). DROP TABLE drops the table's policies, and
  reports / cascades to the policies of other tables whose expressions use it (tablecmds dropInheritanceDependents).
- Foreign keys under RLS: ri_triggers runs its queries as the owner of the table they read or change, with
  SECURITY_NOFORCE_RLS (ri_PerformCheck); RI_Initial_Check runs as the bootstrap superuser when either table has
  RLS (upstream falls back to per-row checks as the owner: same answer). ri_ReportViolation leaves the key out
  ("Key is not present in table ...") when RLS or privileges hide it; BuildIndexValueDescription does the same
  for unique violations (no DETAIL).
- Views with INSTEAD OF ROW triggers as INSERT / UPDATE / DELETE targets: view_has_instead_trigger in
  RewriteQuery, ApplyRetrieveRule's copy of the view RTE as the result relation and its junk "wholerow"
  (rewriteHandler.c), ExecIRInsertTriggers / ExecIRUpdateTriggers / ExecIRDeleteTriggers (trigger_exec.loup),
  the executor's view path (nodeModifyTable.loup execViewRow; CheckValidResultRel accepts a view with the
  trigger). Statement triggers on the view fire. relation_is_updatable counts the triggers (include_triggers).
  rewriteValuesRTE gives such a view NULL for a DEFAULT without a view default.
- INSERT ... ON CONFLICT DO UPDATE / DO SELECT through an auto-updatable view (rewriteTargetView: SET resnos,
  the new EXCLUDED RTE, WCO_VIEW_CONFLICT_CHECK).
- SELECT ... FOR UPDATE / NO KEY UPDATE / SHARE / KEY SHARE: preprocess_rowmarks (modifytable.loup, with
  CheckSelectLocking), the junk ctid / wholerow columns (add_rowmark_junk_columns, also for plain SELECT),
  create_lockrows_path under LIMIT, create_lockrows_plan, setrefs, finalize_plan (epqParam), the set-operation
  (planner.c:1817) and nullable-side (initsplan.c:2085) errors, `source/backend/executor/nodeLockRows.loup`.
  The node passes rows through: no tuple locks, NOWAIT / SKIP LOCKED or EvalPlanQual (there is no lock
  manager or heap_lock_tuple yet), so FOR UPDATE does not block a concurrent writer.
- A row mark copy of a subquery expanded from a view has the view's row type (makeWholeRowVar), so the executor
  evaluates it.
- RLS for MERGE (after merging wave 14b, 3b30254): the rewriter's MERGE policies (WCO_RLS_MERGE_UPDATE_CHECK /
  _DELETE_CHECK, the UPDATE WITH CHECK, the INSERT check) now all reach the executor: ExecMergeMatched's USING
  check of the target row (nodeModifyTable execMerge) was missing, so a MERGE UPDATE / DELETE changed rows the
  UPDATE / DELETE policies hide (wire case in rowsecurity.cases). MERGE's UPDATE runs the view check option
  (execWithCheckOptions now takes the WCO kind).
- information_schema at initdb (setup_schema after setup_privileges' SQL, main.lphc), with the DBMS VERSION
  update and the sql_features COPY; for it CREATE FUNCTION ... SUPPORT (interpret_func_support),
  current_database(), current_user(), session_user(), has_any_column_privilege (6 forms),
  has_column_privilege(..., int2, ...) (6 forms), pg_is_other_temp_schema. With 14a's version() all 265 initdb
  commands succeed. Gap: the rows initdb puts in information_schema's four tables (sql_features,
  sql_implementation_info, sql_parts, sql_sizing) do not survive initdb (the tables are empty in every
  database): heap rows of ordinary tables written during initdb are neither frozen (initdb's VACUUM FREEZE)
  nor copied into template0 / postgres nor kept in the initdb cache. No regress test reads them.

Shared files touched (kept small): rewriteHandler.loup (fireRIRrules RLS loop, ApplyRetrieveRule,
view_has_instead_trigger, rewriteTargetView ON CONFLICT, rewriteValuesRTE, relation_is_updatable),
nodeModifyTable.loup (WCO kinds, execViewRow, junk wholerow), planner.loup (preprocess_rowmarks, LockRows path,
set-operation error), modifytable.loup (wholeRowVar, preprocess_rowmarks, add_rowmark_junk_columns),
preptlist.loup, createplan.loup, setrefs.loup, pathnode.loup, initsplan.loup, subselect_finalize.loup,
execProcnode.loup (all of these merged with 14b's MERGE / generated columns: nodeModifyTable's ResultRel
fields and RLS insert check after ExecComputeStoredGenerated, modifytable's wholeRowVar for both function
scans and views, the row mark junk columns after MERGE's), heap.loup (policies dropped with the table), tablecmds.loup (policy dependents of DROP TABLE),
ri_triggers.loup, nbtinsert.loup / nbtsort.loup (key detail), dependency_delete.loup / objectaddress.loup
(pg_policy), tablecmds_alter.loup, utility.loup, simple_query.loup, plancache.loup, copy.loup,
functioncmds.loup, trigger_exec.loup, acl_funcs.loup, regproc.loup, main.lphc.

## Measurements

regress_each (diff lines / peak MB / seconds, all verdicts ok). Before: main at adc93ce ($S/regress-before*).
After build 1 (commit 6dae768): $S/regress-after*. Final (build 2, commit 43af496; 938eb30 only adds the
initdb RESET search_path): $S/regress-final*. Merged with main 6d38f50 (wave 14a; build 4, commit 44ff90e):
$S/regress-b4*. Merged with main 3b30254 (wave 14b) and the MERGE RLS fix (build 6, commit ae2a046):
$S/regress-b6* (build 5, 57b9789, the merge alone: $S/regress-b5*). Seconds and peak MB are noisy: other agents' builds and tests shared the 4 cores and the RAM
throughout.

| test | before | after build 1 | 14c final | merged with 14a | merged with 14b |
|---|---|---|---|---|---|
| rowsecurity | 5062 / 1506 / 11 | 1255 / 705 / 28 | 1045 / 1655 / 37 | 1045 / 1621 / 51 | 670 / 1669 / 42 |
| updatable_views | 2101 / 1479 / 16 | 1573 / 1117 / 47 | 1006 / 2074 / 61 | 1006 / 2076 / 98 | 373 / 2133 / 75 |
| select_views (setup create_misc create_view) | 903 / 1615 / 15 | 903 / 764 / 31 | 903 / 1677 / 42 | 903 / 1679 / 63 | 903 / 1687 / 43 |
| select_views (no setup) | 1257 / 1308 / 5 | 1257 / 454 / 9 | 1257 / 1367 / 11 | 1257 / 1369 / 17 | 1257 / 1375 / 13 |
| privileges | 2077 / 1434 / 15 | 2073 / 599 / 31 | 1988 / 1511 / 40 | 1932 / 1515 / 73 | 1896 / 1527 / 49 |
| create_view | 138 / 1570 / 12 | 138 / 718 / 26 | 138 / 1631 / 35 | 138 / 1633 / 57 | 138 / 1640 / 40 |
| triggers | 1048 / 1520 / 20 | 713 / 704 / 50 | 677 / 1619 / 61 | 677 / 1621 / 112 | 679 / 1634 / 73 |
| insert_conflict | 467 / 1340 / 8 | 456 / 487 / 17 | 456 / 1400 / 24 | 456 / 1402 / 41 | 456 / 1408 / 25 |
| update | 316 / 1409 / 8 | 304 / 557 / 18 | 304 / 1470 / 24 | 304 / 1472 / 41 | 287 / 1481 / 24 |
| plpgsql | 293 / 1511 / 20 | 293 / 656 / 38 | 293 / 1570 / 50 | 293 / 1571 / 76 | 293 / 1580 / 47 |
| generated_stored (14b: 2426 before, 85 after) | | | | | 62 / 2330 / 60 |
| generated_virtual (14b: 2524, 137) | | | | | 114 / 2230 / 61 |
| merge (14b: 2456, 309) | | | | | 279 / 1511 / 26 |

Peak MB: build 1's column is low across the board (not investigated; same harness). Against "before", tests
whose features did not change grow by about 60 MB (create_view 1570 -> 1633, plpgsql 1511 -> 1571): the
information_schema catalog. updatable_views grows by about 600 MB (1479 -> 2076) while running many more
statements to completion (INSTEAD OF triggers, ON CONFLICT through views, FOR UPDATE): not yet checked with
tools/leakcheck.sh, which is the next thing to do on that path.

With 14b merged: rowsecurity 1045 -> 670 (MERGE runs, and with the USING check its RLS part matches),
updatable_views 1006 -> 373 (MERGE through views is what is left), generated_stored / generated_virtual / merge
are 23 / 23 / 30 lines below 14b's own figures (the policies, views and triggers they also use), triggers 677 ->
679 (MERGE now reaches the missing transition tables, as in 14b's notes).

Verification of ae2a046 (merged with main 3b30254): loup check rc 0 ($S/check15.log); native build 6 rc 0
($S/build6.log); all 34 wire corpora identical, generated-merge included ($S/wire-all6.log); tools/test.sh 186
passed, 0 failed, 52 timeouts ($S/testall3.log), every timeout passing on its own (`loup test --strict
--timeout 2400`, $S/rerun3.log, and the 6 that started before ae2a046 again in $S/rerun4.log); dupfuncs 194
as on main.

## What is left

- MERGE on views (updatable_views, about 300 of its 373 lines): RewriteQuery / rewriteTargetView for CMD_MERGE
  (view_has_instead_trigger with the action list, error_view_not_updatable's MERGE hints ("To enable inserting
  into the view using MERGE, ..."), "cannot merge into column ... of view", "MERGE is not supported for views
  with INSTEAD OF triggers for some actions but not all", the action target lists' resnos, the view quals and
  check options of each action), and MERGE into a view through its INSTEAD OF triggers in the executor. Today:
  "unrecognized CmdType: 5" (rewriteHandler error_view_not_updatable), "bogus resno 3 in targetlist" and
  "text datum expected".
- rowsecurity: CREATE OPERATOR `<<<` (13 + the aborted transactions after it),
  generated columns (r1, 11, wave 14b), COPY (query) TO and COPY TO under RLS (16), DROP OWNED (6) and the
  DROP ROLE failures it leaves, inheritance (whole-row references to children, row marks on an inheritance tree
  (8), security quals of append members), FULL JOIN against constant ECs, tid datum images.
- FOR UPDATE / SHARE tuple locks (see above).
- updatable_views: RETURNING OLD / NEW (not implemented anywhere: `old` reads the new
  row; through views the rewriter's ReturningExpr reaches the planner as "unrecognized node type: 61"),
  row marks on inheritance trees, GROUP BY key removal (remove_useless_groupby_columns) in view plans.
- privileges: large objects, REFRESH MATERIALIZED VIEW, REINDEX, CREATE AGGREGATE,
  record_in, pg_get_acl, makeaclitem.
- select_views: with its setup (create_misc create_view), its own part differs only in the 896-row iexit query,
  which needs regress.so's interpt_pp; the security_barrier / leakproof part already matches. The rest of the
  903 lines is create_view's.
- triggers: transition tables (new_table / old_table), the AFTER trigger "list index 1 out of range" with
  ON CONFLICT (present before this wave).
