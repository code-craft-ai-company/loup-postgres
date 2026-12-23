# Native: a local changes value though no assignment to it runs (`if (x == 0 and y != 0) { x = f(); }`)

Found 2026-12-07 on Loup Lite 1.36.1, `loup build --runtime libos`. Interpreted (`loup run` / `loup test`)
is correct.

## Cause and fix (2026-12-23)

`loup-llbe`, not loup-llvm: the generated LLVM text is right. The pass is the join threading of the `exe:` path at -O1
(`loup_llbe/cfgopt.loup`, `jthread_join_func`, loup#1200 (2r)). A join `%p = phi; %c = icmp eq %p, K; br` may be
bypassed when `%p` is used only in the join and its two successors. The pass counted a use inside a successor's phi as a
use in that successor, but a phi reads its value at the end of the block the edge comes from. For
`if (res and x) { res = f(); }` the last block's phi reads `%p` on the edge from the test of `x` too; once an edge goes
around the join that use has no definition on its path, and the cleanups replace it by the value of an edge that is
left. The fix rules out a join whose phi is read by another phi on an edge from any block but the join.

loup's main has the fix since 1.36.1 (5f791570d4 "join threading counts a phi operand at its incoming block", and
f9cfce4c05 for a second case, a join whose other successor reads its phi), so a release after 1.36.1 will have both.
`LOUP_LLBE_NO_JOIN_THREAD=1` turns the pass off in 1.36.1; `tools/env.sh` sets it: drop that line with the next
toolchain. Found on the fourth case,
`have_relevant_joinclause` (optimizer/path/joinrels.loup), which made GEQO try joins that upstream refuses. The nested
ifs and helpers of the other three cases can stay as they are.

## Symptom

`lookupTypeCacheOperators` (source/backend/parser/parse_oper.loup) for a type with no default btree or hash
opclass (json 114, point 600) returns `eq_opr` = a large garbage value (24164313, 159181624, 28025440 ...,
different per build, looks like a heap address) instead of 0. Server-visible: `ANALYZE` on a json/point column
fails "cache lookup failed for function 0", and `SELECT DISTINCT` on them says "could not implement DISTINCT"
instead of "could not identify an equality operator".

The relevant code (both opfamilies are 0, so neither branch runs):

```
var eq_opr = InvalidOid;              # imported const, 0
if (btree_opf != InvalidOid) {
    eq_opr = get_opfamily_member(cache, btree_opf, ...);
}
if (eq_opr == InvalidOid and hash_opf != InvalidOid) {
    eq_opr = get_opfamily_member(cache, hash_opf, ...);
}
# eq_opr is garbage here natively
```

Instrumented (prints after each step, native): `[btree_opf 0 hash_opf 0][init 0][after eq lookups 28025440]`,
with no print from inside either branch.

## What changes it

- `var eq_opr: int = 0` instead of `= InvalidOid`: still garbage.
- Reading a copy of eq_opr in the later `hash_opf != InvalidOid and (eq_opr == InvalidOid or ...)` test: still
  garbage.
- Nested ifs (`if (eq_opr == InvalidOid) { if (hash_opf != InvalidOid) { ... } }`): correct.
- Dropping the hash fallback: correct.
- Whole-program sensitive: the instrumented copy was wrong in one build and right in the next after two more
  copies of the function were added to the module. The server's own copy did not change between main's
  binary of 2026-12-06 18:05 (correct) and later ones (wrong); other modules grew (enums, ranges, geometric
  types).

## Repro

/mnt/data/myron/scratch/loup-postgresql/lead/probe2: `source/` is a snapshot of the tree with probeV0..V5
copies of the function appended to backend/parser/parse_oper.loup; `main.loup` prints each variant for json,
point and int4. `LOUPPATH=$PWD/source loup build --runtime libos -o probe && ./probe` (about 9 min, 8 GB);
`loup run main.loup` for the interpreted answers (all 0 for 114 / 600, 96 for 23). Not yet reduced to a small
program (not tried).

## Workaround in the tree

parse_oper.loup uses the nested form. Other `if (x == c and ...) { x = ... }` sites may be affected.

## Another site (wave 14i, 2026-12-15)

`replace_text_regexp` (source/backend/utils/adt/regexp.loup) went wrong natively in one build (HEAD 88488f3 of
wave 14i) and not in the two before it, with no change to the regex modules: `regexp_replace('abc', 'b', 'N')`
returned `abc` and `regexp_replace('abc', '.', 'N', 'g')` returned `Nbc` (only a match at offset 0 was
replaced), while `~`, `regexp_match` and `regexp_matches(.., 'g')` over the same compiled pattern were right
and `loup test` of the function was right. The loop has `if (n > 0 and nmatches != n) { searchStart = eo; ...
continue; }`; it is now nested (`if (n > 0) { if (nmatches != n) { ... } }`).
