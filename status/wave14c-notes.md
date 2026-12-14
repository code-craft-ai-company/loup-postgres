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
execProcnode.loup, heap.loup (policies dropped with the table), tablecmds.loup (policy dependents of DROP TABLE),
ri_triggers.loup, nbtinsert.loup / nbtsort.loup (key detail), dependency_delete.loup / objectaddress.loup
(pg_policy), tablecmds_alter.loup, utility.loup, simple_query.loup, plancache.loup, copy.loup,
functioncmds.loup, trigger_exec.loup, acl_funcs.loup, regproc.loup, main.lphc.

## Measurements

regress_each (diff lines / peak MB / seconds, all verdicts ok). Before: main at adc93ce ($S/regress-before*).
After build 1 (commit 6dae768): $S/regress-after*. Final (build 2, commit 43af496; 938eb30 only adds the
initdb RESET search_path): $S/regress-final*. Merged with main 6d38f50 (wave 14a; build 4, commit 44ff90e):
$S/regress-b4*. Seconds and peak MB are noisy: other agents' builds and tests shared the 4 cores and the RAM
throughout.

| test | before | after build 1 | 14c final | merged with 14a |
|---|---|---|---|---|
| rowsecurity | 5062 / 1506 / 11 | 1255 / 705 / 28 | 1045 / 1655 / 37 | 1045 / 1621 / 51 |
| updatable_views | 2101 / 1479 / 16 | 1573 / 1117 / 47 | 1006 / 2074 / 61 | 1006 / 2076 / 98 |
| select_views (setup create_misc create_view) | 903 / 1615 / 15 | 903 / 764 / 31 | 903 / 1677 / 42 | 903 / 1679 / 63 |
| select_views (no setup) | 1257 / 1308 / 5 | 1257 / 454 / 9 | 1257 / 1367 / 11 | 1257 / 1369 / 17 |
| privileges | 2077 / 1434 / 15 | 2073 / 599 / 31 | 1988 / 1511 / 40 | 1932 / 1515 / 73 |
| create_view | 138 / 1570 / 12 | 138 / 718 / 26 | 138 / 1631 / 35 | 138 / 1633 / 57 |
| triggers | 1048 / 1520 / 20 | 713 / 704 / 50 | 677 / 1619 / 61 | 677 / 1621 / 112 |
| insert_conflict | 467 / 1340 / 8 | 456 / 487 / 17 | 456 / 1400 / 24 | 456 / 1402 / 41 |
| update | 316 / 1409 / 8 | 304 / 557 / 18 | 304 / 1470 / 24 | 304 / 1472 / 41 |
| plpgsql | 293 / 1511 / 20 | 293 / 656 / 38 | 293 / 1570 / 50 | 293 / 1571 / 76 |

Peak MB: build 1's column is low across the board (not investigated; same harness). Against "before", tests
whose features did not change grow by about 60 MB (create_view 1570 -> 1633, plpgsql 1511 -> 1571): the
information_schema catalog. updatable_views grows by about 600 MB (1479 -> 2076) while running many more
statements to completion (INSTEAD OF triggers, ON CONFLICT through views, FOR UPDATE): not yet checked with
tools/leakcheck.sh, which is the next thing to do on that path.

## What is left

- rowsecurity: MERGE (25 lines, wave 14b), CREATE OPERATOR `<<<` (13 + the aborted transactions after it),
  generated columns (r1, 11, wave 14b), COPY (query) TO and COPY TO under RLS (16), DROP OWNED (6) and the
  DROP ROLE failures it leaves, inheritance (whole-row references to children, row marks on an inheritance tree
  (8), security quals of append members), FULL JOIN against constant ECs, tid datum images.
- FOR UPDATE / SHARE tuple locks (see above).
- updatable_views: MERGE (106, wave 14b), RETURNING OLD / NEW (not implemented anywhere: `old` reads the new
  row; through views the rewriter's ReturningExpr reaches the planner as "unrecognized node type: 61"),
  row marks on inheritance trees, GROUP BY key removal (remove_useless_groupby_columns) in view plans.
- privileges: large objects, REFRESH MATERIALIZED VIEW, REINDEX, CREATE AGGREGATE,
  record_in, pg_get_acl, makeaclitem.
- select_views: with its setup (create_misc create_view), its own part differs only in the 896-row iexit query,
  which needs regress.so's interpt_pp; the security_barrier / leakproof part already matches. The rest of the
  903 lines is create_view's.
- triggers: transition tables (new_table / old_table), the AFTER trigger "list index 1 out of range" with
  ON CONFLICT (present before this wave).
