# Wave 14l: temporal constraints (agent 14l)

Branch `worktree-agent-a117868cc24e64635`, based on the wave 14i merge (62f7484), with lead-integrate-14i
(37be847: main with 14j) and main (70e49f3) merged in.
Scratch: `$LOUP_PG_SCRATCH/wave14-temporal`.

## What works

- PRIMARY KEY / UNIQUE ... WITHOUT OVERLAPS on range and multirange columns (parse_utilcmd.c
  transformIndexConstraint):
  - the errors for a key that is not a range or multirange, a missing column, and fewer than two columns
  - USING INDEX on a non-unique index
  - NOT NULL on every key column
  - the index is GiST
  - a column's type is found through LIKE / INHERITS / ADD COLUMN / ALTER TYPE (`CreateStmtContext.relid`)
- The constraint keeps contype p/u with `conperiod = true` and `conexclop` set. The index has `indisunique` and
  `indisexclusion` set. The exclusion operators come from `GetOperatorFromCompareType`: COMPARE_EQ for the
  leading columns and COMPARE_OVERLAP for the last.
  - The lookup goes through GiST support function 12 (gist_translate_cmptype_common).
  - It raises indexcmds.c's errors with their details.
  - The code is in the new `source/backend/catalog/pg_constraint_period.loup`, which also has
    IndexAmTranslateCompareTypeFamily (btree / hash / gist) and FindFKPeriodOpers.
- Deparse: pg_get_constraintdef and pg_get_indexdef.
- \d output, LIKE INCLUDING ALL, REPLICA IDENTITY, ALTER TYPE rebuild.
- Partitioned tables: indexSpecFromCatalog / mapIndexSpec carry the flag. The partition-key check accepts
  exclusion operators that are the key's equality operator, and raises the indexcmds.c:1098 "non-equal operator"
  error otherwise.
- Executor (execIndexing.c):
  - empty-range / empty-multirange check (ExecWithoutOverlapsNotEmpty, 23514)
  - conflicts reported as exclusion-constraint violations
  - ON CONFLICT DO NOTHING with a WITHOUT OVERLAPS arbiter (`exclusionConflict`)
  - DO UPDATE rejected as upstream does
  - ALTER ADD on existing overlapping rows fails with "could not create exclusion constraint"
- Temporal FOREIGN KEY (..., PERIOD col) REFERENCES (..., PERIOD col):
  - tablecmds.c's PERIOD errors (10833 / 10861 / 10873 / 10887)
  - the unsupported ON UPDATE / ON DELETE actions (10946 / 10955: CASCADE, SET NULL, SET DEFAULT, RESTRICT)
  - the equality strategy from the opfamily's AM (11025)
  - incompatible-type errors
  - `pf/pp/ff` operators with overlaps for the PERIOD column
- RI (ri_triggers.c):
  - the PERIOD check query (`$n <@ range_agg(...)`; for a multirange key, range_agg of the multirange)
  - the NO ACTION query with `coalesce((fkperiod * $n) <@ (SELECT range_agg ...), false)`
  - FK-side "keys equal" uses contained-by for the period column
  - row-by-row validation for ALTER ADD
  - deferrable constraints (an error at COMMIT)
  - partitioned referencing and referenced tables
- Wire corpus `tests/compat/wire/temporal.cases`: 56 cases, identical to the 19.0 reference.
- Unit test `tests/unit/commands/temporal_sql_test.lpscr`.

FOR PORTION OF is not in 19.0, so it is out of scope.

## Measurements

These are diff lines from `tests/harness/regress_each.sh`.
- "Before" is wave 14i's final binary (30b0129), which this branch started from.
- "Build 1" is 2158209 + main, before lead-integrate-14i (main with 14j) was merged.
- "Final" is build 3 of 7f584eb: the final source, with lead-integrate-14i (37be847) and main (70e49f3) merged.
- Some changes outside without_overlaps come from the bases, not from this wave:
  - materialized views in create_index
  - CREATE TABLE AS in triggers
  - CREATE OPERATOR / operator classes (from 14j) in foreign_key, inherit and alter_table
- The constraints change does come from this wave: exclusion constraints with deferrable/ON CONFLICT arbiters now
  go through ExecCheckIndexConstraints.
- Cell format: diff lines / peak MB / seconds. Seconds were measured with a load average of 15-25 on 4 cores.

| test | before | build 1 | final |
|---|---|---|---|
| without_overlaps | 2151 | **0** / 1966 / 75 | **0** / 2461 / 46 |
| foreign_key | 585 | 585 / 2334 / 168 | 401 / 2810 / 113 |
| constraints | 168 | 160 / 2369 / 84 | 160 / 2766 / 57 |
| rangetypes | 33 | 33 / 1771 / 45 | 33 / 2298 / 30 |
| multirangetypes | 95 | 95 / 1660 / 32 | 95 / 2187 / 23 |
| gist | 0 | 0 / 3638 / 119 | 0 / 4165 / 75 |
| create_index | 316 | 107 / 2081 / 84 | 85 / 2550 / 52 |
| alter_table | 980 | 980 / 3615 / 277 | 956 / 3897 / 175 |
| triggers | 71 | 67 / 1770 / 87 | 67 / 2288 / 52 |
| inherit | 420 | 420 / 2620 / 121 | 401 / 2992 / 77 |

Comparison with "before", OIDs in messages ignored:
- Build 1 added no line to any no-regression diff.
- Final adds lines only where the merged CREATE OPERATOR support lets tests run further:
  - foreign_key: RI checks do not check EXECUTE on the operator's or cast's function, so the
    "permission denied for function regress_ri_int4eq / fkenum_to_int4" cases fail with an FK violation instead.
  - alter_table: "describing objects of catalog 2602" (pg_amop) in DROP cascades, and three empty lock-mode
    queries.
  - None of these lines involve temporal constraints.
- None of the remaining foreign_key / constraints / inherit / alter_table diff lines mention PERIOD or OVERLAPS.
- Every wire corpus (43 files, statistics.cases included) is identical against reference 19.0 with the final
  build.

## Verification (final tree 7f584eb, logs in `$LOUP_PG_SCRATCH/wave14-temporal`)

- `loup check`: exit 0 (check-7f584eb.log).
- Native build 3 of 7f584eb (build-3.log, bin-3/postgres).
- `JOBS=2 tools/test.sh`, including the error_locations and import_cycles lints (full3.log): 210 passed,
  0 failed, 53 timeouts. All 53 pass with `--timeout 2400` (rerun3.log).
- Wire corpora: 43 / 43 identical (wire-3/summary.txt).
- `dupfuncs.py`: no new names (dupfuncs-final3.txt).
- `gen_fmgrtab.py --check`: 0 (2109 implemented).

## What is left

- Nothing in without_overlaps.
- RI checks do not check EXECUTE permission on the operator's or cast's function (foreign_key's acl_op /
  acl_cast cases; not temporal, exposed now that CREATE OPERATOR works).
- The `FOR KEY SHARE` lock of upstream's RI check query is not in ours (our RI check queries never lock; this is
  unchanged from before the wave).
- RI_Initial_Check with PERIOD validates row by row instead of upstream's single anti-join; the results and errors
  are the same, only the speed differs.

## Shared files touched

- `source/backend/parser/parse_utilcmd.loup`
- `source/backend/commands/tablecmds_alter.loup` (one line: `cxt.relid`)
- `source/backend/catalog/index.loup` (`IndexSpec.withoutOverlaps`, contype p/u with conperiod)
- `source/backend/commands/indexcmds.loup`, `indexcmds_partition.loup`
- `source/backend/commands/tablecmds_fkey.loup`
- `source/backend/executor/execIndexing.loup`
- `source/backend/utils/adt/ri_triggers.loup`
- New: `source/backend/catalog/pg_constraint_period.loup`
- `tests/compat/wire/temporal.cases`, `tests/unit/commands/temporal_sql_test.lpscr`
