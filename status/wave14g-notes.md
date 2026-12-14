# Wave 14g: foreign-data and logical-replication DDL and catalogs

Branch `worktree-agent-a138f4ab210868179`, from main c5d9d86. Scratch: `$LOUP_PG_SCRATCH/wave14-fdw-pub/` ($S below).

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
- has_column_privilege(..., text column, ...) (6 forms).
- findDependentObjects refuses to drop an object a subscription depends on (dependency.c:877).

Shared files touched (kept small): utility.loup (dispatch, tags, OWNER TO, RENAME), nodeModifyTable.loup
(CheckCmdReplicaIdentity calls in ExecInitModifyTable and the partition router's ON CONFLICT), tablecmds*.loup /
parse_utilcmd.loup / heap.loup / indexcmds.loup / plancat.loup (foreign tables), dependency_delete.loup,
objectaddress.loup, pg_shdepend.loup (user mappings), aclchk*.loup, dropcmds.loup, guc.loup
(testConfigOption), regress.loup, acl_funcs.loup, gen_fmgrtab.py (pg_lsn, pg_publication, foreign families).

## Measurements

(filled in below)

## Left

- DROP OWNED / REASSIGN OWNED (foreign_data).
- pg_stat_subscription_stats / pg_stat_reset_subscription_stats (subscription): no statistics collector.
- Utility statements inside SQL functions (subscription's "cannot be executed from a function").
- Connecting to a publisher at all (walreceiver, slots, pg_subscription_rel, replication origins).
