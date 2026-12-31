#!/usr/bin/env bash
# unfreed_types.sh BUILD_LOG: the enums whose texts the server never frees, and the function that caused each.
# BUILD_LOG is the output of `LOUP_LLVM_P2_DEBUG=@ tools/build.sh`. A text taken out of a `Datum` and given to a function
# that the compiler cannot follow (one that hands its parameter to machine code, or to a method that is overridden) makes
# the whole program stop freeing the texts and numbers in every Datum. Fails when a Datum is among them.
set -u
log=${1:?usage: unfreed_types.sh BUILD_LOG}
grep -E '^\[p3s\] `[^`]*` rejected in' "$log" | sort -u
if grep -qE '^\[p3s\] `(__qt[0-9]*_)?Datum` rejected in' "$log"; then
    echo "Datum: its texts are never freed" >&2
    exit 1
fi
# Lanes of values that rows and expressions pass through: when one of them is not among the lists whose elements are
# released, every text computed for a row stays (`grep 'FIELD rejected in' LOG` names the function that caused it).
elems=$(grep -E '^\[p2\] elem_fields=' "$log" | tail -1)
[ -n "$elems" ] || exit 0
missing=0
for f in ExprState.regref ExprState.crefs TupleTableSlot.refs StoredTuple.refs FunctionCallInfo.argref \
        ParamListInfo.refs ExprContext.ecxt_aggrefs ParamExecData.refs; do
    case "$elems" in
        *"$f:"*) ;;
        *) echo "$f: its elements are never freed" >&2; grep -m2 -E "$f\`? rejected in" "$log" | cut -c1-200 >&2
           missing=1 ;;
    esac
done
exit $missing
