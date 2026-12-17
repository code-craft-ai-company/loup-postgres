# Wave 14l: temporal constraints (agent 14l)

Branch `worktree-agent-a117868cc24e64635`, based on the wave 14i merge (62f7484) with main merged in.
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
- "Before" is wave 14i's final binary (30b0129).
- "After" is build 1 of this branch (2158209 + main). Build 1 does not include e3f6a8c, which only fixes two
  error LOCATION constants.
- Some changes outside without_overlaps come from the 62f7484 base, not from this wave: materialized views in
  create_index, CREATE TABLE AS in triggers.
- The constraints change does come from this wave: exclusion constraints with deferrable/ON CONFLICT arbiters now
  go through ExecCheckIndexConstraints.
- Cell format: diff lines / peak MB / seconds. Seconds were measured with a load average of 15-25 on 4 cores.

| test | before | after |
|---|---|---|
| without_overlaps | 2151 | **0** / 1966 / 75 |
| foreign_key | 585 | 585 / 2334 / 168 |
| constraints | 168 | 160 / 2369 / 84 |
| rangetypes | 33 | 33 / 1771 / 45 |
| multirangetypes | 95 | 95 / 1660 / 32 |
| gist | 0 | 0 / 3638 / 119 |
| create_index | 316 | 107 / 2081 / 84 |
| alter_table | 980 | 980 / 3615 / 277 |
| triggers | 71 | 67 / 1770 / 87 |
| inherit | 420 | 420 / 2620 / 121 |

- No line was added to any no-regression diff. The only differing lines are OIDs in messages ("cache lookup failed
  for relation 16758" vs "16769"; "constant of type N"), which are the same failures as before.
- None of the remaining foreign_key / constraints / inherit / alter_table diff lines mention PERIOD or OVERLAPS.
- Every wire corpus (42 files) is identical against reference 19.0.

## What is left

- Nothing in without_overlaps.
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
