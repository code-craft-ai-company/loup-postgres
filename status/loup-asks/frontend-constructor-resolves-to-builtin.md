# Front end: a class constructor call resolves to an unrelated built-in function (`isNan`, `_host_mlog`)

Found on Loup Lite 1.36.1 (`loup check` and `loup test`, front end / type checker), 2026-12-16, when integrating
wave 14h (branch lead-integrate-14h, 228d216 = main 91d02d6 + wave 14h). Not filed.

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
