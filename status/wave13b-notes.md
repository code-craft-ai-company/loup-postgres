# Wave 13b: DDL gaps (notes, 2026-12-11)

Branch `worktree-agent-a36b9eaf07256d3b8` (on top of `lead-integrate-12de`, 4b8d66e). Scratch:
`$LOUP_PG_SCRATCH/wave13-ddl/` (`regress-before/`, `regress-after/`: the pg_regress runs; `*.log`: every check,
test and build quoted below; `ddl-ref.out`: the reference output of tests/compat/wire/ddl.cases).

## What is on the branch

COMMENT ON (commands/comment.loup, catalog/objectaddress_get.loup, catalog/pg_description.loup):
- get_object_address for every object type COMMENT ON names (relations and their columns, constraints, rules,
  triggers, policies; types and domains, domain constraints; functions / procedures / aggregates, operators;
  schemas, databases, tablespaces, roles, languages, extensions, foreign-data wrappers and servers, event
  triggers, access methods, publications, subscriptions, parameters; collations, conversions, operator classes
  and families, casts, transforms, large objects, text search objects, statistics) and check_object_ownership.
- pg_description / pg_shdescription rows (CreateComments, CreateSharedComments, DeleteComments, GetComment) by
  index lookup; comments go with their objects (heap.loup deleteDependsOf, dependency_delete, dropdb).
- initdb's setup_description: the "implementation of <op> operator" rows for operator functions without a
  description (bin/initdb/initdb.loup setupDescription, run on the bootstrap catalog), and COMMENT ON LANGUAGE
  plpgsql. obj_description / col_description / shobj_description are the SQL functions of pg_proc.dat.
- CREATE INDEX ... with an idxcomment (from LIKE ... INCLUDING COMMENTS) stores it (DefineIndex).

CREATE TABLE ... LIKE (parser/parse_utilcmd_like.loup, commands/tablecmds_like.loup):
- transformTableLikeClause: the columns (type, typmod, collation; INCLUDING IDENTITY with the sequence's options,
  STORAGE, COMPRESSION, COMMENTS), the not-null constraints (always, with their names), the relkind and privilege
  checks; the columns are processed in place of the clause.
- expandTableLikeClause, run after the table's own indexes and before its foreign keys: INCLUDING DEFAULTS
  (renumbered, whole-row error), CONSTRAINTS (CHECK constraints by name, one ALTER TABLE), INDEXES (each index
  cloned as ALTER TABLE ADD INDEX would, with its comment), and the constraint comments.
- Not yet: INCLUDING STATISTICS (there is no CREATE STATISTICS), GENERATED (no generated columns).

CREATE / DROP CAST (commands/functioncmds_cast.loup, commands/dropcmds.loup): CreateCast with every check and
CastCreate with its dependencies; the coercion machinery reads pg_cast, so a new cast is used at once. DROP CAST
[IF EXISTS] through RemoveObjects.

Domains (commands/typecmds_domain.loup, executor/execExpr.loup, executor/execExprInterp.loup):
- CREATE DOMAIN with COLLATE, DEFAULT, NULL / NOT NULL, CHECK (VALUE through a parser hook), every error of
  DefineDomain; the domain's and its array type's pg_type rows, the pg_constraint rows (contypid), dependencies.
- ALTER DOMAIN SET / DROP DEFAULT, SET / DROP NOT NULL, ADD [NOT VALID] / DROP [IF EXISTS] / VALIDATE
  CONSTRAINT, with the checks of the existing column values (get_rels_with_domain, validateDomain*Constraint).
- CoerceToDomain is executed (EEOP_DOMAIN_NOTNULL / EEOP_DOMAIN_CHECK, CoerceToDomainValue as
  EEOP_DOMAIN_TESTVAL[_EXT]): the NOT NULL check first, then the CHECK constraints, a base domain's before its
  derived domain's, each domain's by name (load_domaintype_info); the errors carry the data type and constraint
  fields.
- domain_in (utils/adt/domains.loup): the base type's input, then domain_check_input
  (utils/adt/domains_check.loup), reached through FmgrSession.domainCheckInput because the generated function
  table cannot import the executor; soft errors for pg_input_is_valid / pg_input_error_info. Used by COPY and by
  array and record input.
- Not yet: domain_recv, domain_check; the compiled constraints of domain_in are not cached across calls (each
  input value compiles the CHECK expressions again: slow for a large COPY); a composite type's columns of the
  domain are not checked by ALTER DOMAIN (get_rels_with_domain follows only table columns).

Not done: CREATE MATERIALIZED VIEW / REFRESH (task 5).
