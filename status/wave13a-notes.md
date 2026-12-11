# Wave 13a: parameterized nested-loop joins (native heap corruption)

Branch worktree-agent-ac624fd78dbafebb9, merged from lead-integrate-12de (4b8d66e, then 74a6f55) and main
(efb1bb6, a data file only: verified at 613ed02). Ports 557xx,
scratch $LOUP_PG_SCRATCH/wave13-param-nestloop/ ($S below).

## Root cause (found, reduced)

A Loup 1.36.1 libOS miscompile: `let x = o.f;` where `o`'s static type INHERITS the reference field `f` from a
base class binds `x` without a retain (and never releases it). If the field is overwritten while `x` lives, the
old object is freed under `x`. One-file repro and details: status/loup-asks/native-release-recursion-param-nestloop.md
(rewritten; not filed). Repro in $S/repro3/: `loup run` prints `sub 1, base 1`, the native build `sub 999, base 1`.

In the planner: PRoot extends the generated PlannerInfo, which declares curOuterRels, and create_nestloop_plan did
`let saveOuterRels = r.curOuterRels; ... r.curOuterRels = bms_union(...); <plan inner>; r.curOuterRels =
saveOuterRels;`. curOuterRels is None at the top, so only a NestLoop inside another NestLoop's inner side (a
parameterized one) saved a real set: the union freed it, the restore stored it dangling, the outer restore
released it again. The plan runner's IR ($S/runner-a/a.ll, create_nestloop_plan_orig) shows the load bound to the
local with no retain. native-field-let-then-clear.md (make_subplan's root.plan_params) is the same bug; a pointer
was added there.

How it was found: reading create_nestloop_plan for state that is only non-empty under a parameterized NestLoop
(curOuterRels), then one plan-runner build (runner-a, 22 min) with variants selected by LOUP_PG_W13 and
LOUP_DUMP_LLVM_IR=1 (keeps the .ll): on the six records of the ask, the old let and a typed let segfault; a copy
(bms_copy) and a rebuild from the members print exactly the interpreter's plans. Then small programs and their
IR (`$S/ir.sh`, loup-llvm alone, seconds) narrowed it: field declared in the class itself (repro1) is retained,
read through a subclass (repro2/repro3, same or other module) is not.

## Fix

createplan.loup create_nestloop_plan saves `bms_copy(r.curOuterRels)` and the notYet guard is gone;
planner_lateral_test's nested LATERAL case now expects upstream's plan.

## Rule worth adding to CLAUDE.md (for the lead)

Natively, `let x = o.f` of an object field that `o`'s type inherits (PRoot's PlannerInfo fields, a Plan subclass's
Plan fields, a Path subclass's Path fields) takes no reference: never keep such a let across anything that may
overwrite that field (copy it, or read it with `match`).

$S/ir_borrow_scan.py IR.ll lists unretained field loads bound to locals whose offset is overwritten later in the
same function and read afterwards (heuristic; misses overwrites in callees). On the plan runner it finds
create_nestloop_plan and 5 false positives (scalars or other objects at the same offset).

## Measurements

Before = the lead's verify-4b8d66e build ($S/bin-before); after = 613ed02 built here ($S/bin-1; `loup check` 0
errors, build exit 0, 6648 s under load, $S/summary-1.txt, $S/build-1.log).

diff_plan (plan runner over planner3/corpus2, 15328 records; runner-a with the LOUP_PG_W13 gate: "guard" = the old
notYet, "copy" = the fix): identical 13747 -> 13761. Gone: the 17 "parameterized nested-loop join plans is not
supported yet" records and information_schema.column_domain_usage's "finalize_plan for plan node type 1". New
mismatches are Sort cost/width under the newly planned NestLoops (SORT.plan.startup_cost 94 -> 96,
SORT.plan.plan_width 11 -> 13). Catalog-unstable records 2897 -> 2910.

Wire corpora (tests/compat/wire/, diff_psql.sh, ports 55702/55703): all 27 identical before and after
($S/wire-before/, $S/wire-after/summary.txt).

regress_each (port 55701 before, 55704 after; `<diff lines> <peak RSS MB> <s> <verdict>`; $S/regress-before/,
$S/regress-after/):

| test | before | after |
| --- | --- | --- |
| indexing | 862 1801 57 ok | 864 1805 56 ok |
| psql | 1265 2205 45 ok | 1243 2208 49 ok |
| join | 6634 16G 572 DEAD | 5546 16G 888 DEAD |
| subselect | 2764 1389 901 TIMEOUT | 2764 1389 900 TIMEOUT |
| partition_join | 4804 1490 47 ok | 4804 1490 48 ok |
| create_index | 1250 1810 44 ok | 1250 1810 44 ok |
| inherit | 1772 2341 83 ok | 1772 2341 82 ok |

"parameterized nested-loop" errors in the results: indexing 5 -> 0, join 6 -> 0, psql 2 -> 0. indexing's 5 and
psql's 2 queries now print upstream's rows (indexing's later 4 differ from upstream only because `CREATE TABLE ...
LIKE` is not supported, hence +2 diff lines). subselect, partition_join, create_index and inherit results are
byte-identical before and after.

join DEAD (both): a pre-existing server crash, not this change. After the fix join runs further (10120 result
lines against 8431) and dies at `delete from xx1 using (select * from int4_tbl where f1 = x1) ss;`; RSS was 1.77 GB
5 s before ($S/join-rss-after2.txt, rerun with --timeout 2400 in $S/regress-after-join2/). Minimal repro, both
builds ($S/xx4.sql, $S/try_sql.sh): after `select * from int4_tbl, int4_tbl;` (ERROR table name specified more than
once, checkNameSpaceConflicts) the next statement that raises errorMissingColumn (`select nosuchcol from xx1;`)
kills the server (runaway memory). Alone, either statement is fine.

Unit suite (`JOBS=2 tools/test.sh`, $S/unit-1.log): 195 passed, 0 failed, 35 timeouts under load; the 35 rerun
with `loup test --strict --jobs 2 --timeout 2400` all pass ($S/unit-rerun.log). planner_lateral_test: 5 ok.

tools/leakcheck.sh ($S/leakcheck.log): parse ok (4 KB over passes 2-5); backend 26.9 MB/pass, numeric 83.6 MB,
datetime 41.1 MB, float 109 KB: the known Result/Datum payload failures, as in tests/README.md's 2026-12-10 status
(26.9, 83.5, 40.9 MB, 98 KB). The planner is not in these programs.
