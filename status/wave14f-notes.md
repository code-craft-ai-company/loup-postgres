# Wave 14f: trigger transition tables, MERGE into views

Branch `worktree-agent-ac30373446f87d85a`, from main c5d9d86; main merged at 10cd098 (wave 14e) and e5e1138.
Scratch:
`$LOUP_PG_SCRATCH/wave14-transition-merge-views/` ($S below).

## State

Written:
- Transition tables (REFERENCING OLD / NEW TABLE). commands/trigger.c: AfterTriggersTableData per query level,
  keyed by relation and event, closed once a trigger has read it (GetAfterTriggersTableData),
  MakeTransitionCaptureState (MERGE shares the INSERT / UPDATE / DELETE tables), before_stmt_triggers_fired and
  cancel_prior_stmt_triggers (by event sequence numbers: the level's list is compacted as events fire),
  AfterTriggerSaveEvent's ats_table, AfterTriggerExecute's tg_oldtable / tg_newtable
  (`source/backend/commands/trigger_exec.loup`). nodeModifyTable.c's capture: plain and routed INSERT (the
  routed row after the partition's BEFORE triggers, in the root's layout), UPDATE (old + new), DELETE (the old row
  is fetched when only a transition table needs it), rows moved between partitions (UPDATE: old/new of the
  UPDATE tables; MERGE: DELETE / INSERT tables), ON CONFLICT DO UPDATE (its own capture state), inheritance children
  (converted to the parent's layout), COPY FROM. Foreign key cascades and wCTEs get one table per query level.
  CreateTrigger's restrictions were already in; ALTER TABLE INHERIT / ATTACH PARTITION now refuse a table with a
  ROW trigger that has transition tables (FindTriggerIncompatibleWithInheritance).
- Ephemeral named relations: `source/backend/utils/misc/queryenvironment.loup` (QueryEnvironment, ENRs),
  parse_relation's scanNameSpaceForENR / addRangeTableEntryForENR, parse_clause (ENR before table, "cannot be the
  target of a modifying statement"), the planner (set_namedtuplestore_pathlist, cost_namedtuplestorescan,
  create_namedtuplestorescan_path, createplan / setrefs / subselect), `source/backend/executor/
  nodeNamedtuplestorescan.loup`, EState.es_queryEnv through ExecutorStart. PL/pgSQL's SPI_register_trigger_data:
  the trigger's tables are the function's ENRs (pl_handler), seen by static SQL, EXECUTE, PERFORM, FOR loops and
  EXPLAIN [ANALYZE] (runExplain takes the query environment). Compiled PL/pgSQL functions are keyed by trigger OID
  (funccache.c trigOid): a function shared by triggers of tables with other row types reused plans made for the
  other table's transition tables ("datum is Word, not Text").
- MERGE into views (rewriteHandler.c): view_has_instead_trigger with the action list (an action that does nothing
  needs no trigger), error_view_not_updatable's MERGE hints, "cannot merge into column" (3457), "MERGE is not
  supported for views with INSTEAD OF triggers for some actions but not all" (3485), insert_or_update and
  modified_cols from the action target lists, the action resnos remapped onto the base relation (3716),
  ApplyRetrieveRule's wholerow for MERGE. Executor: execMergeView runs the actions through ExecIR*Triggers,
  checks the WITH CHECK OPTIONs of the views above, RETURNING; CheckValidResultRel accepts a MERGE target view
  (the rewriter already decided).
- ReplaceVarFromTargetList sets varreturningtype on every Var of a view column's expression, into sub-selects
  (SetVarReturningType): RETURNING old.d of `(SELECT concat('b: ', b)) AS d` read the new row.
- Statement triggers: UPDATE OF column lists of statement triggers (the root's updated columns); a trigger
  WHEN reading tableoid.
- Found on the way (not in the brief):
  - ANALYZE (vac_update_relstats outside a transaction block) cleared relhastriggers and relhasrules on every
    table it analyzed: the table's triggers (foreign key triggers too) and rules stopped firing. Now cleared only
    when pg_trigger / pg_rewrite has no row for the table, as upstream does when trigdesc / rd_rules is NULL.
  - INSERT ... ON CONFLICT into a table whose unique index never had an entry (btree without a root page) failed
    with "list index 1 out of range" (_bt_find_conflict): insert_conflict 448 -> 136, triggers' upsert part.
  - SQL function plan cache (`source/backend/tcop/sqlfunc_session.loup`): a body of one SELECT is planned once
    per function, pg_proc row, result / argument types, user, search path and catalog generation, instead of on
    every call. information_schema's per-row SQL functions grew the native server by about 130 KB a call.
  - COPY's error context for a unique violation: upstream buffers the rows (CIM_MULTI) unless the table has a
    BEFORE / INSTEAD OF ROW INSERT trigger, is partitioned, or has a volatile default or WHERE, and their index
    entries go in at the flush, where the context is "COPY t, line N" without the line's text. We insert a table
    with indexes row by row; its index errors now take that context (copy.loup copyUpstreamMulti).

## Measurements

regress_each (diff lines / peak MB / seconds, all ok unless said). Before: main c5d9d86 ($S/regress-before*).
Build 1 (6098e63, $S/regress-b1*). Build 2 (1d13e86, $S/regress-after*). Final: build 5 (b7cb520, merged with
main 10cd098 / e5e1138; $S/regress-b5*). Seconds are noisy (other agents' builds and tests shared the 4 cores).

| test | before | build 1 | build 2 | final (build 5) |
|---|---|---|---|---|
| triggers | 679 / 1634 / 26 | 183 / 1652 / 46 | 71 / 1711 / 76 | 71 / 1716 / 60 |
| updatable_views | 373 / 2133 / 27 | 175 / 2144 / 45 | DEAD 16G (MERGE DO NOTHING crash) | 126 / 2149 / 59 |
| merge | 279 / 1511 / 11 | 279 / 1512 / 17 | 279 / 1534 / 27 | 279 / 1538 / 21 |
| plpgsql | 293 / 1581 / 21 | 165 / 1587 / 35 | 155 / 1597 / 49 | 155 / 1602 / 44 |
| rowsecurity | 670 / 1669 / 18 | | 670 / 1668 / 38 | 670 / 1672 / 33 |
| insert | 162 / 1706 / 18 | | 162 / 1700 / 38 | 162 / 1704 / 37 |
| update | 287 / 1481 / 11 | | 203 / 1485 / 23 | 203 / 1490 / 30 |
| delete | 7 / 1354 / 5 | | 7 / 1355 / 12 | 7 / 1360 / 13 |
| insert_conflict | 456 / 1409 / 10 | 448 / 1410 / 16 | 136 / 1411 / 21 | 136 / 1416 / 29 |
| create_view | 138 / 1641 / 17 | | 138 / 1615 / 33 | 138 / 1620 / 42 |
| inherit | 516 / 2518 / 42 | | 516 / 2496 / 101 | 504 / 2500 / 103 |
| partition_prune | 650 / 1583 / 25 | | 650 / 1576 / 54 | 650 / 1580 / 57 |
| foreign_key | 638 / 2262 / 59 | | 638 / 2263 / 126 | 587 / 2281 / 118 |
| generated_stored | 62 / 2330 / 29 | | 62 / 2334 / 65 | 53 / 2338 / 56 |
| generated_virtual | 114 / 2230 / 26 | | 114 / 2234 / 56 | 114 / 2238 / 58 |
| privileges | 1896 / 1525 / 22 | | 1896 / 1527 / 41 | 1896 / 1534 / 41 |

(inherit, foreign_key and generated_stored also moved with main's wave 14e.)

Leak (scope 3), measured on the native server with rssq.py (KB the server grows per run of the query, 3 runs over
one connection; 14c binary vs build 1, which has the SQL function plan cache):

| query | 14c | build 1 |
|---|---|---|
| `count(information_schema._pg_truetypid(a, t))` over pg_attribute x pg_type | 388 MB | 62 MB |
| `count(_pg_char_max_length(_pg_truetypid(...), _pg_truetypmod(...)))` | 1.4 GB | 166 MB |
| `count(*) FROM pg_attribute` | | 0.4 MB |

updatable_views.sql run chunk by chunk, twice, on one native server (build 1; $S/rss-uv-b1.txt): 1172 MB at
start, 2114 MB after round 1, 3001 MB after round 2, so about 0.9 GB per run of the file. That is the same as
before this wave ($S/rss-uv.txt: 2098 / 2969 MB). The largest chunks are the ones that query
information_schema.tables / views / columns after each DDL statement ("view on top of view with triggers" grows
150 MB a run, "... with rules" 141 MB). Measured per query ($S, rssq.py on build 1):

| query (3 runs, one connection) | KB per run |
|---|---|
| `information_schema.columns WHERE table_name LIKE ...` | 27,540 |
| `count(*) FROM information_schema.columns` | 27,712 |
| `information_schema.views` | 3,581 |
| `count(pg_column_is_updatable(...))` over pg_attribute (4,266 rows) | 3,661 |
| SQL function, not inlined, cached plan: `lk5(int)` STRICT CASE, 3,000 calls | 36,370 (12 KB a call) |
| the same body with a first statement `SELECT 1;` (not cached) | 488,150 (160 KB a call) |
| SQL function that is inlined (`SELECT $1 + 1`), 3,000 calls | 284 |

So what is left of the updatable_views growth is the per-call cost of running a SQL function that is not
inlined (information_schema's `_pg_char_max_length`, `_pg_truetypid` with a row argument, ...): ExecutorStart /
ExecutorRun / ExecutorEnd per call in runSqlPlans. Not fixed in this wave.

## Verification (final source, commit b7cb520; this notes commit changes nothing else)

- `loup check` rc 0 ($S/check10.log).
- Native build 5 rc 0, 129 min ($S/build5.log; binary copied to $S/postgres-b5).
- tools/test.sh on the merged source (e1d80f1): 173 passed, 0 failed, 69 timeouts ($S/test2.log, beside the
  native build); the 69 rerun with `loup test --strict --jobs 2 --timeout 2400`: 69 passed ($S/test2-rerun.log).
  After the COPY change only copy.loup and tables_test changed: tables_test 8 ok ($S/tables-test.log).
- Wire corpora on build 5: all 37 identical ($S/wire-b5.log), the new transition-tables and merge-views among them.
- regress_each on build 5: the table above ($S/regress-b5.log), every test ok.
- dupfuncs: no new duplicate ($S/dup-final.txt against $S/dup-before.txt; copyUpstreamMulti / copyRowContext
  are unique).

## What is left

- triggers (71 lines): session_replication_role replica / local (the GUC is not read by the executor), the order of
  BEFORE ROW triggers with UPDATE OF columns, "tuple to be updated was already modified by an operation triggered
  by the current command" (TM_SelfModified in BEFORE triggers), CheckTableNotInUse ("being used by active queries
  in this session"), trigger cloning counts on partitions, ALTER FUNCTION ... SECURITY DEFINER / SET ROLE,
  CREATE MATERIALIZED VIEW (its "transition table ... cannot be referenced in a persistent object" needs CTAS).
- updatable_views: rules with RETURNING old/new (UPDATE rw_view2 ... RETURNING old.* through a DO INSTEAD rule),
  SELECT ... FOR UPDATE privilege checks on views, information_schema rows for sequences (ro_view19),
  enum reloption errors (check_option = here), AlternativeSubPlan / hashed SubPlan EXPLAIN, record_in.
- plpgsql: cursors (FETCH, WHERE CURRENT OF), SELECT INTO / CREATE TABLE AS, debug_parallel_query, "%TYPE
  converted to" notices.
- The SQL function path still grows the native server by 12-20 KB a call (160 KB when the body is not cached) (ExecutorStart / Run / End of the
  cached plan per call); upstream keeps the executor state across rows of one call site (fmgr_sql's fcache).
- EXPLAIN ANALYZE of a trigger's own timing lines.

## Shared files touched

trigger_exec.loup, trigger_types.loup, nodeModifyTable.loup, copy.loup, execMain.loup, execnodes.loup,
execProcnode.loup, execExpr.loup, explain.loup, parse_node.loup, parse_relation.loup, parse_clause.loup,
allpaths.loup, costsize.loup, pathnode.loup, createplan.loup, setrefs.loup, subselect_finalize.loup,
rewriteHandler.loup, rewriteManip_rules.loup, tablecmds_alter.loup, vacuum_relstats.loup, nbtinsert.loup,
sqlfunc_session.loup, pl_handler.loup, pl_exec.loup, pl_compile.loup. New: queryenvironment.loup,
nodeNamedtuplestorescan.loup, tests/compat/wire/transition-tables.cases, tests/compat/wire/merge-views.cases,
tests/unit/pl/transition_tables_test.lpscr; tests/unit/tcop/tables_test.lpscr (one COPY case).

No new Loup repro (status/loup-asks/): the native crash found (MERGE DO NOTHING on a view) was our unwrap of an
absent trigger descriptor.
