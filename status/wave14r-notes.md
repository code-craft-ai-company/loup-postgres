# Wave 14r: CREATE AGGREGATE, base types, object ALTER / RENAME / OWNER / DROP commands, CALL

Branch `claude/upbeat-fermat-kkbd4s`, from main 48eb078. Written in a cloud session, without 14o / 14p / 14q (their
work was not on origin): expect small merge conflicts in functioncmds, utility and the fmgr tables (regenerate those with
`tools/fmgr/gen_fmgrtab.py`).

## Written

- **CREATE [OR REPLACE] AGGREGATE** (aggregatecmds.loup, pg_aggregate.loup) in all three syntaxes; user aggregates run
  in Agg and WindowAgg. Their support functions are called with the call site's types (fmgr_info_call), so polymorphic
  ones resolve.
- **CREATE TYPE** for base types and shell types, ALTER TYPE SET, ALTER TYPE ADD VALUE / RENAME VALUE, CREATE CAST,
  CREATE CONVERSION, ALTER OPERATOR, CREATE / ALTER OPERATOR FAMILY and CLASS, ALTER FUNCTION / PROCEDURE / ROUTINE /
  AGGREGATE, and RENAME / OWNER TO / SET SCHEMA / DROP of these objects.
- **Values of user base types**: a type made with CREATE TYPE is represented as the built-in type whose input function
  its input function is (`FmgrTypeRow.typrepr`, typcache `typcacheReprType`); a fixed-length type with a C input function
  (regress.so's widget, int44) is its bytes.
- **CALL** (commands/callcmds.loup: ExecuteCallStmt, CallStmtResultDesc; analyze.loup transformCallStmt): named, default,
  VARIADIC and output arguments, from the client (simple and extended protocol), SQL functions and PL/pgSQL (output
  arguments assigned back to the variables). **COMMIT / ROLLBACK [AND CHAIN]** in PL/pgSQL procedures and DO blocks
  outside a transaction block (xact.loup EndAndRestartTransaction). The atomic flag travels through
  `FmgrSession.nonAtomicCall`, set for exactly one call.
- **pg_identify_object, pg_identify_object_as_address, pg_get_object_address** (catalog/objectaddress_identity.loup,
  objectaddress_sql.loup), pg_encoding_to_char / pg_char_to_encoding / pg_encoding_max_length, pg_basetype, the cstring
  I/O functions.
- **Schema USAGE** is now checked on every explicit schema name (LookupExplicitNamespace), as upstream does.
- **Constant folding**: GREATEST / LEAST; an immutable SQL function whose body is not one simple expression is executed.
- **Assignment to nested fields and elements** (`SET d[1].r = ..`, `o.c.r`, domains over them): FieldStore in the
  executor, the old element passed to a nested assignment, constant folding of subscripted assignments.
- **Uses of a type that prevent its ALTER** (commands/typedependencies.loup): all of
  find_composite_type_dependencies. ALTER TYPE ... ALTER ATTRIBUTE TYPE, and ADD / DROP / ALTER ATTRIBUTE ... CASCADE
  on typed tables.
- current_schema, current_schemas, CURRENT_SCHEMA; the whole row of a function that returns a domain over a composite
  type.

- **CREATE COLLATION / ALTER COLLATION**, ALTER/CREATE TABLE features, more built-ins (see git log).
- **CLUSTER, REPACK, VACUUM FULL** (commands/repack*.loup, vacuum.loup), **ON COMMIT** (oncommit*.loup), **advisory
  locks** (storage/lmgr/advisorylock.loup, utils/adt/lockfuncs.loup), `*=` record image operators, interval aggregates,
  WAL file name functions.
- **Event triggers** (commands/event_trigger.loup, event_trigger_state.loup, event_trigger_address.loup): the four DDL
  events and login, pg_event_trigger_*. utility.loup's ProcessUtility wraps ProcessUtilityCommand; the commands' object
  addresses are looked up around the command, not returned by it. The command tags' event trigger flags are generated
  from cmdtaglist.h (`tools/tcop/gen_cmdtags.py`).
- **ALTER DATABASE** RENAME / options / SET TABLESPACE / REFRESH COLLATION VERSION (dbcommands_alter.loup), SECURITY
  LABEL's errors (seclabel.loup).
- Wire cases: event-triggers.cases, maintenance.cases (reference output taken; not yet compared with a native build).

## Left

- Tablespaces: DROP / ALTER TABLESPACE, options, reltablespace, default_tablespace, REINDEX (TABLESPACE).
- CLUSTER on a GiST index keeps the physical order.

- DROP TYPE ... CASCADE lists dependents in another order than upstream (create_type).
- CREATE TRANSFORM, regress.so's test_enc_conversion and the encoding conversion functions.
- COMMIT inside a loop over a non-read-only cursor is not refused (HoldPinnedPortals); FOR loops over queries read
  their rows first, so they are not affected.
