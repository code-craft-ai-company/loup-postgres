# Wave 14e: JSON and SQL/JSON (agent 14e)

Branch `worktree-agent-a16aa7b9437279e5f`. Scratch: `$LOUP_PG_SCRATCH/wave14-json`.

## What works now

- Record types: `typcache.loup` registers anonymous record types (assign_record_type_typmod /
  lookup_record_type); RowExpr and whole-row Vars of RECORD type get a typmod, SRFs returning RECORD are
  blessed, `funcapi.lookup_rowtype_tupdesc_typmod` raises "record type has not been registered".
- json.c / jsonb.c composites: row_to_json (and _pretty), to_json / to_jsonb / json_agg / jsonb_agg of rows and
  of nested composites and arrays of them, JSONTYPE_CAST (a type's cast to json), domains looked through.
- `jsonfuncs_populate.loup` rewritten as upstream's populate machinery: json(b)_populate_record(set),
  json(b)_to_record(set), jsonb_populate_record_valid; nested composites, arrays (json tape walk and jsonb
  iterator, dimension checks and their errors), domains (soft checks), json_populate_type for SQL/JSON
  RETURNING a domain / composite / array.
- json(b)_each, json(b)_each_text (materialized SRFs).
- jsonb subscripting (jsonbsubs.c): fetch and assignment in the executor (`j['a'][1]`, `UPDATE ... SET
  j['a'] = ...`, NULL source, gap filling, the subscript errors) and in the planner's constant folding.
- SQL/JSON: contain_mutable_functions of JsonConstructorExpr / JsonExpr (to_json_is_immutable, jspIsMutable);
  deparsing of JsonValueExpr, JsonConstructorExpr (incl. JSON_OBJECTAGG / JSON_ARRAYAGG as Aggref and
  WindowFunc, and as Vars of a lower plan node in EXPLAIN), JsonIsPredicate, JsonExpr and JSON_TABLE (views,
  EXPLAIN VERBOSE); ON ERROR / ON EMPTY expressions coerced to a domain fail softly into "could not coerce ...
  to the RETURNING type"; IS JSON on json-typed input fixed (a native miscompile worked around:
  status/loup-asks/native-and-guard-clobbers-bool.md). I/O coercions inside ON ERROR / ON EMPTY fail softly
  (CoerceViaIO with an escontext, upstream's EEOP_IOCOERCE_SAFE); a soft CoerceToDomain skips its remaining
  constraints once an error is saved (EEOP_JUMP_IF_SOFT_ERROR, upstream's jump on error_occurred), as do
  populate_domain and populate_record; EXISTS coerced to a domain over int checks the domain
  (exists_check_domain); PASSING a domain over a string type.
- record_in (rowtypes.c): composite literals ('(1,x)'::t), and through it json(b)_populate_record of a string
  composite field, JSON_TABLE composite columns.
- Executor: correlated `ARRAY(SELECT x)` has the array type (exprType of an ARRAY SubPlan: it returned the
  element, so to_jsonb(ARRAY(...)) and friends saw an int); nodeAgg: presorted DISTINCT over several
  arguments (json(b)_object_agg(DISTINCT k, v)) sorts per group instead of the single-argument path.
- Encodings: getdatabaseencoding, pg_client_encoding, convert / convert_to / convert_from
  (`backend/utils/mb/mbutils_sql.loup`; UTF8 and SQL_ASCII, other encodings refused as before).
- Functions can raise notices (`FmgrSession.emitNotice`, delivered by the statement session): jsonpath's
  `.time(n)` / `.timestamp(n)` precision WARNINGs.

## Measurements

regress_each, diff lines / peak MB / seconds. Before: main f3995ae's binary; after: this branch merged with
main 6070d48 (14b, 14c), bbd2409, native. Logs: `$LOUP_PG_SCRATCH/wave14-json/regress-before`,
`sample-before`, `regress-final4` (both sets, after). The ~60 MB higher peak after is main's (it is there before
the merge too: 794af75 measured json 1378, plpgsql 1528).

| test | before | after |
|---|---|---|
| json | 1545 / 1367 / 9 | 336 / 1470 / 13 |
| jsonb | 2210 / 1791 / 16 | 441 / 1877 / 27 |
| json_encoding | 12 / 1294 / 7 | 0 / 1356 / 10 |
| jsonpath | 0 / 1304 / 6 | 0 / 1365 / 9 |
| jsonb_jsonpath | 16 / 1380 / 9 | 0 / 1442 / 13 |
| sqljson | 672 / 1357 / 9 | 44 / 1420 / 14 |
| sqljson_queryfuncs | 563 / 1345 / 8 | 39 / 1443 / 15 |
| sqljson_jsontable | 455 / 1353 / 8 | 16 / 1416 / 13 |
| strings | 154 / 1377 / 20 | 154 / 1440 / 12 |
| text | 76 / 1298 / 14 | 76 / 1361 / 10 |
| arrays | 486 / 1371 / 23 | 454 / 1434 / 16 |
| rowtypes | 906 / 1392 / 21 | 680 / 1456 / 15 |
| select_into | 49 / 1300 / 15 | 49 / 1363 / 10 |
| opr_sanity | 49 / 1770 / 38 | 37 / 1838 / 24 |
| type_sanity | 32 / 1389 / 19 | 20 / 1453 / 12 |
| misc_functions | 840 / 1320 / 13 | 826 / 1384 / 11 |
| plpgsql | 293 / 1522 / 52 | 293 / 1585 / 46 |

(Seconds depend on the machine's load: other agents' builds and tests ran throughout. Part of the
opr_sanity / type_sanity / misc_functions / queryfuncs gains after the merge are 14b/14c's.)

Verification of the final source (bbd2409): `loup check` rc 0 (`wave14-json/check6.log`); native build
(`wave14-json/build4.log`); all 35 wire corpora identical (`wave14-json/wire-bin4/summary.txt`; json-records
78 cases); `tools/test.sh` 178 passed, 0 failed, 63 timeouts (`wave14-json/unit3.log`), the timeouts rerun
with `loup test --strict --jobs 2 --timeout 2400` (`wave14-json/unit3-rerun.log`: 63 passed, 0 failed); dupfuncs 194, no new ones.

## What is left

- sqljson_mystr / queryfuncs_str: CREATE TYPE with a base type definition and shell types for internal
  functions.
- Text search over json (to_tsvector, ts_headline: 14d), GIN indexes (EXPLAIN plans in jsonb), pg_column_size
  and TOAST ("row is too big" for 100 kB values, pg_column_toast_chunk_id), table inheritance,
  information_schema.check_constraints, row_security_active (json/jsonb ANALYZE stats query).
- sqljson_jsontable row order of `generate_series x, generate_series y, JSON_TABLE(... PASSING x, y)`: a
  planner difference, not JSON's. With two plain rels that a third LATERAL rel references, upstream never joins
  the two first (both have join restrictions, no clause links them) and plans `y ⋈ (x ⋈ jt)`; we build
  `(x ⋈ y) ⋈ jt` (cheaper, so it wins). Same with `generate_series(1, x+y) z` instead of JSON_TABLE.
  joinrels.loup's has_join_restriction / join_search_one_level read like upstream; not traced further.
- Composite constants: record_in works at run time (text::t, populate, JSON_TABLE), but a literal folded at
  parse time (`'(1,x)'::t`) fails "constant of type N is not supported yet" (parse_node.datumImage: Const
  images have no composite form; 11 diff hunks of rowtypes). Needs a composite Const image and its decoding.
- record_recv / record_send, hash_record_extended (rowtypes.c).

## Shared files touched

typcache.loup, funcapi.loup, fmgrapi.loup, fmgr.loup, fmgrsession.loup, sqlfunc_session.loup (emitNotice),
execExpr.loup / execExprInterp.loup (RECORD typmods, jsonb subscripting, soft domain checks of SQL/JSON
behaviors), execnodes.loup (ExprState.softJsonBlock), execSRF.loup, clauses.loup, constfold.loup,
ruleutils.loup, execTypes.loup (exprType of an ARRAY SubPlan), nodeAgg.loup (multi-argument DISTINCT),
rowtypes.loup (record_in), jsonpath_exec.loup, gen_fmgrtab.py and the generated fmgrtab files
(1931 implemented built-ins; tests/unit/fmgr/fmgr_test.lpscr counts them and skips composite types in its
round trips). New opcode EEOP_JUMP_IF_SOFT_ERROR = 74 (EEOP_LAST 75).
