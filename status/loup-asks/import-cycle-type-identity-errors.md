# `loup check` reports "expected 'Datum', found 'Datum'" in unrelated modules after adding an import

Found on Loup 1.36.1 (`loup check`, interpreter lane), 2026-12-06.

## Symptom

Adding one import line to a module that sits low in the planner's import graph makes `loup check` of
`source/backend/optimizer/plan/planner.loup` fail in modules that were not touched, with messages that name the
same type on both sides:

```
error[E0001]: argument 1 of 'refImage': expected 'Datum', found 'Datum'
   --> source/backend/access/common/heaptuple.loup:425:32
error[E0001]: argument 1 of 'RefLane.Lane': expected 'list[Datum]', found 'list[Datum]'
   --> source/backend/access/common/heaptuple.loup:663:47
error[E0001]: Non-exhaustive match: missing variants Word, Bytes, Array, Numeric, Interval, TimeTz
  --> source/backend/catalog/catstore.loup:49:1
error[E0113]: variant `Null` not found in enum `Datum`
  --> source/backend/catalog/catstore.loup:50:5
```

## In-tree repro

In `source/backend/optimizer/plan/analyzejoins_unique.loup` (which `plan/grouping.loup` reaches through
joinpath and uniquepaths), add either

```
from backend.optimizer.plan.grouping import (equality_ops_are_compatible);
```

or

```
from backend.parser.parse_agg import (expand_grouping_sets);
```

and run `LOUPPATH=source loup check source/backend/optimizer/plan/planner.loup`. Removing the line makes the
check pass again. The import presumably closes a module cycle, and the cycle seems to load `catstore.loup` twice,
so that its `Datum` exists as two distinct types.

## Asks

- Report an import cycle as such, naming the modules in it, instead of the type-identity errors it causes downstream.
- Or, if cycles are meant to be supported, do not instantiate a module twice.

## Workaround

Keep the import graph acyclic. analyzejoins_unique has its own `distinct_eqops_compatible` (the body of
lsyscache's equality_ops_are_compatible), and it gives up with notYet on the one grouping-sets case that needs
expand_grouping_sets.
