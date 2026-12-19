# Wave 14n: privileges (agent 14n)

Branch `worktree-agent-abbea8c7f85167acb`, based on 2374d67, with main merged in (5d83e4d, then 6949121 = wave
14k, then bd2c60e, status only).
Scratch: `$LOUP_PG_SCRATCH/wave14-privileges`.

## What works

- Large objects (new `storage/large_object/inv_api.loup`, `libpq/be_fsstubs.loup`, `catalog/pg_largeobject.loup`):
  - lo_open / lo_close / loread / lowrite / lo_lseek(64) / lo_tell(64) / lo_truncate(64) / lo_creat / lo_create /
    lo_unlink / lo_import / lo_export / lo_get / lo_put / lo_from_bytea, with be-fsstubs.c's and inv_api.c's
    errors and privilege checks (SELECT / UPDATE, owner for lo_unlink), lo_compat_privileges, the read-only
    transaction check, descriptors closed at transaction end and handed to the parent at subtransaction commit.
  - GRANT / REVOKE, COMMENT, ALTER ... OWNER ON LARGE OBJECT; has_largeobject_privilege; pg_largeobject's `data`
    read as bytea; dependencies reported against pg_largeobject (2613).
  - The fastpath interface (FunctionCall messages, used by psql's \lo_* and libpq's lo_* calls): run as
    "SELECT schema.f($1, ...)" through the extended protocol (`BackendSession.execFunctionCall`), the DataRow sent
    as FunctionCallResponse; fastpath.c's "function with OID ... does not exist" and "cannot call function ... via
    fastpath interface".
- EXECUTE checks (aclcheck "permission denied for function") wherever upstream's ExecInitFunc / transfn setup
  does them: expressions, quals, aggregates (transition, final, combine), window functions, SRFs, casts, JSON
  coercions; the planner's inlining / const-folding paths check before they inline.
- USAGE checks on types (CheckUsageOnTypesInExpr, column / argument / result / domain base / composite attribute /
  index expression and predicate types), on languages (CREATE FUNCTION, DO), LEAKPROOF only for superusers,
  CREATE on the namespace for CREATE FUNCTION / INDEX.
- GRANT: large objects, system columns, "\"x\" is not a domain" for GRANT ON DOMAIN of a non-domain, the DETAIL of
  "language ... is not trusted".
- has_sequence / database / language / schema / tablespace / type / largeobject_privilege (all variants),
  makeaclitem, pg_get_acl, aclitem constants.
- Owner checks: DROP FUNCTION / PROCEDURE / ROUTINE / AGGREGATE / TYPE / DOMAIN / OPERATOR / named objects checks
  the owner, or the owner of the object's schema (RemoveObjects' check_object_ownership).
- ALTER ... OWNER TO for functions, procedures, aggregates, languages, tablespaces, collations, conversions,
  operators, operator classes / families, text search dictionaries / configurations (new `commands/alter.loup`:
  AlterObjectOwner_internal, AlterTypeOwnerInternal), and large objects.
- DROP OWNED / REASSIGN OWNED (new `catalog/pg_shdepend_owned.loup`: shdepDropOwned, shdepReassignOwned,
  RemoveRoleFromObjectACL, policies), with user.c's privilege checks and the pinned-role errors; a policy on a
  table the current user does not own is kept with RemoveRoleFromObjectPolicy's WARNING.
- SECURITY DEFINER functions run as their owner (`fmgr_security_definer`, the caller's user and security context
  restored also after an error). Functions with SET options (proconfig) apply them for the call through a GUC nest
  level (`gucPushFunctionConfig` / `gucPopFunctionConfig` in fmgrsession, implemented by sqlfunc_session's
  session; PGC_SUSET when the owner is a superuser), undone also after an error.
- ALTER DATABASE ... OWNER TO (AlterDatabaseOwner: owner or member, able to SET ROLE to the new owner, CREATEDB).
- Constant folding checks EXECUTE as the executor would (evaluate_expr's ExecInitFunc: FuncExpr, OpExpr,
  DistinctExpr, NullIfExpr, ScalarArrayOpExpr, the element function of an ArrayCoerceExpr), so
  `SELECT '{1}'::int4[]::int8[]` with EXECUTE on int8(int4) revoked fails as upstream.
- Large objects are never pinned (an OID below FirstUnpinnedObjectId no longer stops DROP OWNED).
- VACUUM / ANALYZE skip relations the user has no MAINTAIN on (and does not own the database of) with vacuum.c's
  WARNINGs (vacuum_is_permitted_for_relation; when the list is built, again in vacuum_rel / analyze_rel).
- Failing-row DETAILs (not-null, check, partition, view check option) show only the columns the user may select or
  has set, as "(c1, c3) = (...)", and none under row-level security (ExecBuildSlotValueDescription with the
  statement's modified columns from its RTEPermissionInfo; COPY passes its column list).
- RI: the check of a referencing row needs EXECUTE on the equality operator's function as the referenced table's
  owner when upstream takes the fast path (ri_CheckFunctionPermissions); RI_Initial_Check falls back to row-by-row
  checks when the user may not select the key columns or row-level security applies (instead of running the join
  as a superuser).
- COPY TO/FROM file privilege checks (pg_read_server_files / pg_write_server_files), COPY column checks, TRUNCATE,
  nextval / currval / setval privilege checks.
- Unit tests: `tests/unit/catalog/largeobject_test.lpscr`, `tests/unit/catalog/privilege_checks_test.lpscr`.
  Wire corpus `tests/compat/wire/privileges-objects.cases`.

## Measurements

Regress diff lines (tests/harness/regress_each.sh). "before": bin built from 2374d67 (the branch point);
"main": main 6949121's sweep (tests/compat/regress-each-2026-12-18.txt, after 14k); "after": bin-2 = dac8689
(the final source; later commits change only tests and status).

| test | before | main 6949121 | after |
|---|---|---|---|
| privileges | 1685 | 1677 | 506 |
| rowsecurity | 435 | 314 | 271 |
| foreign_key | 401 | 401 | 383 |
| foreign_data | 25 | 25 | 0 |
| publication | 40 | 40 | 40 |
| subscription | 44 | 44 | 44 |
| alter_table | 956 | 934 | 934 |
| alter_generic | 747 | 747 | 674 |
| dependency | 90 | 90 | 0 |
| object_address | 689 | 689 | 683 |
| rolenames | NA | - | NA |
| create_role | 11 | 11 | 0 |
| psql | 1189 | 1189 | 1189 |
| largeobject | 577 | 577 | 0 |
| matview | 6 | 6 | 0 |
| vacuum | 373 | 373 | 283 |
| lock | 0 | 0 | 0 |

No scope test lost an expected line it had before (scripts/newlines.py over the diffs): alter_generic's new lines
are ALTER ... OWNER now running and meeting objects that CREATE AGGREGATE / CONVERSION / OPERATOR FAMILY (not
supported) never made; rowsecurity's one new line ("cannot retrieve a system column", WHERE CURRENT OF) comes with
14k's cursors. rolenames is NA: it is not a regress-suite test (it lives in src/test/modules/unsafe_tests).

## Verification

Logs under `$LOUP_PG_SCRATCH/wave14-privileges` (S below).
- `loup check` exit 0 on the final source (S/check.log).
- Native build of dac8689 (S/build-2.log, binary S/bin-2), built with `LOUP_LLVM_P2_DEBUG=fields`. Against 14k's
  final build log (wave14-cursors/irbuild-final.log, scripts/p2diff.py) the new rejected fields are this wave's new
  fields (FmgrInfo.fn_secdef_*, LargeObjectDesc, LoSessionState.cookies, OwnedCatalog, RootRowView.permRelid /
  modifiedCols, PartitionRouter.permCols, ModifyTableState.rootPermCols, the loState fields) plus renumbered
  module-local types; no existing field gained a rejection apart from AclItem's (new function defaclItemLess) and
  ObjectAddressRel / UserDefaultAcl / TypeCategoryPreferred in new callers. The cookies list is always replaced
  whole (withCookie), never element by element.
- Unit suite `JOBS=2 tools/test.sh` (S/full-3.log): 199 passed, 0 failed, 67 timeouts on the loaded machine; the 67
  rerun with `loup test --strict --jobs 2 --timeout 2400` (S/utest-rerun3.log): 65 passed; lockrows_test and inherits_test failed to compile
  (the front-end constructor bug: gistproc's `GBox(...)` bound to `_host_matan2` / `acos` in this wave's module
  graph, deterministic on rerun); with `from backend.access.gist.gistproc import (GBox);` as their second import
  both pass (S/utest-rerun5.log). Every unit test passes.
- Wire corpora: all 45 `tests/compat/wire/*.cases` identical with bin-2 (S/wire-b2.log; diff_psql on ports
  55492 / 55402), including the extended `privileges-objects.cases` (ALTER DATABASE OWNER, folded EXECUTE checks,
  DROP OWNED of policies, large objects, has_*_privilege, failing-row DETAILs, RI EXECUTE checks).
- Regress before/after above (S/regress-before, S/regress-b2).
- `tools/leakcheck/dupfuncs.py`: no new names (against main's tree, only line numbers move).
- error_locations `--check`, import_cycles, `gen_fmgrtab.py --check` (2166 implemented): clean.

## What is left

privileges (506 lines) is down to things outside privileges proper:
- CREATE AGGREGATE (cascades through the function / aggregate GRANT tests), CALL, composite-type constants
  ("constant of type N is not supported yet"), CREATE TABLE OF / ALTER TABLE OF, ALTER TYPE ALTER ATTRIBUTE TYPE,
  CLUSTER (RepackStmt), DECLARE CURSOR inside SQL functions, debug_parallel_query, BRIN indexes in the sro tests,
  pg_stat_get_activity / pg_get_shmem_allocations / pg_get_backend_memory_contexts / pg_get_aios.
- Security-restricted operations (SECURITY_RESTRICTED_OPERATION during REFRESH MATERIALIZED VIEW / maintenance
  commands): "cannot create a type in a temporary schema / fire deferred trigger / create a cursor WITH HOLD
  within security-restricted operation" are not raised.
- GRANT ... ON PARAMETER and has_parameter_privilege (pg_parameter_acl).
- A large object opened read-only reads the transaction's current pages, not the opening statement's snapshot
  (`SELECT lo_put(...), lo_get(...)` in one statement sees the write; documented in inv_api.loup).
- RI queries run without upstream's FOR KEY SHARE lock on the referenced row.
- alter_generic / object_address: ALTER OPERATOR FAMILY / CLASS, ALTER CONVERSION, ALTER AGGREGATE etc. (their
  owner checks are in, the commands are not).

## Shared files touched

Merge around these (all edited, most by small additions):
- catalog: aclchk.loup, aclchk_check.loup, aclchk_type.loup (new), dependency_delete.loup, heap.loup
  (IsPinnedObject), objectaddress.loup, objectaddress_get.loup, pg_shdepend.loup, pg_shdepend_owned.loup (new),
  pg_largeobject.loup (new).
- commands: alter.loup (new), analyze.loup, copy.loup, dbcommands.loup, dropcmds.loup, functioncmds.loup,
  functioncmds_cast.loup, indexcmds.loup, sequence.loup, tablecmds.loup, tablecmds_alter.loup,
  tablecmds_truncate.loup, typecmds.loup, typecmds_domain.loup, vacuum.loup, vacuum_relstats.loup.
- executor: execExpr.loup, execGrouping.loup, execSRF.loup, nodeAgg.loup, nodeModifyTable.loup (failing-row
  DETAIL, RootRowView, PartitionRouter / ModifyTableState permission columns), nodeWindowAgg.loup.
- optimizer: prep/prepjointree.loup, util/clauses.loup, util/constfold.loup.
- tcop: postgres.loup (fastpath message), simple_query.loup (execFunctionCall, large-object transaction hooks;
  merged with 14k's portal hooks), sqlfunc_session.loup, utility.loup, utility_roles.loup.
- utils: adt/acl_funcs.loup, adt/json.loup, adt/regproc.loup, adt/ri_triggers.loup, fmgr/fmgr.loup,
  fmgr/fmgrapi.loup, fmgr/fmgrsession.loup, fmgr/fmgrtab_reg.loup (regenerated), access/table/tableam.loup,
  parser/parse_node.loup; new libpq/be_fsstubs.loup, storage/large_object/inv_api.loup.
- tools/fmgr/gen_fmgrtab.py; tests/unit/fmgr/fmgr_test.lpscr (implemented count 2166).
- tests/unit/executor/lockrows_test.lpscr, tests/unit/tcop/inherits_test.lpscr (one workaround import each);
  status/loup-asks/frontend-constructor-resolves-to-builtin.md (the GBox case).
