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

## Measurements

(see below, filled as runs finish)

## Left

- VACUUM / ANALYZE of catalogs still skip them (sanity_check's database-wide VACUUM updates upstream's
  catalog relpages/reltuples/relallvisible; maintain_every's ANALYZE their statistics).
- information_schema tables' statistics (not created yet).
- The btree growth model is approximate (no keys); heap placement ignores HOT-on-same-page and pruning.
