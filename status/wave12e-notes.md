# Wave 12e: roles and privileges (notes, 2026-12-10)

Roadmap E10.11. Branch `worktree-agent-a8ac2a547344ec669`. Scratch: `$LOUP_PG_SCRATCH/wave12-roles/`
(`regress-before/` and `regress-after/` are the pg_regress runs, `bin-main/postgres` is main's binary at e9e23b7,
`scripts/` the helper scripts, `*.log` every check, test and build quoted below).

## What is on the branch

Roles (commands/user.loup, utils/adt/acl_roles.loup, utils/init/miscinit.loup, catalog/pg_shdepend.loup,
common/scram_common.loup, tcop/utility_roles.loup):
- CREATE / ALTER / DROP ROLE (USER, GROUP) with every option, the CREATEROLE rules for non-superusers (the
  implicit ADMIN grant from the bootstrap superuser, createrole_self_grant), ALTER ROLE ... RENAME (MD5 password
  cleared), ALTER ROLE [IN DATABASE] ... SET / RESET [ALL] (pg_db_role_setting), SCRAM-SHA-256 password secrets
  (PBKDF2 with a random 16-byte salt, scram_iterations), PASSWORD NULL, VALID UNTIL.
- GRANT / REVOKE role with ADMIN / INHERIT / SET options, GRANTED BY, CASCADE (plan_recursive_revoke), the
  already-granted NOTICE and not-granted WARNING, circular-membership and pg_database_owner errors.
- DROP ROLE: pinned roles refused, pg_auth_members rows removed, settings and shared comments dropped, and the
  dependency report. No pg_shdepend rows are written: checkSharedDependencies derives owners, ACL members,
  membership grantors and policy targets from the catalogs, sorted as upstream sorts pg_shdepend's scan
  (catalog/pg_shdepend.loup has the rules).
- Session identity (miscinit.loup UserIdentity, on GucSession): the login role (FATAL for a missing role or a
  role without LOGIN), SET ROLE, SET SESSION AUTHORIZATION (with its implicit SET ROLE NONE), RESET,
  current_user / current_role / session_user, is_superuser.

Privileges:
- catalog/aclchk_check.loup: aclmask with role membership, pg_class_aclmask (system catalogs read-only for
  non-superusers; pg_read_all_data / pg_write_all_data / pg_maintain), pg_attribute_aclmask and
  pg_attribute_aclcheck_all, object_aclmask (schemas, functions, types, databases, languages, tablespaces),
  ownership checks, aclcheck_error / aclcheck_error_col with upstream's messages.
- Executor: ExecCheckPermissions at ExecutorStart (table and column privileges, checkAsUser), and
  setRuleCheckAsUser when rules and view definitions are loaded (a view's relations are checked as its owner,
  as the invoker for security_invoker views).
- DDL: ownership for ALTER TABLE (RangeVarCallbackForAlterRelation) and DROP TABLE / VIEW / ... (owner of the
  relation or of its schema).
- GRANT / REVOKE column privileges (pg_attribute.attacl; REVOKE at table level also revokes the columns').
- GRANT / REVOKE as a non-superuser: select_best_grantor (grant options through role membership) and
  restrict_and_check_grant (the "no privileges were granted" / "not all privileges could be revoked" WARNINGs,
  permission denied without any privilege), GRANTED BY, GRANT ... ON ALL TABLES / SEQUENCES / FUNCTIONS /
  PROCEDURES / ROUTINES IN SCHEMA.
- ALTER DEFAULT PRIVILEGES [FOR ROLE] [IN SCHEMA] (pg_default_acl, removed again when back at the default, an
  AUTO dependency on the schema), applied by get_user_default_acl when tables, views, sequences, functions and
  schemas are created (not yet types and large objects).
- initdb: setup_auth (REVOKE ALL ON pg_authid FROM public) and setup_privileges (catalog relacl, USAGE on
  pg_catalog and public, pg_largeobject, pg_init_privs).
- pg_has_role and has_table / schema / function / database_privilege (acl_funcs.loup).
- ALTER TABLE ... OWNER TO: aclnewowner on relacl and the columns' attacl; a non-superuser owner must be able to
  SET ROLE to the new owner, who needs CREATE on the schema.
- getObjectDescription of pg_default_acl entries (DROP SCHEMA ... CASCADE drops them through their AUTO
  dependency).
- CREATE DATABASE needs CREATEDB and the right to SET ROLE to the OWNER (now honoured); CREATE SCHEMA needs
  CREATE on the database and the right to SET ROLE to the AUTHORIZATION role; CREATE TYPE ... AS RANGE needs
  USAGE on the subtype; DISCARD ALL resets the session authorization; has_function_privilege by name.

## Verification

- `loup check` of the whole project: no errors (check3.log); the files changed after it each checked alone.
- Unit tests: tests/unit/commands/roles_test.lpscr and tests/unit/catalog/privileges_test.lpscr pass (expected
  values taken from the reference cluster). Full suite (unit-full2.log): 190 passed, fmgr_test's implemented
  count updated (23 new built-ins), 34 timeouts under the machine's load: rerun with `--timeout 600`
  (unit-rerun1.log: 14 passed, 21 timeouts), then those 21 with `--timeout 1500` (unit-rerun2.log: 21
  passed). No unit test fails; fmgr_test, roles_test and privileges_test pass with the final code
  (unit-priv2.log).
- Native build (build7.log, binary copied to postgres-b7) and every wire corpus through
  tests/harness/diff_psql.sh (wire-b7/, wire-b7.summary): 24 of 25 identical, roles.cases and privileges.cases
  included; indexes.cases differs only in the known pg_class_oid_index relpages line (as on main).
- Regress, one test at a time (tests/harness/regress_each.sh), main's binary at e9e23b7 (regress-before/)
  against this branch (regress-after/ with postgres-b4, then regress-b7/ for the tests the last fixes touched).
  Diff lines: create_role 430 -> 32, privileges 4640 -> 2322, init_privs 8 -> 0, roleattributes 384 -> 0,
  rowsecurity 5905 -> 5399, dependency 171 -> 93, create_schema 84 -> 4, database 55 -> 39, updatable_views
  3410 -> 2921, stats_ext 5793 -> 5627, guc 264 -> 254; no test got worse except rangetypes 409 -> 415: its
  role section now runs, and the DROP TYPE ... CASCADE it reaches failed before too ("describing objects of
  catalog 2605"), so DROP ROLE now reports the leftover type; its other changed lines are the arithmetic
  overflow errors that move between runs on main as well. join and lock die under the 16G cap before and after.

## Loup note (not filed)

- Under `loup test`, a default parameter value on a module function (`detail: string = ""` on a function that is
  called both with and without it) failed with "unsupported intrinsic or unknown function
  '__q438_userError$default$4'"; worked around by making the parameter mandatory (commands/user.loup
  roleCmdError). Not reduced to a repro yet.

## What is left

- Default privileges for new types and large objects.
- Schema CREATE / USAGE checks at name lookup and object creation; EXECUTE checks on function calls; ownership
  checks of the other ALTER / DROP commands (functions, types, schemas, ...); aclnewowner for ALTER ... OWNER
  of objects other than relations.
- has_column_privilege, has_sequence_privilege and the other inquiry functions; pg_get_acl, aclexplode.
- DROP OWNED, REASSIGN OWNED; row-level security (policies, row_security_active, pg_stats' filter).
