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
- **Tablespaces** (commands/tablespace.loup, tablespace_lookup.loup): options, DROP / RENAME / SET / RESET,
  reltablespace of tables, TOAST tables and indexes, default_tablespace, ALTER ... SET TABLESPACE, ALTER ... ALL IN
  TABLESPACE, REINDEX (TABLESPACE), dependencies; pg_tablespace_location, pg_tablespace_databases,
  pg_relation_filepath (utils/adt/tablespace_funcs.loup).
- **TOAST** (specs/storage.md): pglz byte for byte, out-of-line values, compressed index keys, TOAST tables for tables
  that come to need one by ALTER TABLE, pg_column_size / _compression / _toast_chunk_id of stored values; regress.so's
  test_pglz_*. Wire case toast.cases, unit tests pg_lzcompress_test and toast_sql_test.
- **CREATE privilege on the target schema** in every CREATE command that names one.
- **Binary receive / send functions** of every type (`*_recv`, `*_send`; utils/fmgr/receive.loup), used by Bind.
  `tests/harness/tools/diff_binary.py --ref PORT --port PORT` compares them with the reference.
- **Values of composite types**: heap attributes, constants, range subtypes (heaptuple.loup KIND_COMPOSITE).
- **Column COMPRESSION** (CREATE TABLE, ADD COLUMN, SET COMPRESSION, inheritance conflicts; pglz only: like the
  reference build, lz4 is refused). A table rewritten by ALTER TABLE, CLUSTER or VACUUM FULL loses a TOAST table it no
  longer needs.
- **ADD COLUMN** builds its default as upstream (domain defaults and constraints; a domain constraint forces a
  rewrite).
- **Maintenance runs as the table's owner** in a security-restricted operation with search_path "pg_catalog, pg_temp"
  (utils/init/usercontext.loup): CREATE INDEX, REINDEX, ANALYZE, CLUSTER / REPACK, REFRESH MATERIALIZED VIEW.
- **Event triggers** for CREATE TABLE AS, SELECT INTO and CREATE MATERIALIZED VIEW, which the session runs itself
  (utility.loup beginUtilityEvents / endUtilityEvents).
- **Recovery functions** (pg_is_in_recovery, pg_last_wal_replay_lsn, pg_promote, ...: their answers on a primary).
- **LOAD** (utils/fmgr/dfmgr.loup): the libraries that are part of the server; PL/pgSQL's defines the plpgsql.* settings
  and reserves the prefix, also at the language's first use in a session.
- **LISTEN / NOTIFY / UNLISTEN** (commands/asynccmds.loup, storage/lmgr/notify_state.loup; `async` is a Loup keyword),
  pg_notify, pg_listening_channels, pg_notification_queue_usage. No queue file: a committed notification goes straight
  to the listening sessions' inboxes, so the queue usage is always 0. Idle sessions get theirs at once.
- **DISCARD TEMP / ALL** drop the temporary objects; DISCARD, LISTEN, ... refuse a security-restricted operation.
- **Settings' check hooks**: log_min_messages (per process type), default_text_search_config, output_plugin_libraries,
  plpgsql.extra_*; placeholders become real settings when PL/pgSQL is loaded.
- NOTICE "type reference %s converted to %s" for %TYPE in CREATE FUNCTION.
- **The search path** as preprocessNamespacePath / finalNamespacePath build it (namespaces.loup): pg_temp where it is
  listed, "$user" is the current role, schemas without USAGE are left out, a leading pg_temp is the creation schema;
  functions, operators, operator classes, collations, conversions and text search objects are never looked up in the
  temporary schema.
- VACUUM FULL / CLUSTER rebuild indexes without checking constraints (an index left invalid stays so); ALTER COLUMN TYPE
  timestamp <-> timestamptz needs no rewrite in a UTC session.
- Wire cases to compare after the next native build: create-privileges.cases, composite-values.cases, tablespaces.cases,
  toast.cases, listen-notify.cases, search-path.cases.
- Wire cases: event-triggers.cases, maintenance.cases (reference output taken; not yet compared with a native build).

## Left

- A tablespace at a real directory (LOCATION '/dir'): only in-place ones (allow_in_place_tablespaces) work.
  temp_tablespaces is accepted but temporary relations stay in the database's own tablespace.
- CLUSTER on a GiST index keeps the physical order.

- DROP TYPE ... CASCADE lists dependents in another order than upstream (create_type).
- CREATE TRANSFORM, regress.so's test_enc_conversion and the encoding conversion functions.
- COMMIT inside a loop over a non-read-only cursor is not refused (HoldPinnedPortals); FOR loops over queries read
  their rows first, so they are not affected.
