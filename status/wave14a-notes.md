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

(filled in below)

## Left

- Locks only for LOCK TABLE: the other statements take none, no transaction-ID / virtual-xid locks, no
  waiting (a conflict with another session's LOCK is refused with "not supported", NOWAIT reports it as
  upstream), shared catalogs are entered with the session's database rather than 0.
