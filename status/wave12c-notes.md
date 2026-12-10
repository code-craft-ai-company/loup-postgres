# Wave 12c: PL/pgSQL (E12.3 parser/compiler, E12.4 executor)

Branch `worktree-agent-a10d9722546d22bb1` (from c988bcb). Lead merges; nothing here is merged into main.

## Baseline (main's binary, before this wave)

| test | diff lines |
|---|---|
| plpgsql | 5335 |
| triggers | 4190 |
| plancache | 319 |

Main's failures: 224x `language "plpgsql" does not exist`, 29x DO not supported.

## Layout

- `source/pl/plpgsql/src/plpgsql.loup`: the compiled form (datums, statements, namespace).
- `pl_scanner.loup`, `pl_gram.loup`: scanner and recursive-descent grammar (all of pl_gram.y's rules).
- `pl_comp.loup`, `pl_compile.loup`: compiler helpers and plpgsql_compile / _inline (function cache keyed by
  oid + pg_proc tuple + argument types).
- `pl_exec.loup`: execution state, parser hooks (variables become PARAM_EXTERN Params, paramid = dno + 1, of
  one ParamListInfo holding every datum), SPI-like prepare/run with `_SPI_error_callback` context, simple
  expressions evaluated without the executor, casts, assignment, records.
- `pl_exec_stmts.loup`: the statements, exceptions (internal subtransactions), entry points.
- `pl_funcs.loup`: statement type names for CONTEXT lines.
- `pl_handler.loup`: call handler, inline handler, validator, plpgsql.* settings.
- Plumbing: `FmgrSession.callPlFunctionRows / plInlineHandler / plValidator` (fmgrsession), overridden by
  `StatementFmgrSession` (tcop/sqlfunc_session) which owns the utility context (notices, GUCs, ProcessUtility);
  fmgr dispatches functions whose language's handler is `plpgsql_call_handler`; `ExecuteDoStmt`
  (functioncmds), `CreateProceduralLanguage` (commands/proclang); initdb runs plpgsql--1.0.sql's statements
  (main.lphc). xact gained BeginInternalSubTransaction / ReleaseCurrentSubTransaction /
  RollbackAndReleaseCurrentSubTransaction.

## State

In progress: first end-to-end build of the executor.

## Not done yet

- pg_extension row for plpgsql and its pg_depend 'e' rows (CREATE EXTENSION machinery).
- Cursors (OPEN/FETCH/MOVE/CLOSE, FOR over cursor), FOREACH, CALL, COMMIT/ROLLBACK in procedures.
- Trigger functions (NEW/OLD/TG_*), event triggers.
- plpgsql.extra_checks, plan invalidation after DDL.
