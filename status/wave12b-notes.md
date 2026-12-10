# Wave 12b notes: predtest, partial and expression indexes (branch worktree-agent-acd2731023b1f62c2)

Stopped at the lead's request (2026-12-09). Everything below is committed as WIP. It is **not built
natively, not unit-tested and not wire-checked**. Only `loup check` has been run on it.

## Implemented

- **predtest.c, ported in full** (`source/backend/optimizer/util/predtest.loup`):
  - `predicate_implied_by(cache, preds, clauses, weak)` and `predicate_refuted_by(...)`;
  - predicate_classify, including ScalarArrayOpExpr expansion up to 100 elements;
  - the implied and refuted recursion, and the simple-clause proofs;
  - extract_not_arg / extract_strong_not_arg and clause_is_strict_for;
  - operator_predicate_proof, using the btree strategy tables and evaluating the test expression;
  - the proof cache, keyed by catalog version, and used only when there are no uncommitted catalog changes.
  - The callers moved to the new API: createplan and like_support_test.
- **CREATE INDEX ... WHERE and indexes on expressions** (indexcmds, catalog/index):
  - transformIndexStmt and CheckPredicate;
  - ComputeIndexAttrs for expressions and COLLATE, including the immutability, collation and INCLUDE errors;
  - ASC/DESC/NULLS rejected for access methods that cannot order;
  - reloptions validation: the fillfactor bounds, and invalid int and invalid boolean values;
  - the checks for a hash index: unique, INCLUDE and multicolumn;
  - indexprs and indpred stored in pg_index;
  - expression-column pg_attribute rows, using opckeytype, and int4 for hash;
  - the dependencies (recordDependencyOnSingleRelExpr).
- **Index entries** (all new code):
  - `catalog/index_form.loup`: RelationGetIndexExpressions and RelationGetIndexPredicate (const-folded), IndexExprState, FormIndexDatum and IndexPredicateOK;
  - `access/heap/heapam_handler.loup`: heapam_index_build_range_scan, holding the visibility logic moved out of nbtsort. It skips rows the predicate rejects and computes the expression columns. btbuild uses it.
  - `execIndexing.loup`: ExecInsertIndexTuples checks the predicate and forms the expression values through a slot. indexedAttrs includes the columns the expressions and the predicate read.
  - `relcache_index.loup` no longer refuses indexes with indexprs.
  - nbtinsert BuildIndexValueDescription: expression columns are described through pg_get_indexdef_worker (as pg_get_indexdef_columns does), so the key detail reads e.g. `Key (lower(t))=(x)`.
- **Planner**:
  - plancat_index: indexprs and indpred are taken from the relation cache, with ChangeVarNodes to the relation's varno. The index tlist includes the expressions.
  - plancat: estimate_index_rel_size, the table-style size of a partial index (capped at rel->tuples), and get_relation_constraints.
  - indxpath:
    - check_index_predicates (called from set_rel_size, as set_plain_rel_size does), with predOK and indrestrictinfo, and find_childrel_parents;
    - build_paths_for_OR useful_predicate;
    - choose_bitmap_and's redundant-predicate test;
    - match_index_to_operand for expression columns.
  - createplan: fix_indexqual_operand for expressions (with the upstream elog lines 5208/5218/5235/5242). create_bitmap_subplan adds the predicate clauses.
  - selfuncs_index: add_predicate_to_index_quals.
  - allpaths: the full relation_excluded_by_constraints (constraint_exclusion on/partition/off, self-refuting quals, CHECK and NOT NULL constraint refutation).

## Verified

- `loup check` is clean for these files:
  - predtest, createplan, nbtsort, indexcmds, index, index_form, heapam_handler;
  - execIndexing, plancat, indxpath, selfuncs_index, allpaths, nbtinsert.
- No import cycles (`python3 -I tools/lint/import_cycles.py`).
- The regress baseline, measured with main's binary (test_setup plus the one test), is in
  `$LOUP_PG_SCRATCH/wave12-predtest-indexes/regress-before/summary.txt`:

  | test | diff lines |
  | --- | --- |
  | create_index | 1830 |
  | hash_index | 74 |
  | predicate | 104 |
  | truncate | 595 |
  | indexing | 2384 |
  | foreign_key | 3031 |
  | alter_table | 2538 |

## Unverified

- The native build.
- The unit suite, and the new `tests/unit/tcop/partial_indexes_test.lpscr`. Its expected strings are written from upstream behaviour and have not been compared with the reference.
- The new wire cases at the end of `tests/compat/wire/indexes.cases`.
- The regress "after" numbers.

## Next steps

1. Native build. Run `tools/build.sh` directly: it takes the lock itself. **Do not** wrap `loup build` in an outer flock. `tools/bin/loup` takes the same lock, and my `chk_build.sh` deadlocked on itself that way for about 2 hours.
2. Run `JOBS=2 flock $LOUP_PG_SCRATCH/native-build.lock tools/test.sh` and fix failures, starting with partial_indexes_test.
3. Run `DIFF_PSQL_LOUPPORT=552xx DIFF_PSQL_WORK=$LOUP_PG_SCRATCH/wave12-predtest-indexes/diff flock ... tests/harness/diff_psql.sh tests/compat/wire/indexes.cases`, then the other affected corpora (planner, explain, constraints, foreign-keys).
   - Fix the expected values in the unit test against the reference.
   - Remaining known gaps: the hash cases, and pg_class_oid_index `relpages > 0`. Catalog indexes keep relpages 0 by design (catboot "relpages is physical and not replicated"). Changing that moves catalog plan costs through plancat_index's relpages fallback, so it needs care.
4. Measure regress "after": `scripts/regress_lines.sh build/postgres after 552xx create_index hash_index predicate truncate indexing foreign_key alter_table`, under the lock.
5. Still to do:
   - ANALYZE statistics for expression index columns (examine_variable / examine_indexcol_variable already read the index's pg_statistic, but ANALYZE does not write them yet);
   - the hash AM (hash.c, hashpage, hashinsert, hashovfl, hashsearch, hashutil, hashsort; about 4-5k C lines). The dispatch points are index.loup (build), execIndexing (insert), indexam.loup (beginscan), vacuumlazy (bulkdelete) and plancat_index (AM flags), and relcache_index still refuses relam != btree;
   - performance: RelationGetIndexExpressions/Predicate re-parse on every call, so cache them per index if it shows up.
6. TRUNCATE: done by a fork on branch `worktree-agent-a844533ea9db50b8e`, commit fb0395b (WIP).
   - Files:
     - new `commands/tablecmds_truncate.loup`;
     - `tcop/utility.loup` (dispatch);
     - `sequence.loup` (ResetSequence);
     - `trigger_exec.loup` (BS/AS TRUNCATE triggers);
     - `storage.loup` (RelationStorageCreatedAt);
     - `tests/unit/tcop/truncate_test.lpscr` and `tests/compat/wire/truncate.cases` (both new).
   - What it covers:
     - ONLY and inheritance;
     - the check errors, with upstream LOCATION lines;
     - RESTRICT (heap.c:4138 error) and CASCADE (its NOTICE);
     - a new relfilenode for the table, its TOAST table and its indexes (rollback-safe), and in-place truncation for storage created in the same subtransaction;
     - RESTART IDENTITY;
     - statement-level TRUNCATE triggers.
   - Verified: native build OK in that worktree, truncate_test 5/5, and truncate.cases identical except 3 lines. Two were dropped as unrelated gaps (pg_relation_size, information_schema). One is a real gap: after `TRUNCATE wtr_f*` on an inheritance tree, `SELECT count(*) FROM wtr_f` hits "parallel bitmap heap scans is not supported yet". The likely cause is the estimate from relpages 0 / reltuples -1. The repro is `$LOUP_PG_SCRATCH/wave12-truncate/q1.sql`.
   - Unverified: full unit suite, regress truncate (baseline 595), leakcheck.
   - To merge: fb0395b into this branch. The only overlap is utility.loup, a small conflict. The fork calls `index_build(cache, heapoid, indexoid)`, so check that signature still matches here.
