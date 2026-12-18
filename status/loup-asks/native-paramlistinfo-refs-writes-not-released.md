# In-place writes of `ParamListInfo.refs` stop releasing the replaced element after unrelated code is added (Loup 1.36.1, libOS lane)

No minimal repro yet: this note records the evidence so far (wave 14k, December 2026).

## What happens

On main (70e49f3), loup-llvm lowers every in-place write of the `refs: list[Datum]` field of
`ParamListInfo` (`source/backend/executor/execnodes.loup`), such as `p.refs[dno] = noRef()` in PL/pgSQL's
`exec_stmt_fori`, `PLExecState.assignValue`, `refreshParams` and `storeArguments`, with a call to
`__loup_p2_list_old(list, index)`: it fetches the old element and releases it after the store. Wave 14k's
branch (main plus SQL cursors, 9647eda) has the same functions unchanged, but loup-llvm leaves out
`__loup_p2_list_old` at all of those sites: there are 29 calls in main's IR and 13 in the branch's. The 16 that are gone are all
`ParamListInfo.refs` writes:

    exec_stmt_case, exec_stmt_fori, fulfillTriggerPromises, PLExecState__assignValue, __castValue,
    __recSetNull, __recToParam (2), __refreshParams (2), __rowToParam, __setFound, resetCursorVar,
    runSqlFunctionAtSite, setCursorName, storeArguments

The writes to the same-named field of `ParamExecData` (`ParamExecData__set`) and to the aggregate and window
states still release the old element. So natively each PL/pgSQL assignment and each FOR-loop step leaks the
replaced Datum (~40 bytes). Measured with
`$LOUP_PG_SCRATCH/wave14-cursors/fetchleak.sh <bin> 3 3000` and PHASES=lpa / lpb / plint
(`FOR i IN 1..5000 LOOP NULL | s := 1 | s := s + i`, 100,000 iterations a pass):

| | lpa | lpb | plint |
| --- | ---: | ---: | ---: |
| main (+14i) | 1.4 MB | 1.4 MB | 1.4 MB |
| branch | 5.4 MB | 9.3 MB | 9.4 MB |

## What was tried

The branch's only new reads of `ParamListInfo.refs` elements were `c.add(p.ptype[i], p.values[i], p.refs[i],
p.isnull[i])` (portalcmds `copyCursorParams`) and `match prm.refs[i] { Datum.Text(t) => { return t; } ... }`
(nodeTidscan `cursorParam`). Rewriting both as typed `let`s (d131059), then as pushes onto a local list (the
shape main uses, 0ca5f88), changed nothing: still 13 calls. Both rewrites are reverted. Small programs with
a `list[enum]` field written in place and read in each of these shapes (bound to a `let`, passed to a method, matched
with the payload returned, passed to a plain function, pushed, read through an Option-matched binding or a
field of a field) all keep `__loup_p2_list_old`
(`$LOUP_PG_SCRATCH/wave14-cursors/repro-listold/`: gen.py and run.sh, about 30 s a shape).

## How to look

The build deletes the `.ll`. `$LOUP_PG_SCRATCH/wave14-cursors/irbuild.sh <tree> <name>` copies it while
loup-llbe runs. Then:

    grep -c "call i64 @__loup_p2_list_old" ir-<name>.ll
    awk '/^define/ {fn=$0; sub(/\(.*/,"",fn); sub(/.*@/,"",fn)} /__loup_p2_list_old/ {print fn}' ir-<name>.ll

The two IRs are kept as `$LOUP_PG_SCRATCH/wave14-cursors/ir-main.ll` and `ir-mine.ll`.
