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

Works end to end (native build, wire corpus tests/compat/wire/plpgsql.cases):
- CREATE FUNCTION/PROCEDURE ... LANGUAGE plpgsql (validator: compile errors as upstream), DO, CREATE LANGUAGE.
- DECLARE (defaults, CONSTANT, NOT NULL, %TYPE/%ROWTYPE, ALIAS), assignment, IF/CASE, LOOP/WHILE/FOR (integer,
  query, EXECUTE, cursor), FOREACH (SLICE), EXIT/CONTINUE, PERFORM, SELECT/INSERT ... INTO [STRICT],
  RETURN/RETURN NEXT/RETURN QUERY (dropped columns mapped), RAISE (all options, re-throw), ASSERT, exceptions
  (internal subtransactions, SQLSTATE/SQLERRM, GET [STACKED] DIAGNOSTICS), FOUND/ROW_COUNT, EXECUTE ... USING,
  OUT parameters, records/rows.
- Trigger functions (NEW/OLD/TG_*, row and statement level, BEFORE/AFTER), pg_trigger_depth().
- Cursors: OPEN (bound/unbound, args, SCROLL/NO SCROLL, EXECUTE), FETCH/MOVE in every direction, CLOSE, FOR over
  a bound cursor; portals live in the session PortalTable (rows materialized at OPEN).
- plpgsql.print_strict_params (DETAIL parameters: ...), extra_warnings/extra_errors (shadowed_variables,
  too_many_rows, strict_multi_assignment), check_asserts, variable_conflict. The GUCs are placeholders (SET
  works; no DefineCustom*Variable, no reserved prefix).
- Plans are cached per expression and replanned after catalog changes (catalogGeneration).
- Simple expressions run without the executor; a volatile function pushes a fresh snapshot for one that calls
  stable/volatile functions (sees its own updates), as exec_eval_simple_expr.

Fixed on the way (outside PL/pgSQL): ExpandColumnRefStar calls the PL column-ref hooks (`row(old.*)`); inlining
SQL functions with non-constant arguments overflowed int64 in murmurhash32 (also on main: fipshash in regress).

## Measurements (regress diff lines, `diff -u | wc -l`)

| test | main | b7 | final |
|---|---|---|---|
| plpgsql | 5335 | 1070 | 606 |
| triggers | 4190 | 2960 | 2960 |
| plancache | 319 | 235 | 235 |

What is left in plpgsql.out: COMMENT, partitions, CREATE DOMAIN, CREATE CAST, CREATE TABLE AS,
debug_parallel_query, WHERE CURRENT OF (planner selectivity + execCurrentOf), SQL-level DECLARE/FETCH of a
refcursor returned by a function, transition tables (REFERENCING NEW/OLD TABLE), INSTEAD OF triggers on views.
triggers.out is mostly partitions, views, MERGE, ON CONFLICT.

## Native cost (b9, measured over psql on one server)

| work | time | RSS growth |
|---|---|---|
| PL function call (`RETURN NULL`), per call | 89 us | 3.3 KB |
| row trigger (BEFORE INSERT, `NEW.a := NEW.a + 1`), per row | 248 us | |
| DO loop iteration (`s := s + i % 7; t := 'x' \|\| i`) | 9 us | |
| for comparison: non-inlined SQL function call (main's code) | 880 us | 129 KB |

Before b9 the call was 190 us / 5.3 KB: format_procedure ran on every call (105 us alone) and every call
rebuilt its simple expressions' ExprStates. Now the signature and the plpgsql.* settings are read only
when compiling, and a simple expression's state lives with its plan (a recursive evaluation gets its own,
as expr_simple_in_use). The remaining per-call growth (3.3 KB for a function that returns NULL) has not
been located: perf is not allowed here, the binary has no symbols, and each experiment is a 95-minute
build. A leakcheck program for PL/pgSQL would need a whole session, so tools/leakcheck.sh was not extended.

## Unit tests

tests/unit/pl/ (plpgsql_test, plpgsql_cursor_test) bootstrap a catalog each; tests/unit/pl/loup-test.toml
gives them 1500 s. Under this week's load every session-bootstrapping file exceeds the default 300 s, on
main as well: tcop/sequences_test took 508 s on main's tree and 629 s on this branch side by side (the
branch imports the PL/pgSQL modules into every session).

Verification at 531a852 + notes: every unit file passes (JOBS=2 by directory, then the 27 that hit 300 s
again with --timeout 1800: all pass); error_locations and import_cycles lints clean; native build b9; every
wire corpus identical to the reference except indexes (unchanged from main: hash and expression indexes);
regress numbers above. Logs: $LOUP_PG_SCRATCH/wave12-plpgsql/{ut/,wire9-*.diff,regress5-out/,build9.log}.

## Not done yet

- SQL-level DECLARE/FETCH/MOVE/CLOSE (portal fetch with a RowDescription per FETCH) and WHERE CURRENT OF.
- Transition tables, INSTEAD OF triggers, event triggers.
- CALL and COMMIT/ROLLBACK inside procedures.
- pg_extension row for plpgsql and its pg_depend 'e' rows (CREATE EXTENSION machinery).
- plpgsql.* as real custom GUCs (DefineCustom*Variable, MarkGUCPrefixReserved, LOAD).
- Portals opened inside a subtransaction that rolls back are not closed (upstream AtSubAbort_Portals).
