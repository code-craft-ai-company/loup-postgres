# Wave 12b notes: predtest, partial and expression indexes, TRUNCATE, hash AM (branch worktree-agent-acd2731023b1f62c2)

## Merge-ready points

- **84b42a6** (latest, verified 2026-12-10): 7f676a7 plus ANALYZE expression statistics and the hash AM; see
  "After the merge-ready point" for its verification. Merge this one unless a smaller step is wanted.
- **7f676a7** (verified 2026-12-10): the wave 12b work, the TRUNCATE fork and the verification fixes.

## Commit 7f676a7

7f676a7 = main (merged at cca17c0) + the wave 12b work + the TRUNCATE fork (fb0395b, merged at 4e85a7a) + the
fixes the verification needed. It is the commit to merge. The commits after it are later increments; see
"After the merge-ready point".

Verified on an export of exactly 7f676a7 (`$LOUP_PG_SCRATCH/wave12-predtest-indexes/mr-7f676a7`, git archive):

- Native build OK (`logs/build-mr.log`).
- Unit suite: the full run (`logs/unit2.log`) had 197 passed, 1 failed (partial_indexes_test: missing
  `setup()`, fixed in 7f676a7) and 25 TIMEOUT at 300 s from machine load. The 25 timed-out files rerun with
  `--timeout 1500`: 25/25 pass (`logs/unit3.log`). partial_indexes_test 5/5 (`logs/unit-mr-partial.log`).
  truncate_test and partial_indexes_test expectations were checked against the reference server.
- `error_locations.py --check` and `import_cycles.py` clean (`logs/mr-lint.log`).
- Wire corpora (all 23, `wire-mr/summary.txt`): identical to the reference except indexes (8 lines: the hash
  CREATE INDEX case, pg_class_oid_index relpages > 0, and a partial index's reltuples after ANALYZE).
  main's binary: identical except indexes (233 lines) and truncate (361 lines).
- The TRUNCATE gap (`$LOUP_PG_SCRATCH/wave12-truncate/q1.sql`, "parallel bitmap heap scans is not supported
  yet" after TRUNCATE of an inheritance tree) is fixed: output byte-identical to the reference
  (`ref/q1.mr.out`). Cause: create_partial_bitmap_paths built a partial bitmap path for an inheritance child
  (compute_parallel_worker gives children at least one worker), which our executor cannot run. It now returns
  early for such children below min_parallel_table_scan_size, as the seqscan stub in set_rel_pathlist does.
  main has the same bug.
- Regress (test_setup + the test alone, `regress-before/` = main, `regress-mr/` = 7f676a7), diff lines:

  | test | main | 7f676a7 |
  | --- | --- | --- |
  | create_index | 1830 | 1453 |
  | hash_index | 74 | 48 |
  | predicate | 104 | 104 |
  | truncate | 595 | 226 |
  | indexing | 2384 | 2560 |
  | foreign_key | 3031 | 3021 |
  | alter_table | 2538 | 2491 |

  indexing grows: partial and expression indexes are now created, so the later partitioned-index steps
  (ALTER INDEX ATTACH PARTITION etc., not implemented) diverge on more rows. predicate stays at 104 here; the
  next increment fixes its NullTest cases.

Fixes made during verification (in 7f676a7): error_locations lint (index.c line passed per call site),
partial_indexes_test setup and its Index Only Scan expectation, `deduplicate_items = maybe` (defGetString on
a TypeName), the hash refusal message ("index access method "hash"" instead of "405"), the TRUNCATE plan
fix above.

## After the merge-ready point: ANALYZE expression statistics and the hash access method (one commit)

Verified on a snapshot identical to the commit's source (`wt-hash`):
- Native build OK (`logs/build-hash.log`).
- Unit suite: 224/224 (`logs/unit-hash-full.log`), lints clean.
- Wire: all 23 corpora identical to the reference except indexes, 2 lines (pg_class_oid_index relpages, open
  item below). The new indexes.cases lines (expression statistics, NullTest folding, hash build / splits /
  VACUUM / scans / costs / EXPLAIN ANALYZE / scan order / refusals) are identical.
- A 20 000-row hash scenario (`ref/hash.sql`: splits, overflow pages, VACUUM, sorted and unsorted builds,
  cross-type keys, `= ANY` bitmap scans, duplicate-key scan order) matches the reference except the
  `pg_relation_size` calls (not implemented on this server).
- Regress (`regress-hash/`): create_index 1393, hash_index 18, predicate 84, truncate 226, indexing 2594,
  foreign_key 3021, alter_table 2491. hash_index's remaining lines are DECLARE CURSOR, REINDEX and CHECKPOINT
  (not implemented). indexing rises by 34 because idxpart1's hash index is now created; that test is
  dominated by partitioned tables, which are not implemented.

ANALYZE (analyze.loup): compute_index_stats, examine_attribute for index expressions (expression type,
typmod, collation), the per-index pg_statistic rows, partial indexes' tupleFract (index reltuples =
ceil(fract * totalrows)). plancat_index folds the index expressions and predicate again with the query's root
so NullTests of NOT NULL columns reduce. Our pg_stats view needs row_security_active (not implemented), so
the wire cases read pg_statistic.

Hash AM: new `source/backend/access/hash/`: hashutil (page and metapage layout as upstream, bucket and
splitpoint arithmetic, HashRel), hashovfl (overflow pages, bitmap pages, squeeze), hashpage (_hash_init,
_hash_expandtable, _hash_splitbucket, hashbucketcleanup), hashinsert, hashsearch (HashScanDesc, xs_recheck),
hash (build with the sorted path, insert, beginscan, bulkdelete). A split runs to its end and the old bucket
is cleaned at once (one backend per index), so _hash_finish_split is not needed. Dispatch: relcache_index
(relam, hash proc), index.loup, indexam, execIndexing, vacuumlazy, plancat_index (AM flags, no canreturn,
tree_height -1), execIndexKeys (no btree comparator for hash keys), executor recheck of indexqualorig /
bitmapqualorig (nodeIndexscan, nodeBitmapHeapscan), session settings for the sort threshold (simple_query).
The DefineIndex refusal is gone. Not done: LH_PAGE_HAS_DEAD_TUPLES / _hash_vacuum_one_page (no
kill_prior_tuple here); "Index Searches" of a hash bitmap scan with an array key counts 1 (upstream: one per
element).

## Open items

- pg_class_oid_index relpages: catalog indexes keep relpages 0 by design (catboot); changing it moves catalog
  plan costs through plancat_index's relpages fallback.
- pg_relation_size is not implemented in the unit-test environment (wire truncate cases dropped it too).
- indexing regress: partitioned indexes (ATTACH PARTITION and friends).
- performance: RelationGetIndexExpressions/Predicate re-parse on every call.
- Loup: `loup check` accepted `Datum.Int(...)` on fmgr's Datum (no Int variant) in hash.loup; it failed only
  at run time. Already known: status/loup-asks/check-accepts-missing-enum-variant.md.
