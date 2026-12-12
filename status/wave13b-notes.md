# Wave 13b: DDL gaps (notes, 2026-12-11)

Branch `worktree-agent-a36b9eaf07256d3b8`, main merged in (a3faffd, then 5b7bfdd with wave 13c). Scratch
`$LOUP_PG_SCRATCH/wave13-ddl/`: `regress-before/` (the lead's 4b8d66e binary), `regress-after/` (`postgres-b5`,
this branch after the merge of 13c), `wire-after/` (every wire corpus), `check-summary.txt`, `unit-all.log`
(+ `unit-rerun.log`, `unit-rerun2.log` for timeouts), `build5.log`.

Merge-ready checks on the tree with 13c merged: `loup check` rc 0; error_locations, import_cycles and dupfuncs
show nothing new; native build5 built; unit suite (`JOBS=2 tools/test.sh`) 174 passed, 0 failed, 58 timeouts
under load (load average ~20), the 58 rerun with `--timeout 2400` 56 pass, the last 2 (initdb, system_views) pass
alone with `--timeout 3600`: 232/232. No new code of this wave passes a list field of an owned local to a call
that may raise (loup#2648; `scan2648.py` in scratch).

## Regress (diff lines, tests/harness/regress_each.sh; "after" includes main's waves 13a and 13c)

| test | before | after |
|---|---|---|
| create_table | 232 | 198 |
| create_table_like | 860 | 380 |
| domain | 2325 | 488 |
| create_cast | 110 | 110 |
| create_view | 146 | 138 |
| matview | 768 | 768 |
| select_into | 55 | 55 |
| create_am | 490 | 490 |
| opr_sanity | 2458 | 49 |
| misc_sanity | 118 | 118 |
| plpgsql | 410 | 293 |
| triggers | 1562 | 1060 |
| indexing | 862 | 311 |
| alter_table | 1768 | 1143 |
| comments | 0 | 0 |

What the remaining diffs of these tests are, where they touch this wave: create_cast stops at CREATE TYPE with a
base type definition (input/output functions); create_table at SQL-function inlining in partition key expressions;
domain at composite domains (record_in, "unrecognized node type: 0" for arrays of composite domains),
pg_basetype, pg_type_is_visible, ALTER TYPE ... ALTER ATTRIBUTE TYPE and information_schema; matview and
create_am are untouched (no CREATE MATERIALIZED VIEW, no CREATE ACCESS METHOD for tables).

Wire: run one by one, every corpus is identical on `postgres-b5`. A run of all of them in one diff_psql work
dir (`wire-after/`) differs in partitioning and views: the reference cluster's data dir is kept between corpora
(the Loup server starts fresh), partitioning.cases (13c) leaves its wpd/wpu/... tables behind, so views' `\dt`
lists them on the reference only, and pg_trigger rows come back in another heap order. 13c's own binary
(`wave13-partition-dml/postgres-build6`) gives the same two diffs in the same run (`wire-13c-all/`); alone each
is identical (`wire-b5p/`, `wire-b5v/`). Not this wave's: either the corpus drops what it creates or
diff_psql.sh starts each corpus on a fresh reference cluster.

## What is on the branch

COMMENT ON (commands/comment.loup, catalog/objectaddress_get.loup, catalog/pg_description.loup):
- get_object_address for every object type COMMENT ON names (relations and their columns, constraints, rules,
  triggers, policies; types and domains, domain constraints; functions / procedures / aggregates, operators;
  schemas, databases, tablespaces, roles, languages, extensions, foreign-data wrappers and servers, event
  triggers, access methods, publications, subscriptions, parameters; collations, conversions, operator classes
  and families, casts, transforms, large objects, text search objects, statistics) and check_object_ownership.
  Object types whose CREATE does not exist yet (statistics, foreign servers, ...) give upstream's "does not
  exist" errors.
- pg_description / pg_shdescription rows (CreateComments, CreateSharedComments, DeleteComments, GetComment) by
  index lookup; comments go with their objects (heap.loup deleteDependsOf, dependency_delete, dropdb).
- initdb's setup_description: the "implementation of <op> operator" rows for operator functions without a
  description (bin/initdb/initdb.loup setupDescription), and COMMENT ON LANGUAGE plpgsql. opr_sanity's
  description checks now pass.
- CREATE INDEX with an idxcomment (from LIKE ... INCLUDING COMMENTS) stores it (DefineIndex).
- getObjectDescription of casts ("cast from integer to ddl_pair": DROP ... CASCADE notices).

CREATE TABLE ... LIKE (parser/parse_utilcmd_like.loup, commands/tablecmds_like.loup):
- transformTableLikeClause: the columns (type, typmod, collation; INCLUDING IDENTITY with the sequence's options,
  STORAGE, COMPRESSION, COMMENTS), the not-null constraints (always, with their names), the relkind and privilege
  checks; the columns are processed in place of the clause.
- expandTableLikeClause, run after the table's own indexes and before its foreign keys: INCLUDING DEFAULTS
  (renumbered, whole-row error), CONSTRAINTS (CHECK constraints by name, one ALTER TABLE), INDEXES (each index
  cloned as ALTER TABLE ADD INDEX would, with its comment), and the constraint comments.
- Also: CREATE TABLE column STORAGE (GetAttributeStorage, moved from tablecmds_alter.loup), MergeAttributes'
  storage parameter conflicts, NO INHERIT not-null / CHECK constraints refused on partitioned tables
  (StoreRelNotNull, StoreRelCheck).
- Not yet: INCLUDING STATISTICS (there is no CREATE STATISTICS), GENERATED (no generated columns), column
  COMPRESSION in CREATE TABLE, foreign tables.

CREATE / DROP CAST (commands/functioncmds_cast.loup, commands/dropcmds.loup): CreateCast with every check and
CastCreate with its dependencies; the coercion machinery reads pg_cast, so a new cast is used at once. DROP CAST
[IF EXISTS] through RemoveObjects. create_cast itself still fails on CREATE TYPE with a base type definition.

Domains (commands/typecmds_domain.loup, executor/execExpr.loup, executor/execExprInterp.loup):
- CREATE DOMAIN with COLLATE, DEFAULT, NULL / NOT NULL, CHECK (VALUE through a parser hook), every error of
  DefineDomain; the domain's and its array type's pg_type rows, the pg_constraint rows (contypid), dependencies.
- ALTER DOMAIN SET / DROP DEFAULT, SET / DROP NOT NULL, ADD [NOT VALID] / DROP [IF EXISTS] / VALIDATE
  CONSTRAINT, with the checks of the existing column values (get_rels_with_domain, validateDomain*Constraint);
  a composite, array or range type over the domain used by a table column stops the change
  (find_composite_type_dependencies, columns only). ALTER DOMAIN / ALTER TYPE ... RENAME TO (RenameType) and
  ALTER DOMAIN ... RENAME CONSTRAINT.
- EXECUTE of a prepared statement with a domain parameter checks the domain (EvaluateParams runs the
  CoerceToDomain through the executor).
- CoerceToDomain is executed (EEOP_DOMAIN_NOTNULL / EEOP_DOMAIN_CHECK, CoerceToDomainValue as
  EEOP_DOMAIN_TESTVAL[_EXT]): the NOT NULL check first, then the CHECK constraints, a base domain's before its
  derived domain's, each domain's by name (load_domaintype_info); the errors carry the data type and constraint
  fields.
- domain_in (utils/adt/domains.loup): the base type's input, then domain_check_input
  (utils/adt/domains_check.loup), reached through FmgrSession.domainCheckInput because the generated function
  table cannot import the executor; soft errors for pg_input_is_valid / pg_input_error_info. Used by COPY and by
  array input.
- A domain value is stored, folded and sent as its base type: the typcache rows carry typbasetype
  (typcacheBaseType); storageKindOf, imageDatum / datumImageOf and the executor's Const reader strip domains;
  RowDescription carries the base type and typmod (printtup). Domains sort, compare and hash as their base type.
- Also: ResolveOpClass accepts a binary-coercible column type (an int4 partition key column with oid_ops).
- Not yet: domains over composite types (record_in is not implemented; "type ... is not composite"),
  pg_basetype, information_schema (domains, domain_constraints, column_domain_usage, check_constraints),
  domain_recv, domain_check; the compiled constraints of domain_in are not cached across calls (each input value
  compiles the CHECK expressions again: slow for a large COPY); a composite type's columns of the domain are
  not checked by ALTER DOMAIN (get_rels_with_domain follows only table columns); json/jsonpath/range code that
  dispatches on the type OID does not strip domains.

Not done: CREATE MATERIALIZED VIEW / REFRESH MATERIALIZED VIEW (task 5). CREATE TABLE AS / SELECT INTO were
already there (select_into's remaining diff is unrelated).
