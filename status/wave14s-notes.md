# Waves 14s and 14t: planner gaps, checks of the owner and the search path, what is still in use

Branch `claude/upbeat-fermat-kkbd4s`, on top of wave 14r (status/wave14r-notes.md). Cloud session: without waves 14o,
14p and 14q, which are on the lead's machine only.

## Written

- **Planner and executor**: window run conditions, TABLESAMPLE, TID range scans, multi-column UPDATE from a sub-SELECT
  (MULTIEXPR), VALUES to ANY, set operations with inputs proven empty, SQL functions inlined in FROM, ON CONFLICT with
  pulled-up subqueries, FETCH FIRST WITH TIES, ARRAY(SELECT an array), whole-row Vars of type record, folding of row
  constructors and field selections, RETURNING of system columns, CheckVarSlotCompatibility.
- **CheckAttributeType** in one place (catalog/heap_checktype.loup) for every command that makes a column.
- **reloptions** (access/common/reloptions.loup): parsing, ranges, toast.* and the messages of reloptions.c.
- **CheckTableNotInUse** (commands/table_in_use.loup, utils/cache/relcache_refcnt.loup): relations held by running
  executors, open cursors and REINDEX CONCURRENTLY; pending trigger events.
- **Index builds, VACUUM and BRIN summarization run as the table's owner** in a security-restricted operation
  (indexcmds.loup defineIndexAsOwner, vacuum.loup vacuumHeapAsOwner); the operator class, collation and operator
  lookups are the user's (usercontext.loup pauseRestrictedOperation).
- **Default privileges of types**; USAGE of types in the commands that name one.
- **VACUUM FULL / CLUSTER / REPACK** copy stored values as they are: a compressed value stays compressed, an
  out-of-line value keeps its OID (toast_save_datum's rewrite case). `VACUUM (FULL, PROCESS_MAIN FALSE)` rewrites the
  TOAST table alone.
- **REINDEX CONCURRENTLY** builds each index once: the copy's storage is swapped in.
- **Row order**: a page is marked full only when an UPDATE did not fit on it, as upstream does; it was marked at each
  non-HOT update, which pruned early and changed the order of rows in several regress tests.
- **PL/pgSQL**: RETURN QUERY of statements that return no rows names the command.
- Partition constraints with whole-row references, partition key columns that may not be dropped or altered, constraints
  merged into partitions with another column order, virtual generated columns added without a rewrite.
- regress.so: reverse_name, overpaid.

## To run after a build

Regress: window, tablesample, tidrangescan, update, subselect, union, rangefuncs, with, limit, create_view, reloptions,
join_hash, groupingsets, triggers, foreign_key, alter_table, stats_import, portals, brin, domain, stats_ext,
create_table, updatable_views, insert, cluster, vacuum, rowtypes, create_index, privileges, misc, plpgsql.
Wire cases added: see tests/compat/wire (nine new files).

## Left

- ALTER TYPE ... CASCADE "cache lookup failed for relation 0"; default_text_search_config in a function's SET.
- DECLARE CURSOR in functions and EXECUTE; PREPARE TRANSACTION; debug_parallel_query.
- pg_shdepend rows in queries (derived rows: needs a hook in the catalog scan).
- `COPY TO` a file (14p), eager aggregation (14o), pg_stat and the visibility functions (14q).

## Next: locks that wait (E04.10)

Statements run on the server's only thread without yielding, so waiting needs the statement's stack to be set aside.
A prototype showed that this works on the libOS lane: `asm` in a host.native module maps a stack, enters it through a
closure (code word at env + 24) and switches the stack pointer and callee-saved registers. Exceptions raised and caught
on such a stack work, and nothing in the libOS keeps a per-thread handler chain. What a switch must save and restore is
the module state of the running statement (CURRENT_XACT, RUNNING_*, ACTIVE*, OUT, PL_CTX_FRAMES, PLANNER_ROOTS, PINNER,
TOAST_OVERRIDE, the settings kept in module variables, ...).
