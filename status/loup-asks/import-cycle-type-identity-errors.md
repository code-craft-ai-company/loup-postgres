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

## Second in-tree case (wave 14d, 2026-12-13, Loup 1.36.1)

A module that imports only `backend.commands.define` (or `backend.parser.parse_type`) together with
`backend.utils.adt.varlena` gives about 249 errors like these when checked on its own
(`LOUPPATH=source loup check that.loup`), all of them in modules nobody touched (heaptuple, printtup, scankey, ...):

```
@mode(host.dual)
from backend.commands.define import (defGetString);
from backend.utils.adt.varlena import (textBytes);
pub func f(): int { return 0; }
```

```
heaptuple.loup:249:19: error: the variant pattern `Datum.Array` names `Datum`, but the scrutinee is a 'Datum'
printtup.loup:51:22: error: E_BOUND_METHOD_VALUE: the method 'natts' of 'TupleDesc' is named without a call ...
printtup.loup:151:41: error: argument 1 of 'SendRowDescriptionMessage': expected 'TupleDesc', found 'TupleDesc'
```

Either import alone checks clean. The full check (`loup check`, entry main.lphc) failed the same way once the text
search dictionaries, which the fmgr adapters reach, imported commands.define. Workaround in 14d: they do not;
ts_utils has its own `tsDefGetString` / `tsDefGetBoolean` (the bodies of define.c's).

## Third in-tree case (wave 14i, 2026-12-15, Loup 1.36.1)

`utils/adt/amutils.loup` (pg_index_has_property and friends, which the fmgr adapters in `fmgrtab_reg.loup`
import) imported `get_opfamily_proc` from `backend.executor.execCompare`, which imports `backend.utils.fmgr.fmgr`.
`LOUPPATH=source loup check source/backend/access/common/heaptuple.loup` then gave about 495 errors of the same
kind (heaptuple, printtup, catstore, catphys, strtod's `Scanned`), and the whole-program check failed the same way.
With every other change of the branch reverted, fmgrtab_reg + amutils + amapi alone reproduced it; replacing the
one import with a local copy of the function made the check clean. Workaround: amutils has its own
`amutilsOpfamilyProc`. Rule of thumb so far: a module the fmgr adapter tables import must not import, directly or
through others, a module that imports `utils.fmgr.fmgr` (the SP-GiST box opclasses live in `geo_spgist_ops.loup`
for that reason; `spg_poly_quad_compress`, an fmgr built-in, stays in `geo_spgist.loup`).
