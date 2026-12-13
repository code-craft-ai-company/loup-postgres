# Wave 14a: robustness (no regress test kills the server) and small gaps

Branch `worktree-agent-ac0b90d81661e759b`, from main 854ae81. Scratch: `$LOUP_PG_SCRATCH/wave14-robustness/`
($W below).

## State

Written:
- **DROP over a view dependency cycle** (lock.sql: `CREATE OR REPLACE VIEW lock_view2 AS SELECT * FROM
  lock_view3` then `DROP VIEW lock_view3 CASCADE`). DROP TABLE / VIEW walk their dependents in tablecmds.loup
  (`visitInheritors`), which recursed around the cycle until the stack ran out. It now keeps the stack of
  objects being visited, as findDependentObjects does (an object already on the stack is "already being
  deleted" and is skipped). The general path (dependency_delete.loup findDependentObjects) already had its stack.
- **check_stack_depth** (`source/backend/utils/misc/stack_depth.loup`, stack_depth.c): max_stack_depth in
  bytes against the distance from a base taken at each top-level statement (simple_query.loup statementEnv).
  The stack address comes from a probe installed at startup (main.lphc -> postgres.loup nativeStackPointer:
  `asm { "mov rax, rsp" }`); interpreted runs have no probe and never report it (specs/postgresql-improvements.md
  A12). Calls at upstream's sites: ExecInitNode, ExecInitExprRec, transformExprRecurse,
  transformSetOperationTree, transformFromClauseItem, both expression_tree_walker / _mutator families and
  raw_expression_tree_walker, create_plan_recurse, pull_up_subqueries_recurse, eval_const_expressions'
  mutator, recurse_set_operations, ProcessUtility, get_rule_expr, findDependentObjects, copyObject, equal,
  nodeRead, the SQL-function call (runSqlFunction), plpgsql_call_handler, exec_stmts, ExecSubPlan, evalNode,
  LockViewRecurse, the tablecmds dependents walk. Native stacks: the main thread 8 MB (`ulimit -s`), Loup
  threads 8 MiB, against the 2 MB default and the 7680 kB maximum the GUC allows.
  **Scale**: Loup's native frames are far larger than C's. A plain SELECT already uses 100-150 kB from the
  base, and one level of SQL-function recursion about 128 kB (upstream: about 500 bytes). With the limit in
  raw bytes, `SET max_stack_depth = '100kB'` broke every statement, and at 2 MB plpgsql.sql's `recurse(10)`
  failed. The limit is therefore max_stack_depth x 4 (STACK_DEPTH_SCALE), capped at 7 MB
  (STACK_DEPTH_CAP_BYTES); the 8 MB stack survived 7680 kB of unscaled recursion. The error text and HINT
  still show the GUC's kB. Measured depth of `f(n) = f(n+1)` (SQL function): upstream 4215 levels at 2 MB and
  194 at 100kB; here 60 and 3. infinite_recurse.sql and every regress use pass. A deeper limit needs smaller
  native frames (an observation for the Loup team, no one-file repro yet).
- **Subquery scan nestloop params in upstream's order** (createplan.loup): process_subquery_nestloop_params
  before replace_nestloop_params, so a Var used both as the subquery's lateral reference and in the scan
  clauses gets ONE param. With two params, Memoize saw a non-key param change on every rescan and purged its
  cache (memoize.sql's LATERAL test: Hits 0 / Misses 10 against 8 / 2).
- **version()** (`source/backend/utils/adt/version.loup`, `PG_VERSION_STR` in common/pg_version.loup):
  "PostgreSQL 19.0 on x86_64-pc-linux-gnu, compiled by Loup Lite 1.36.1, 64-bit" (decision in
  specs/compatibility-target.md). The postmaster's "starting" LOG line uses it.
- **LOCK TABLE** (`source/backend/commands/lockcmds.loup`, lockcmds.c) with a relation lock table
  (`source/backend/storage/lmgr/lock.loup`: modes, conflicts, per-(sub)transaction ownership, release at
  transaction end / subtransaction abort, reassignment to the parent at subcommit, the fast-path flag) and
  **pg_lock_status** (`source/backend/utils/adt/lockfuncs.loup`, so pg_locks shows the LOCK TABLE locks).
  Views are locked through their query (LockViewRecurse, with the ancestor list that stops at a cycle),
  inheritance children unless ONLY, privileges as LockTableAclCheck, the relkind error, NOWAIT.
- **test_atomic_ops** (regress.c) over `source/port/atomics.loup` (single-process emulation of pg_atomic_* and
  spinlocks).
- **Memoize's cache** (`source/backend/executor/nodeMemoize.loup`): lookup by key (logical: equality
  operators; binary: datum images), LRU eviction within get_hash_memory_limit(), bypass on overflow, a purge
  when a non-key parameter changes, and EXPLAIN ANALYZE's "Hits: .. Misses: .. Evictions: .. Overflows: ..
  Memory Usage: ..kB" line (explain.loup show_memoize_info). Memory is upstream's formula with tuple lengths
  estimated from the values.
- **EXPLAIN run from PL/pgSQL** (`FOR ln IN EXECUTE 'explain ...'`, memoize.sql's explain_memoize and many
  other suites' helpers): PLHost.runExplain, implemented by the session (sqlfunc_session.loup).
- The var-from-parameter audit (status/wave13e-notes.md's 11 functions): see "Loup" below.

## Loup

- `status/loup-asks/native-var-from-param-reassigned-some.md` updated with a 14-shape program (one file). The
  trigger is NOT "the new value holds the parameter's object": it is a `var` copied from an OPTIONAL
  parameter, reassigned inside an inner block to `Some(x)` where `x` is a `let` of that block holding the only
  reference to a new object. Native: `x` is freed at the end of the block. Fine: the `let` at function scope,
  `Some(call())` directly, an assignment of a `Node?` let without `Some(...)`, non-optional vars.
  Of the 11 functions only transformAssignmentIndirection had the shape; a scan of the tree found one more
  (coerce_type's ConvertRowtypeExpr branch). Both rewritten.
- Recommendation for CLAUDE.md (not edited here): replace the wave 13e rule's description by the trigger
  above ("never `v = Some(x)` inside a block when `v` was copied from an optional parameter and `x` is a
  block-local `let` of a new object; build it in a helper or assign `Some(f(...))` directly").

## Measurements

`tests/harness/regress_each.sh`, before = main 854ae81's binary, after = this branch's final build (bb9a8fb).
Columns: diff lines / peak RSS MB / seconds / verdict. The machine was shared (load average ~14 on 4 cores),
so the seconds are only rough.

| test | before | after |
|---|---|---|
| lock | 181 / - / 6 / DEAD | 0 / 1308 / 18 / ok |
| infinite_recurse | 13 / - / 5 / DEAD | 0 / 1299 / 15 / ok |
| memoize (`--setup create_index`) | 422 / 1883 / 45 / ok | 172 / 1906 / 69 / ok |
| memoize (no setup) | 562 / 1321 / 481 / ok | 376 / 1338 / 1592 / ok (timeout raised to 2400 s; 900 s TIMEOUT under load) |
| create_view | 138 / 1570 / 11 / ok | 138 / 1572 / 44 / ok |
| plpgsql | 293 / 1511 / 17 / ok | 293 / 1513 / 66 / ok |
| triggers | 1048 / 1520 / 20 / ok | 1048 / 1523 / 72 / ok |
| join (`--setup create_index`) | 3455 / 2471 / 30 / ok | 3455 / 2475 / 108 / ok |

memoize.sql expects test_setup + create_index (its plans use tenk1's indexes); without them most of its diff is
plan shapes, and one query is a 10000 x 10000 nested loop with a SubPlan (no Memoize in it) that takes most
of the run. The remaining memoize diff with indexes: plan choices (cost differences elsewhere in the
planner) and the binary-mode / overflow cases whose memory figures are estimated.

Wire corpora: all 31 identical with the final binary, including the new `tests/compat/wire/robustness.cases`
(80 cases: version(), LOCK TABLE / pg_locks / NOWAIT / savepoints / privileges, LOCK and DROP over a view
cycle, the stack depth error at 100kB and 2MB and a normal query at 100kB, Memoize Hits/Misses through a
plpgsql EXPLAIN function).

## Left

- Locks only for LOCK TABLE: the other statements take none, no transaction-ID / virtual-xid locks, no
  waiting (a conflict with another session's LOCK is refused with "not supported", NOWAIT reports it as
  upstream), shared catalogs are entered with the session's database rather than 0.
