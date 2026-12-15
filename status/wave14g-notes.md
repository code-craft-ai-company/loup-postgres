# Wave 14g: foreign-data and logical-replication DDL and catalogs

Branch `worktree-agent-a138f4ab210868179`, from main c5d9d86, main merged up to dcc00d9. Scratch: `$LOUP_PG_SCRATCH/wave14-fdw-pub/` ($S below).

## State

Written:
- Foreign data. `source/backend/foreign/foreign.loup` (foreign/foreign.c): lookups of wrappers, servers and
  foreign tables, generic options (untransformRelOptions), GetFdwRoutine (a wrapper with a handler reports
  FEATURE_NOT_SUPPORTED: no FDW handlers yet; one without reports upstream's "has no handler"),
  GetUserMapping(Extended), pg_options_to_table, postgresql_fdw_validator (with the closest-match hint).
  `source/backend/commands/foreigncmds.loup` (commands/foreigncmds.c): CREATE / ALTER / DROP FOREIGN DATA WRAPPER
  (HANDLER, VALIDATOR, CONNECTION, options, the warnings when they change), SERVER, USER MAPPING, CREATE FOREIGN
  TABLE (partitions, inheritance, column options), ALTER FOREIGN TABLE ... OPTIONS, IMPORT FOREIGN SCHEMA's
  errors, OWNER TO and RENAME for wrappers, servers, publications and subscriptions (AlterObjectRename_internal).
  USAGE privileges (aclchk), has_foreign_data_wrapper_privilege / has_server_privilege (acl_funcs), aclexplode.
- Publications. `source/backend/catalog/pg_publication.loup` (catalog/pg_publication.c): the publication
  lookups, the published-relation lists (tables, schemas, ALL TABLES with EXCEPT, partitions via root),
  pg_get_publication_tables (both forms) behind pg_publication_tables. `source/backend/commands/publicationcmds.loup`
  (commands/publicationcmds.c): CREATE / ALTER PUBLICATION (options, publish, publish_via_partition_root,
  publish_generated_columns, ADD / SET / DROP TABLE with column lists and row filters, TABLES IN SCHEMA, ALL
  TABLES / ALL SEQUENCES, EXCEPT), the row-filter checks (mutable / user functions, simple expressions), the
  column-list checks, OWNER TO. DROP PUBLICATION goes through dropcmds.
- Replica identity. `source/backend/executor/execReplication.loup` (executor/execReplication.c
  CheckCmdReplicaIdentity, relcache.c RelationBuildPublicationDesc, pub_rf_contains_invalid_column,
  pub_contains_invalid_column): UPDATE / DELETE / MERGE / ON CONFLICT UPDATE on a published table without a
  usable replica identity, or whose row filter / column list uses columns outside it, fail as upstream.
- Subscriptions. `source/backend/commands/subscriptioncmds.loup` (commands/subscriptioncmds.c): CREATE / ALTER /
  DROP SUBSCRIPTION and OWNER TO with all the options and checks, the pg_subscription row, the dependency on a
  SERVER, the WARNING when not connected. `source/interfaces/libpq/fe_connect.loup` (PQconninfoParse) and
  `source/backend/replication/libpqwalreceiver/libpqwalreceiver.loup` (the conninfo syntax, password and
  proxy-option checks). There is no walreceiver: a command that must reach the publisher makes every check
  upstream makes first, then fails with "could not connect to the publisher: connections to a publisher are not
  supported by the Loup PostgreSQL server" (or the "invalid port number" libpq reports before connecting).
  test_fdw_connection of regress.so (test/regress/regress.loup).
- pg_lsn: `source/backend/utils/adt/pg_lsn.loup` (in, out, comparisons) in the "int" fmgr family.
- has_column_privilege(..., text column, ...) (6 forms); acldefault() (acldefault_sql, behind
  information_schema.usage_privileges / role_usage_grants).
- findDependentObjects refuses to drop an object a subscription depends on (dependency.c:877).
- Fixes found on the way (all generic, not FDW-only): `SET search_path = ''` was refused (an empty quoted name is
  allowed, variable.loup splitIdentifierString); DROP SCHEMA ... CASCADE of a table with a TOAST table failed
  with "cache lookup failed for relation" (the cascade dropped the TOAST table first, heap_drop_with_catalog then
  dropped it again); ALTER TABLE ... ADD COLUMN ... serial now makes the table's owner own the sequence
  (seqstmt->ownerId); a partition refuses DROP NOT NULL on a column NOT NULL in its parent (tablecmds.c:8427);
  CREATE UNIQUE INDEX on a partitioned table with a foreign partition anywhere below reports the named table
  (ProcessUtilitySlow); ATTACH PARTITION refuses a table named in a publication's EXCEPT clause; ALTER TABLE ADD
  COLUMN ... OPTIONS stores attfdwoptions; ALTER FOREIGN TABLE ADD PRIMARY KEY / UNIQUE / FOREIGN KEY give
  transformTableConstraint's errors; INSERT / UPDATE / DELETE on a foreign table give make_modifytable's
  "has no handler".

Shared files touched (kept small): utility.loup (dispatch, tags, OWNER TO, RENAME), nodeModifyTable.loup
(CheckCmdReplicaIdentity calls in ExecInitModifyTable and the partition router's ON CONFLICT), tablecmds*.loup /
parse_utilcmd.loup / heap.loup / indexcmds.loup / plancat.loup (foreign tables), dependency_delete.loup,
objectaddress.loup, pg_shdepend.loup (user mappings), aclchk*.loup, dropcmds.loup, guc.loup
(testConfigOption), variable.loup (splitIdentifierString), modifytable.loup (GetFdwRoutineByRelId), regress.loup,
acl_funcs.loup, gen_fmgrtab.py (pg_lsn, pg_publication, foreign families). fmgr: 1985 of 3149 implemented.

## Measurements

regress_each (diff lines / peak MB / seconds), before = $S/postgres-main (main at c5d9d86), after =
$S/postgres-14g3 (this branch with main 7975dcd merged: 14e and 14f are in "after" too). Logs:
$S/regress-before/summary.txt, $S/regress-after/summary.txt.

| test | before | after |
|---|---|---|
| foreign_data | 2304 / 1919 / 19 | 25 / 2501 / 69 |
| publication | 2229 / 1864 / 19 | 59 / 2161 / 58 |
| subscription | 795 / 1389 / 5 | 48 / 1425 / 16 |
| privileges | 1896 / 1526 / 46 | 1837 / 1580 / 48 |
| alter_table | 1089 / 3495 / 225 | 1024 / 3487 / 244 |
| create_table | 198 / 1797 / 40 | 198 / 1805 / 55 |
| inherit | 516 / 2518 / 89 | 504 / 2508 / 121 |
| partition_prune | 650 / 1582 / 49 | 650 / 1588 / 68 |
| object_address | 746 / 1441 / 13 | 709 / 1455 / 19 |
| alter_generic | 894 / 1375 / 12 | 846 / 1389 / 16 |
| dependency | 90 / 1396 / 13 | 90 / 1410 / 15 |
| psql | 1229 / 2388 / 43 | 1229 / 2390 / 58 |
| rules | 352 / 1638 / 29 | 267 / 1647 / 29 |
| sysviews | 190 / 1363 / 10 | 190 / 1376 / 9 |

Seconds were measured under a load average of 13-18 (other agents' builds), so they are noisy.
Wire corpus tests/compat/wire/fdw-publication.cases: 135 cases, identical to 19.0; all 38 corpora identical.

## Left

- foreign_data (25 lines): REASSIGN OWNED / DROP OWNED (ReassignOwnedStmt / DropOwnedStmt are not implemented;
  the later DROP ROLE / DROP ... CASCADE lines follow from it).
- publication (59 lines): pg_identify_object / pg_get_object_address, ALTER TABLE SET LOGGED / UNLOGGED, CREATE
  OPERATOR, CREATE COLLATION, ADD CONSTRAINT ... USING INDEX, user-defined functions in virtual generated
  columns: none of these is publication code.
- subscription (48 lines): pg_stat_subscription_stats / pg_stat_reset_subscription_stats (no statistics
  collector); utility statements inside SQL functions ("cannot be executed from a function").
- Connecting to a publisher at all (walreceiver, slots, pg_subscription_rel, replication origins); FDW handlers.
