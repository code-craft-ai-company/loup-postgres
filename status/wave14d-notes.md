# Wave 14d: full text search (agent 14d)

Branch `worktree-agent-a10702f6c43f454f8`. Scratch: `$LOUP_PG_SCRATCH/wave14-textsearch`.

## What works

- Types (c1c7e1e): tsvector / tsquery I/O, send/recv, operators, TS_execute with phrase operators and
  locations, ranking (ts_rank, ts_rank_cd), tsvector editing functions (strip, setweight, ts_delete, unnest,
  ts_filter, array conversions, ||), tsquery operators and tsquery_rewrite helpers (`utils/adt/ts*.loup`).
- Default parser (e698981): `tsearch/wparser_def.loup` with the state tables generated from wparser_def.c
  (`tools/tsearch/gen_wparser_tables.py`), prsd_lextype, prsd_headline.
- Parsing with configurations: `tsearch/ts_parse.loup` (parsetext, hlparsetext, LexizeExec with multiword
  dictionaries), `tsearch/to_tsany.loup` (to_tsvector, to/plainto/phraseto/websearch_to_tsquery, the json(b)
  variants of to_tsvector), `tsearch/wparser.loup` (ts_token_type, ts_parse, ts_headline incl. json/jsonb,
  ts_lexize), `utils/cache/ts_cache.loup` (parser / dictionary / configuration lookups, getTSCurrentConfig).
- Dictionaries: simple, synonym, snowball (`snowball/dict_snowball.loup`; the english stemmer ported from
  libstemmer's stem_UTF_8_english.c, checked on 5502 words against 19.0's ts_lexize), ispell / MySpell /
  Hunspell (`tsearch/spell.loup`, `regis.loup`, `dict_ispell.loup`: all ts_lexize results and file-mismatch
  errors of tsdicts), thesaurus (`tsearch/dict_thesaurus.loup`).
- DDL (`commands/tsearchcmds.loup`): CREATE TEXT SEARCH PARSER / DICTIONARY / TEMPLATE / CONFIGURATION (COPY),
  ALTER TEXT SEARCH DICTIONARY / CONFIGURATION (ADD / ALTER / DROP MAPPING, REPLACE), DROP of the four kinds
  with dependencies (DETAIL lines via objectaddress's new descriptions), ownership checks.
- initdb runs `<share>/snowball_create.sql` (main.lphc; the initdb cache key includes its digest).
- ts_stat (`tsearch/ts_stat.loup`), ts_rewrite incl. the query form (`utils/adt/tsquery_rewrite.loup`),
  tsvector_update_trigger(_column) (`tsearch/ts_stat_trigger.loup`, dispatched by trigger_exec).
- Error LOCATIONs of the TS files match upstream (`tools/lint/error_locations.py` clean for them).

## Design notes

- tsvector / tsquery are Datum.Bytes in upstream's binary layout; TSVectorData / TSQueryData decode them.
- Dictionaries are TSDictionary objects built by the template's init function (ts_cache dispatches on the
  prosrc), cached per dictionary OID and rebuilt when the pg_ts_dict row changes.
- The ispell word tree and affix trees are int arenas (no linked nodes: native-friendly); the thesaurus's
  LexemeInfo lists likewise, with nextvariant links mutated by lexize as upstream.
- The thesaurus finds its subdictionary through `ts_public.TSDictResolver` (implemented in ts_cache), since
  the templates cannot import ts_cache. It is looked up once, when the thesaurus is built.
- commands.define is not imported by modules the fmgr adapters reach (an import cycle makes `loup check`
  report bogus Datum type errors: status/loup-asks/import-cycle-type-identity-errors.md); ts_utils has its own
  defGetString / defGetBoolean.

## Measurements

regress_each (diff lines, peak RSS MB, seconds). Before: main's binary at the start of the wave. After: the
final build (merge 958c2c6, with main 7975dcd merged in, so the non-TS rows also include waves 14c, 14e and
14f).

| test           | before (lines / MB / s) | after (lines / MB / s) |
|----------------|-------------------------|------------------------|
| tstypes        | 2340 / 1309 / 6         | 0 / 1450 / 12          |
| tsearch        | 4122 / 1354 / 9         | 168 / 1863 / 41        |
| tsdicts        | 1039 / 1295 / 8         | 0 / 1389 / 15          |
| strings        | 154 / 1377 / 19         | 154 / 1465 / 20        |
| text           | 76 / 1298 / 14          | 76 / 1386 / 13         |
| json           | 1545 / 1357 / 17        | 9 / 1455 / 18          |
| jsonb          | 2210 / 1790 / 39        | 114 / 1904 / 36        |
| opr_sanity     | 49 / 1770 / 41          | 37 / 1863 / 38         |
| type_sanity    | 32 / 1389 / 21          | 20 / 1478 / 20         |
| psql           | 1237 / 2328 / 65        | 1197 / 2402 / 59       |
| misc_functions | 840 / 1320 / 17         | 826 / 1409 / 16        |
| triggers       | 1050 / 1536 / 48        | 71 / 1738 / 85         |

No hunk left in json, jsonb, psql or triggers involves text search (json(b)_to_tsvector, to_tsvector(json/jsonb) and
ts_headline(json/jsonb) all match).
tsearch's remaining 168 lines are all GIN / GiST: CREATE INDEX ... USING gist / gin fails, so the EXPLAIN plans
that expect index scans show seq scans, and the follow-on index drops fail.

## Verification (final source, merge 958c2c6)

- `loup check`: rc 0, no errors ($LOUP_PG_SCRATCH/wave14-textsearch/fullcheck9.txt).
- Native build: rc 0, 191 min (build7.log); binary copied to bin-b7.
- tools/test.sh: 180 passed, 0 failed, 68 timeouts (unittests5.log); the 68 rerun with
  `loup test --strict --jobs 2 --timeout 2400`: 68 passed (timeouts-rerun5.log).
- Wire corpora: all 38 identical, textsearch.cases 58 cases (wire-final7/). alter_table's first run timed out
  on server start (a fresh binary building its initdb cache) and was identical when rerun.
- regress_each: the table above (regress-final7/).
- dupfuncs: no new duplicates.

## What is left

- GIN and GiST access methods (tsginidx.c, tsgistidx.c) and the index parts of tsearch (the `@@` index scans,
  gtsvector, gin_extract_*): no GIN/GiST AM exists yet.
- ts_typanalyze: ANALYZE gives a tsvector column the standard statistics, not upstream's MCELEM slot (tsquerysel
  handles both: without MCELEM it uses the default per-operand selectivities, as upstream does).
- The check hook of default_text_search_config (canonical name, NOTICE + error for a missing configuration):
  guc test.
- Snowball languages other than english (the regress tests use only english); their configurations exist
  but to_tsvector with them fails "not supported".
- Parsers and templates other than the built-in ones (custom C functions cannot run).
- tsvector_update_trigger always recomputes on UPDATE (tg_updatedcols is not passed by the trigger manager).
- The thesaurus does not re-look-up its subdictionary when that dictionary is altered.
- The OIDs snowball_create.sql's objects get at initdb differ from 19.0's (english is 12404 here, 12439 there):
  no regress output shows them.

## Fixed outside text search

- execTypes.exprType: an ARRAY_SUBLINK SubPlan's type is now the promoted array type, as in nodeFuncs.c. Before,
  every correlated `ARRAY(subquery)` returned 0 (or "-" for a reg* element). ts_debug and psql's `\dF+` need it.
  Wave 14e fixed the same bug; the merge kept main's version.
- datumimage / execTypes / heaptuple: tsvector, tsquery and gtsvector are now binary varlenas (Datum.Bytes).
- regproc: pg_ts_{parser,dict,template,config}_is_visible (psql's `\dF*`).
- Native build: `byteLength()` on a string bound from `match` on an Option does not lower (a known repro:
  status/loup-asks/native-unlowered-list-string-methods.md). The readline loops now call `ts_locale.tsLineLen`.

## Shared files touched

utility.loup (TS command tags and dispatch), dropcmds.loup (TS objects), dependency_delete.loup (TS classes),
objectaddress.loup (TS descriptions), pg_proc.loup (dict_snowball C functions accepted), trigger_exec.loup
(tsvector_update_trigger), main.lphc (snowball_create.sql), tools/fmgr/gen_fmgrtab.py (tsearch family),
generated fmgrtab_tsearch.loup, ts_public / ts_cache, datumimage.loup, execTypes.loup, heaptuple.loup
(storage kind), selfuncs_misc.loup (tsquerysel), regproc.loup (pg_ts_*_is_visible).
