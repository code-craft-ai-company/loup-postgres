# libOS native build: heap corruption, then a stack overflow in the release path, when the planner builds a parameterized nested-loop plan (Loup 1.36.1)

Status: narrowed only partly. There is no standalone repro yet. The planner works around it with a notYet (below).

## What happens

`loup build --runtime libos` of the plan runner (tests/harness/tools/plan_runner) gets SIGSEGV on some plans
whose inner side is a parameterized join. An example is regress/indexing#2:

```sql
select relname, relkind, relhassubclass, inhparent::regclass
    from pg_class left join pg_index ix on (indexrelid = oid)
	left join pg_inherits on (ix.indexrelid = inhrelid)
	where relname like 'idxpart%' order by relname;
```

The upstream plan is `NestLoop(IndexScan pg_class, NestLoop(IndexOnlyScan pg_index, IndexScan pg_inherits))`. The
inner NestLoop is parameterized by pg_class. Other records with the same shape fail the same way: psql#78, #80,
#173, #207 and indexing#107. `loup run` plans all of them correctly, and the plans match upstream.

The SIGSEGV is a stack overflow (rsp sits at the bottom of the stack mapping; a 1 GB `ulimit -s` overflows too).
The repeating frames are in the runtime's release code: the function nearby references
`loup: Error: exception in finalize() during release`. The newest heap objects on the stack form a growing chain.
Each object has the `LOSO` header (rc 1) and holds a one-element list, like a Bitmapset. So the recursion allocates
on every level.

Where it shows depends on the build. In one build the record planned fine and the *next* record crashed. In a
later build of the same source plus a few unrelated debug fields, the record crashed alone.

## Narrowing, with debug gates (throw / skip, selected by a temporary planner setting)

- No crash with `enable_nestloop=off` or `join_collapse_limit=1`, which change the chosen plan.
- No crash when standard_planner throws right after `create_plan`.
- Crash when it throws right after `SS_finalize_plan`, so the recursion runs inside finalize_plan.
- No crash when `SS_finalize_plan` is skipped. set_plan_references then fails with "variable not found in subplan
  target list", although that plan is fine under `loup run`.
- A notYet thrown in create_nestloop_plan for the parameterized NestLoop, *after* its children are planned, prints
  a message whose first 8 bytes are a heap pointer (`H\xd9\x84\x13\0\0\0\0 DEBUG ...`). That is a freed string
  buffer: the heap is already corrupt at that point.
- None of these change anything: skipping parameterized merge or hash join paths, skipping Memoize, skipping
  `replace_nestloop_params` in the parameterized NestLoop, skipping the varnullingrels update in
  identify_current_nestloop_params, skipping the NestLoopParam write-back in setrefs, or keeping the PlannedStmt and
  the PlannerInfo alive in a list.

So something under create_nestloop_plan for a parameterized NestLoop releases an object once too often: the
recursion into its children, or identify_current_nestloop_params with a NestLoopParam left over for the outer
level. A grep of the optimizer finds none of the known over-release shapes (libos-path-over-release.md,
native-untyped-let-cast-reassigned.md).

## Workaround in loup-postgresql

create_nestloop_plan throws `notYet("parameterized nested-loop join plans")` for a NestLoop path that has
param_info. It throws before it plans the children. Those records failed before LATERAL support too, at the
"parameterized merge and hash join paths" notYet.

## To reproduce

1. Build the plan runner natively (planner3 scratch: `build.sh`). Remove the guard first.
2. Run it on one record: `@stats regress/indexing#2`, then the Query node text of that record from
   corpus2/regress.txt.
3. `plan_runner input.txt stats.txt` exits with SIGSEGV, while `loup run main.loup input.txt stats.txt` prints the
   plan.
