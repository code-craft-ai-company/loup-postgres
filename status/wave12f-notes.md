# Wave 12f: catalog sizes and statistics (notes to resume from)

Branch worktree-agent-a453b5723b37f66f1, ports 556xx, scratch $LOUP_PG_SCRATCH/wave12-catalog-stats/.

## Problem

The planner saw the system catalogs as empty: RelationGetNumberOfBlocksById returned pg_class.relpages (0) for the
catalog store's relations, the catalogs had no pg_statistic rows, so catalog scans were estimated at ~1 row.
opr_sanity's pg_proc self-join became a Nested Loop of two Seq Scans (11M qual evaluations; with the per-row
Result/Datum leak, OOM at 16 G), and catalog EXPLAIN costs/plans differed from upstream.

## Decision: upstream's initdb figures, then a size model

Computing catalog sizes from our own catalog rows cannot match upstream yet: our catalogs lack rows initdb's
SQL adds (pg_depend 445 vs 1770, pg_constraint 0 vs 194, pg_class 344 vs 421, collations, descriptions,
information_schema, ...), and upstream's page counts carry initdb's dead-tuple history (pg_attribute: 67 pages
for 3259 rows). So:

1. tools/catalog/gen_catalog_stats.py makes a fresh reference cluster (initdb --no-locale -E UTF8 -U POSTGRES)
   and writes source/backend/catalog/initdb_stats_rows.loup: for the 258 catalog relations, indexes and TOAST
   tables (OID < 12000) their pg_class figures, block count, btree root level / leaf pages / leaf free space,
   per-page heap free space (PageGetHeapFreeSpace, read from the relation files); and the 396 pg_statistic rows
   of those relations (reg* values as OIDs, superuser name as the token POSTGRES). `--check` regenerates and
   compares (deterministic: verified); `--compare PORT` diffs a running Loup server's catalog pg_class figures
   and pg_statistic rows against the reference.
2. bin/initdb/vacuum_db.loup vacuumDb (called by main.lphc after make_template0/make_postgres, before the
   initdb cache is written): sets the catalogs' pg_class relpages/reltuples/relallvisible/relallfrozen in
   place and fills pg_statistic.
3. backend/catalog/catphys.loup: the physical size model. Per database (copied by CREATE DATABASE) and one for
   the shared catalogs, kept in catxact's CatServer; enabled by enableCatalogSizes() (main.lphc only: unit
   tests keep the old behaviour). Every CatalogTupleInsert/Update grows the heap as hio.c places tuples
   (target block, FSM first fit with categories, extend) and the indexes approximately (see the header).
   RelationGetNumberOfBlocksById and plancat_index's tree height read it.
4. Upstream updates pg_class figures in place (heap_inplace_update): index_update_stats and vac_update_relstats
   use CatalogTupleUpdateInplace (no physical growth, no dead row). VACUUM of a catalog (by name or
   database-wide) sets relpages = the model's blocks, reltuples = initdb's figure + rows added since,
   relallvisible = relpages; its indexes only when the catalog had dead rows (btvacuumcleanup without a bulk
   delete returns no stats).
5. The executor needed two things the new catalog plans use: Memoize (nodeMemoize.loup; every lookup a miss,
   which returns the same rows) and tableoid of catalog tuples (was 0; opr_sanity's pg_description anti-joins
   on p.tableoid = d.classoid returned every row).

## Measurements

Scratch: $LOUP_PG_SCRATCH/wave12-catalog-stats/ ($S below).

Final build bin-2 = 9a8a4f4 (51 min, maxrss 12.0 GB; $S/build-2.log).
Unit suite on 9a8a4f4: 227/227 (JOBS=2 tools/test.sh: 200 pass + 27 timeouts at 300 s under load, all 27
pass with --timeout 2400; $S/unit-2.log, unit-3.log). loup check: 0 errors ($S/check-4.log).

- Catalog EXPLAINs ($S/catplans.sql: 13 plans incl. opr_sanity's pg_proc self-join, now a Merge Join
  675.06..2006.96 as upstream): byte-identical to a fresh reference ($S/catplans-2.out vs catplans-ref.out).
- gen_catalog_stats.py --compare ($S/compare-3.txt): pg_class figures of all 258 catalog relations identical;
  pg_statistic 394/396 identical, the 2 others are pg_ts_template's tmplinit/tmpllexize, whose values name
  dsnowball_init/dsnowball_lexize (initdb's snowball_create.sql, not in our catalog: printed as 12423/12424).
- Wire corpora: all 24 identical, indexes included ($S/wire-final/summary.txt; main: indexes 2 lines).
- diff_plan (corpus2, native runners built from main 6f29e94 and from 9a8a4f4): both 13,742/15,328
  identical, same failure list ($S/plancmp-{main,mine}.txt); the runner plans with its stats hook.
- regress_each (diff lines / peak RSS MB / s), main = main's binary copied:

  | test        | main (05:21 binary) | main (15:43 binary) | bin-1 (00c638c+f9b5430) | bin-2 (9a8a4f4) |
  |-------------|---------------------|---------------------|-------------------------|-----------------|
  | opr_sanity  | 2205 / 16G OOM      | (not rerun)         | 4372 / 777 / 30         | 2458 / 750 / 21 |
  | type_sanity | 32 / 10171 / 301    | (not rerun)         | 146 / 415 / 14          | 32 / 423 / 9    |
  | misc_sanity | 118 / 327           | 118 / 300 / 10      | 118 / 338 / 11          | 118 / 338 / 9   |
  | psql        | 1627 / 848          | 1511 / 812 / 25     | 1511 / 1270 / 44        | 1511 / 1270 / 31|
  | stats_ext   | 5793 / 566          | 6102 / 626 / 27     | 6102 / 639 / 30         | 6102 / 640 / 23 |
  | indexing    | 2594 / 601          | 2594 / 582 / 22     | 2577 / 583 / 20         | 2577 / 583 / 15 |

  ($S/regress-{main,main2,bin1,bin2}/). opr_sanity's 2458 lines on bin-2 are the whole file's real gaps
  (pg_description lacks initdb's "implementation of ... operator" rows: 789 functions; the unimplemented
  functions below); main's 2205 are mostly the part it never reached. psql's peak RSS is 1270 MB against
  812 MB on main (not looked into).

  opr_sanity on main dies at its 4th query (OOM), so its 2205 lines are mostly the missing rest of the file;
  bin-1 runs it to the end in 30 s / 777 MB. bin-1's extra type_sanity/opr_sanity lines were Memoize ("plan
  node type 365") and the tableoid bug, both fixed in 9a8a4f4.

## Left

- ANALYZE of catalogs still skips them (pg_statistic rows stay initdb's).
- Parameterized nested loops: catalog queries now get upstream's plans, and some of those have a parameterized
  NestLoop as an inner side, which create_nestloop_plan refuses (notYet; the native heap corruption of
  status/loup-asks/native-release-recursion-param-nestloop.md). regress indexing: 6 statements (its
  pg_class / pg_index / pg_inherits queries) now fail with "parameterized nested-loop join plans is not
  supported yet" where the old (wrong) plan ran.
- Pre-existing gaps the sanity tests now reach (opr_sanity no longer dies at query 4): pg_description's
  operator-implementation rows (initdb's setup_description), empty oidvector
  array_dims ([0:-1] upstream: our empty int2vector/oidvector have no dimension), domain_in / domain_recv in
  the cstring checks, unimplemented hashoidvector / PG_encoding_to_char / pg_convert / amvalidate, "datum is
  Word, not Array" (unnest of an oidvector).
- information_schema tables' statistics (not created yet).
- The btree growth model is approximate (no keys); heap placement ignores HOT-on-same-page and pruning.
