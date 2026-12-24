# Front end: a class constructor call resolves to an unrelated built-in function (`isNan`, `_host_mlog`)

Found on Loup Lite 1.36.1 (`loup check` and `loup test`, front end / type checker), 2026-12-16, when integrating
wave 14h (branch lead-integrate-14h, 228d216 = main 91d02d6 + wave 14h). Not filed.

## Cause found (2026-12-24)

loup#2607, fixed on loup's `main` (259c64c878, then acab12e60b for loup#2622), in no release up to 1.36.1: the ids of a
program's nodes start at 5,000,000 and each embedded standard-library module's at 6,000,000, 7,000,000, ... A program
with more than about 3 million nodes runs into the ids of the first standard-library module it imports, and names then
resolve to whatever has the same id there. It depends on the module graph because the loading order decides which
declaration gets the clashing id. The whole server crossed the line in the native lane too: the build of 753c742 stopped
with `type 'int' has no method 'ofMillis'` on `Duration.ofMillis(...)` while `loup check` was clean. With both commits
applied to 1.36.1's loup-llvm the names resolve.

## Symptom

`loup check tests/unit/tcop/extended_test.lpscr` (and `loup test --strict tests/unit/tcop/extended_test.lpscr`)
fails before running anything. Every call of the constructor of class `ScanKey`
(source/backend/access/common/scankey.loup) is type-checked as a call of a built-in function of the toolchain:

```
# loup check (the callee is _host_mlog from share/loup/libos/libos_core.loup)
error[E0001]: function '_host_mlog' expects 1 argument(s), but 0 provided
   --> source/backend/executor/execIndexKeys.loup:163:13          (var k = ScanKey();)
error[E0001]: type 'float' has no method 'attno'
   --> source/backend/executor/execIndexKeys.loup:164:5
error[E0001]: return type 'float' is not assignable to expected return type 'ScanKey'
error[E0001]: argument 1 of 'addKey': expected 'ScanKey', found 'float'
   --> ... nbtutils.loup:215:22 (return ScanBound(ScanKey());) and the other ScanKey() calls

# loup test (interpreter lane: the callee is core.math's isNan)
execIndexKeys.loup:163:13: error[E0001]: function 'isNan' expects 1 argument(s), but 0 provided
execIndexKeys.loup:164:5: error[E0001]: type 'bool' has no method 'attno'
```

The type `ScanKey` itself is fine (parameters and fields typed `ScanKey` check, and the errors say "expected
'ScanKey'"); only the constructor call is bound to the wrong function. The result is deterministic: the same
callee on every run of the same lane (three `loup check` runs, two `loup test` runs).

It depends on the whole module graph, not on the code at the call:
- The same tree checks clean from other entry points: `loup check` of the server (main.lphc), and
  tests/unit/tcop/sqlfunc_test.lpscr, whose imports are exactly the same as extended_test's (only the test
  bodies differ). extended_test checks clean on main 91d02d6, on the 14g integration 9d4f1a4 and on wave 14h's own
  branch 859f39f; it fails only on their merge. It checks clean again on lead-integrate-14i 62f7484 (14h + wave
  14i, which adds modules and changes execIndexKeys.loup) with scankey.loup unchanged.
- Adding `from backend.access.common.scankey import (ScanKey);` as the test's second import (so that scankey and
  its imports are loaded earlier) makes it check clean.

## What the trigger looks like

`ScanKey`'s constructor takes a module function, declared after the class, as a value:

```
pub class ScanKey {
    ...
    pub func constructor() {
        let none = FunctionCallInfo(FmgrInfo(noScanFunction, 0, 2, true, false, ""), 2, 0, None, None);
        ...
    }
}

## The function of a key not set up yet.
func noScanFunction(edits fc: FunctionCallInfo): int { return 0; }
```

Experiments, each one a full `loup check` of extended_test (about 80 minutes under this machine's load):

| Change | Result |
|---|---|
| none (228d216) | fails: ScanKey() -> `_host_mlog` |
| same, with `LOUP_VAL_QUARANTINE=1` | fails the same way |
| class renamed `ScanKeyData` everywhere | fails the same way (`_host_mlog`): not the name |
| factory `pub func newScanKey(): ScanKey { return ScanKey(); }` after the class in scankey.loup, used by the callers | fails, now at the `ScanKey()` inside scankey.loup: the class's own module gets the wrong callee too |
| `noScanFunction` moved above the class (nothing else changed) | **checks clean** |
| test only: scankey imported second in extended_test | **checks clean** |

A scan of source/ (lead-integrate-14i) finds ScanKey to be the only class whose body names a later-declared
module function as a value (calling a later-declared function is common and harmless), and it is the only class
that breaks. So the forward reference to a function used as a value inside a class body seems to
be what lets the constructor's binding be taken from a different symbol slot, and the
module graph (load order, number of symbols) decides which built-in ends up in that slot. That is a guess from
outside: we have no front-end source.

## Minimal program

Not reproduced standalone: a three-module package with the same shape (a class whose constructor passes a
later-declared function to another class's constructor, called from a second module and from an .lpscr) checks
and runs clean. The bug needs the large graph. Exact steps on this repository:

```
git checkout 228d216          # lead-integrate-14h
. tools/env.sh
loup check tests/unit/tcop/extended_test.lpscr        # ~80 min under load: errors above
# then move `func noScanFunction` above `pub class ScanKey` in source/backend/access/common/scankey.loup
loup check tests/unit/tcop/extended_test.lpscr        # exit 0
```

Logs: `$LOUP_PG_SCRATCH/scankey-bug/chk-*.log` (chk-ext-base, chk-ext-quarantine, chk-v1 = factory,
chk-v2 = rename, chk-p3 = test import, chk-p4 = moved function).

## Expected vs actual

Expected: `ScanKey()` is the class's constructor wherever it is called, whatever the module graph is.
Actual: in one module graph, the call is bound to `isNan` (interpreter lane) / `_host_mlog` (check), functions
that no module of the program imports by those names.

## Asks

- Bind a class's constructor so that it does not depend on where later-declared functions of its module are
  resolved, or on the size and order of the module graph.
- If a binding ever lands on a symbol of another module, report an internal error rather than type-checking
  against it: a wrong callee with a matching signature would compile silently.

## What we did instead

`noScanFunction` is declared before `class ScanKey` (scankey.loup, with a comment pointing here). Rule: in a
class body, take as a value only module functions declared above the class.

## Second case (wave 14j): no forward function value; core.math symbols cross-wired both ways

Branch worktree-agent-af6bcd0974c000ae1 at c6229c7 (main 9078e93, which has the ScanKey fix, plus wave 14j's
statistics modules; main itself is not affected). Four unit tests fail under `loup test --strict`, all on the
constructors of tsrank.loup's cover-density classes:

```
error_sequence_test
source/backend/utils/adt/tsrank.loup:489:15: error[E0001]: function '_host_mround' expects 1 argument(s), but 0 provided
                                                           (var doc = DocRep();)
source/backend/utils/adt/tsrank.loup:504:13: error[E0001]: type 'float' has no method 'pos'
srf_test
source/backend/utils/adt/tsrank.loup:566:23: error[E0001]: argument 1 of 'isInfinite': expected 'float', found 'int'
                                                           (var qr = QueryRep(q.size());)
source/backend/utils/adt/tsrank.loup:572:33: error[E0001]: argument 3 of 'Cover': expected 'QueryRep', found 'bool'
triggers_test
source/backend/utils/adt/tsrank.loup:566:14: error[E0001]: function 'minInt' expects 2 argument(s), but 1 provided
schema_types_test (at run time, inside a query)
internal error: _host_msqrt expects a numeric argument
```

`class DocRep` has an empty constructor and three list fields; `QueryRep(size)` extends an imported class;
neither body names a function as a value. A scan of all of source/ (every class body, string literals stripped)
finds no class body that names a module function declared below it: the first case's trigger is absent. Every
wrong callee, here and in the first case (`isNan`, `_host_mlog`), is a core.math / libOS math built-in.
`loup check` of error_sequence_test is clean; the native server (main.lphc) checks, builds and runs correctly.

Moving tsrank's three classes above its functions made those four tests pass, but then indexes_test (clean
before) failed the other way round: a core.math call in port/libm_fp.loup was bound to a tsrank function.

```
source/port/libm_fp.loup:346:13: error[E0001]: function 'calc_rank_and' expects 3 argument(s), but 1 provided
                                               (var r = cm_sqrt(x);   with  from core.math import (sqrt as cm_sqrt);)
source/port/libm_fp.loup:359:13: error[E0001]: cannot assign 'float' to 'float32'
```

So the front end confuses symbols of a user module with core.math's in some module graphs, in both directions,
and moving declarations only changes which module is hit.

| Tree / change | Result |
|---|---|
| main 9078e93, `loup check` of error_sequence_test | clean |
| wave 14j before the 14h merge, `loup test` | passed |
| c6229c7, `loup test --strict` (full suite + reruns) | the 4 tests above fail; every other test passes |
| c6229c7, `loup check` of error_sequence_test | clean (only the interpreter lane mis-binds here) |
| renaming a method `sortRows` of a 14j class (tsrank has a top-level `sortRows`) | fails the same way |
| the three classes made `pub` | fails the same way |
| the three classes moved above tsrank's functions | the 4 pass; indexes_test fails (libm_fp `cm_sqrt` -> `calc_rank_and`) |
| the test imports tsrank second, source unchanged | error_sequence_test and schema_types_test pass (srf, triggers: see wave 14j notes) |

Workaround: the four tests import tsrank second (`from backend.utils.adt.tsrank import (calc_rank_cd);`, with a
comment pointing here); source/ is unchanged, so no other test's module graph moves. Logs:
`$LOUP_PG_SCRATCH/wave14-stats/` rerun-final4.log, chk-errseq-{main,mine,exp1}.log, ut-errseq-exp1.log,
ut-schematypes-exp1.log, ut-rename.log, ut-treeA2.log (moved), ut-treeB.log (pub), ut-final8a.log (moved, in the
tree: indexes_test), ut-final9*.log (final).

The cd829c7 rule (functions used as values declared above the class) removes one trigger, not the cause. Ask:
keep core.math's symbols apart from user modules' whatever the module graph's size and order; and fail with an
internal error rather than type-check against a symbol of another module.

## Another case (wave 14n, 2026-12-19)

On wave 14n's branch (main 6949121 + the privileges wave: constfold.loup now imports aclchk_check, among other
new edges) tests/unit/executor/lockrows_test.lpscr and tests/unit/tcop/inherits_test.lpscr fail to compile under
`loup test`: every `GBox(...)` constructor call in source/backend/access/gist/gistproc.loup is bound to
`_host_matan2` (lockrows) or `acos` (inherits). Deterministic over two runs. Importing
`backend.access.gist.gistproc` (GBox) second in both tests makes them pass.
