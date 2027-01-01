# CLAUDE.md

loup-postgresql is a PostgreSQL 19.0 replacement written in Loup. 100% compatibility, measured by
the unchanged upstream test suites.

## Start here, every session

Read `status/current-work.md`, then `specs/compatibility-target.md` (decisions, upstream→here
mapping) and `specs/postgresql-improvements.md` (what we may change and what we may not).

## Rules

- `tests/upstream/` is vendored PostgreSQL 19.0, verbatim. Never edit it; fix the server.
- `source/` mirrors upstream `src/`: code for upstream `src/backend/parser` goes in
  `source/backend/parser`. Read the upstream file in `third_party/postgresql-19.0/` for the
  behaviour to match.
- Behaviour that clients can see (errors, notices, output formats, EXPLAIN, catalogs, GUCs) must
  match upstream byte for byte. An error's `file`/`line` (LOCATION under VERBOSITY=verbose) is the line where
  `ereport(` / `elog(` starts in `third_party/postgresql-19.0`, not the line of its `errmsg(`. Improvements follow the classes in `specs/postgresql-improvements.md`.
- Toolchain: Loup's `main` (user decision 2026-12-28; `loup --version` says 1.36.3) with our fixes on top:
  the commit in `tools/toolchain-commit`, on the loup repository's branch `claude/upbeat-fermat-kkbd4s`, built from a loup checkout with `tools/build_toolchain.sh CHECKOUT PREFIX` (about an hour) and found through
  `LOUP_HOME` (default `~/.loup`); run `. tools/env.sh` first in every shell.
  `loup-bootstrap init <name>` shows the `.lppkg` format; `loup-bootstrap build` builds native via clang. Unit tests: `*_test.lpscr` under `tests/unit/`; `tools/test.sh` (all, 4 parallel, ~2 min) or `tools/test.sh --quick`
  (skips the large reference-derived files, ~30 s).
- `tools/build.sh --separate` builds in units and compiles only changed ones again: for a quick look, the server is half
  as fast (status/loup-asks/separate-builds-half-as-fast.md). The normal build compiles the program as a whole.
- Build: `tools/build.sh` → `build/postgres` (`loup build --runtime libos`: the only 1.36.x route that lowers both net.tcp and
  runtime.entropy()). Run it: `build/postgres -p 54333`; it listens where `listen_addresses` and `unix_socket_directories` say (raw system calls, `source/port/listen_sys.loup`; Loup's std has neither Unix sockets nor IPv6). Modules import by path under `source/` (`from common.pg_version import (...)`);
  `tools/env.sh` sets `LOUPPATH=source`. Loup 1.36.x facts learned the hard way (found on 1.36.0; recheck when an ask is answered): `for (x in xs)` needs parentheses; lists use
  `.length()`; `s.substring(start, end)`; native `args()` EXCLUDES the program name and `executablePath()` is symlink-resolved
  (upstream's argv[0] progname is not available). `func`, `borrow` and `from` are keywords (not usable as names). On the libOS lane `bytesFromInts(self.field)`
  aliases the field's list (use-after-free when the object dies): copy into a fresh local list first. Natively, passing a
  struct that holds a list, or indexing a string parameter with `byteAt`, costs O(size) per call (status/loup-asks/native-struct-arg-copies-list.md):
  hoist `let b = v.buf` out of per-element loops. Natively a local assigned only inside an `if` whose guard is an
  `and` (`if (res and (a or b)) { res = f(); }`, `if (x == 0 and y != 0) { x = f(); }`) can come out wrong when the
  guard is false (two cases: garbage operator OIDs, wrong `IS JSON` answers; status/loup-asks/native-and-guard-*.md).
  The cause was loup-llbe's join threading in 1.36.x, fixed on Loup's main: older toolchains need `LOUP_LLBE_NO_JOIN_THREAD=1`.
  If a value is right under `loup test` but wrong natively, suspect this first; return the decision from a helper.
  `int` arithmetic is checked (overflow throws): decide SQL overflow first (`source/common/int.loup`). `bnot INT64_MIN`
  throws under `loup run` (write `-1 - x`); calling a fn-typed struct field on a value bound from `opt!` does not lower
  natively (read the field into a local first). Natively a downcast whose object you keep must initialise a `let`/`var`
  (`r = x! as T;` or `Some(x! as T)` stored is freed with its source → use-after-free). Natively a value taken with `x!` (alone or as `x! as T`) that is stored anywhere must be
  bound to a `let` WITH ITS TYPE WRITTEN (`let c: T = x!;`, `let s: Sub = x! as Sub;`) or read with `match`:
  `Some(x!)`, `let c = x!; o.f = Some(c)` and `let s = x! as Sub` are stored without a retain and freed while still
  referenced; never assign a cast to an existing variable (`v = p as T;`): bind a typed `let` first
  (status/loup-asks/libos-path-over-release.md). `from`, `safe`, `unique`, `gen`, `del`, `portal` and `final` are reserved words (not usable as parameter or
  variable names). Lists are values: `var xs = o.items;` is a copy, so changes to `xs` must be stored back
  (`o.items = xs;`); forgetting it made every btree split take the leftmost split point (nbtsplitloc, fixed 1e9d2eb). Repros in `status/loup-asks/`. A method that writes a `var` field must be `modifier`, and calling one on anything but `self` needs `safe { }` (or a `safe func`;
  a parameter it mutates is `edits p` / `f(edits: x)`). A module-level `let` initialised from an IMPORTED const sees
  None (status/loup-asks/module-let-imported-const.md): build such tables lazily. In a class body, use as a value (`FmgrInfo(fn, ...)`) only module functions declared ABOVE the class:
  a later-declared one made 1.36.1's front end bind the class's constructor calls to an unrelated built-in in some
  module graphs (status/loup-asks/frontend-constructor-resolves-to-builtin.md). The cause is loup#2607 (a program of
  more than ~3 million nodes runs into the standard library's ids; fixed on loup `main`, in no release up to 1.36.1), so: if a unit test fails to compile with a constructor bound to a built-in (`isNan`, `_host_mlog`, ...), change
  the test's import order (wave 14j: import tsrank second); moving the classes only moves the bug elsewhere. Floats: never call `core.math` directly, use `source/port/libm.loup`
  (integer-exponent `pow` is inexact and huge exponents throw; the libOS lane's sin/exp/... are not glibc's);
  widen `float32` with an explicit `x as float` (implicit widening keeps the float32 bits under `reinterpret`). Natively every `Result`/`Option`
  return heap-allocates (115-180 ns a call against 7 ns for a plain return): mind it on per-row paths (specs/fmgr.md). Natively each empty list field of a new object costs ~100 ns and `let x = o.f` of a
  class/string field ~20 ns: reuse per-call state objects, read strings in place with `byteAt` rather than
  copying them into lists (status/loup-asks/native-per-call-object-costs.md). Repros in `status/loup-asks/`. Verify user-visible text against upstream by compiling the upstream C
  function in isolation and diffing (see how `--help` was checked in status/just-completed.md).
- Module modes: logic shared by the server and unit tests is `@mode(host.dual)` (runs interpreted under `loup test` and
  compiles native); `portable` forbids lists/classes; only I/O glue (postmaster, pqcomm, main) is `host.native`.
  Unit tests: `tests/unit/<area>/*_test.lpscr`, `@mode(host.scripted)`, `from debug.assert import (expectEq, expect, ...)`.
- At most two native builds at a time (user decision 2026-12-09, 64 GB RAM, 4 cores): `tools/env.sh` puts `tools/bin/loup`
  first on PATH, which runs `loup build` in a free slot (`$LOUP_PG_SCRATCH/native-build.lock`, `native-build-2.lock`).
  Run `tools/build.sh` bare; tests, `loup check` and test servers need no lock. At most 3 agents.
- On-disk format is ours (user decision 2026-12-06): file/WAL bytes need not match upstream; everything client-visible,
  incl. the heap page layout seen via ctid/relpages/pageinspect, must (specs/compatibility-target.md, specs/storage.md).
- Test servers: `tests/harness/loup_server.sh start|stop [PORT]` (pid file); never pgrep/pkill — a pattern can match
  your own shell. Reference cluster for comparisons: initdb into tests/harness/tmp_check/, pg_ctl stop when done.
- Roadmap: `tools/roadmap/roadmap_data.py` is the source; `build_roadmap.py --board|--link|--markdown`. Link-AI allows 120
  requests/minute per bot (the monitor shares it) and links items only to segments of an ACCEPTED roadmap.
- Link-AI: this project's lead bot is `loup-postgres:lead` (the `linkai` skill; workspace paired at this folder).
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Native leaks (libOS lane, found on Loup 1.36.0)

The server runs for a long time, and these patterns make native code grow on every call. Check with
`tools/leakcheck.sh` (tests/README.md); the repros are in `status/loup-asks/`. Several are fixed in the toolchain we use now:
`status/loup-asks/RECHECK-2026-12-29.md` lists which
(fixed there means: no need to write around it in new code).
- Never pass a class's struct field straight to a method: `s.f(self.tok)` leaks every struct stored in that
  field. Write `let t = self.tok; s.f(t)`.
- Bind a call's result before using it: `let x = f()! as T`, `(f()! as T).x` and `for (t in f().items)` all
  leak what f returned. Write `let v = f();` first. EXCEPT a cast whose result escapes (returned, assigned to
  an outer `var`, stored in a field): there `let r = f(); let x: T = r! as T;` frees it while still in use
  (crashed the server, status/loup-asks/native-bound-cast-of-call-result-freed.md). Keep `let x: T = f()! as T;`
  for those: the leak is the lesser evil.
- Natively, `let x = o.f;` takes NO reference when `o`'s type INHERITS `f` from a base class (a pure borrow):
  if `f` is overwritten while `x` lives, `x` is freed under you (planner `curOuterRels`, wave 13a;
  status/loup-asks/native-release-recursion-param-nestloop.md). Copy it (`bms_copy(o.f)`) or read through a variable
  typed as the declaring class before overwriting the field.
- Natively, `let t: T = o.f! as T;` (a downcast of a field) is a borrow too: clearing or overwriting `o.f` while
  `t` is used frees it when the field was its only owner (REFRESH of a UNION ALL matview, wave 14h;
  status/loup-asks/native-downcast-of-field-borrows.md). Hold it in a list (`let keep: list[Node?] = [o.f];`)
  until `t` is done.
- Natively `let k = d[key];` of a dict of objects is a loan too: after `d.remove(key)` (or replacing the entry) `k` is
  freed (COMMIT PREPARED crashed; status/loup-asks/native-dict-entry-loan.md). Build a new object first;
  `tools/lint/dict_loans.py` finds the places.
- Natively a loop over a global's or a field's list of STRUCTS must not push its loop variable
  (`for (p in PORTS) { keep.push(p); }`): the loop may run over a temporary copy, whose elements are freed after it
  (server crash at session end; status/loup-asks/native-loop-push-struct-freed.md). Write `let own = p;
  keep.push(own);`; `tools/lint/struct_loop_push.py` finds the places. `LOUP_OWN_NO_ELIDE=1` makes small programs
  behave as the whole server does here.
- Never pass a list field of a local straight to a call that may raise (`check(item.nspace)` where `item`
  holds a call's result): on the raise edge the local is freed before the field's count is dropped, which writes to
  freed memory (loup#2648; corrupted the heap after "table name specified more than once", wave 13d;
  status/loup-asks/native-raise-edge-lent-field-freed.md). Write `let ns = item.nspace; check(ns)`.
- Never reassign a `var` copied from an OPTIONAL parameter, inside an inner block, to `Some(x)` where `x` is a
  `let` of that block holding the only reference to a new object (`var a = arg; if (..) { let r = wrap(arg);
  a = Some(r); }`): natively `a` does not retain `x`, which is freed at the block's end and its memory reused (a
  node that became its own argument: varchar partition keys, wave 13e; refined in 14a;
  status/loup-asks/native-var-from-param-reassigned-some.md). Return the choice from a helper instead (partbounds
  `partKeyOperand`).
- Natively, never read an element of a list field through a field your class INHERITS (`self.state.pli.refs[i]`,
  or an untyped `let p = self.state.x; p.refs[i]`): loup-llvm then stops releasing the element that every in-place
  write of that list replaces, program-wide (PL/pgSQL leaked 94 B a step, wave 14k;
  status/loup-asks/native-paramlistinfo-refs-writes-not-released.md). Bind a typed `let` or read it in a free
  function. `LOUP_LLVM_P2_DEBUG=fields tools/build.sh` names each rejected field and the function that rejected it.
- Natively, give each `bytesFromInts` its own list: `out.push(bytesFromInts(none))` twice with the same local list
  freed that list twice (a replicated row with two NULLs crashed the subscriber: proto_read.loup `readTuple`; a small
  program does not show it).
- `d.set(k, v)` on a dict of objects does not lower natively (E-CODEGEN-UNHANDLED-METHOD, seen only after 30 minutes of
  the server's build): write `d[k] = v`.
- Do not return a function value that a class keeps in a list as an `Option` from a method: in the server it came back
  null natively (a small program does not show it). Keep an object with a method instead.
- Never read a struct field straight off a call (`pathTarget(p).cost`: the object stays) nor pass a list that a call
  makes straight to an overridden method (`s.run(lane(fc))`: its elements stay). Write `let t = pathTarget(p);` first;
  `tools/lint/off_call.py` finds the places.
- Never pass a list literal straight to a call you return: `return g(a, [k]);` leaks the list when g
  returns a heap value. Write `let ks = [k]; return g(a, ks);`.
- Never declare a local of a class, list or Option type without a value (`var t: HeapTuple;`, assigned later in
  `if` or `match` arms): natively whatever is assigned to it is never freed (INSERT kept 2.6 KB a row;
  status/loup-asks/native-uninitialised-var-leak.md). Give it a value or return the choice from a helper;
  `tools/lint/uninitialised_vars.py` finds them.
- Never call `enumerate()` on an untyped local that holds a slice (`let b = r.slice(0, n); for ((i, c) in b.enumerate())`):
  `loup check` accepts it, the native build stops with E-CODEGEN-UNHANDLED-METHOD
  (status/loup-asks/native-enumerate-of-untyped-slice.md). Write the type; `tools/lint/slice_enumerate.py` finds them.
- Never store or return `optional ?? []` when the list holds strings or objects: natively its elements are freed while the
  list lives on (corrupted `synchronized_standby_slots` and the heap; status/loup-asks/native-option-default-list-elements-freed.md).
  Use `match`; `tools/lint/option_default_lists.py` finds them.
- Never index a call that returns a list of objects (`listCells(l)[0]`: use `nthCell(l, 0)`), and never start a `var` that is
  assigned later from a loop's `Node?` cell or from a cast (`var e = c;`, `var s: T = x! as T;`): put a typed `let` in
  between (`let e0: Node? = c; var e = e0;`). Nor store a list or object field straight off a call (`q.push(f(x).fld)`).
  Each leaks natively every time (status/loup-asks/indexed-call-result-leaks.md); `tools/lint/loaned_vars.py` finds the first two.
- Never pass a string field of an exception's struct straight to a function or bind it by a `let`
  (`f(e.edata, e.edata.context)`, `let m = e.edata.message`): one such place makes the whole program keep every thrown
  PgError (900 B an error; status/loup-asks/native-exception-struct-field-argument-leaks.md). Write
  `let d = e.edata; f(d, d.context)`. `tools/lint/edata_fields.py` finds them.
- No closures that capture lists or objects: a `sort` comparator that captures them keeps them alive for
  good. Use a closure-free sort (catcache's sortPositionsByKeys).
- Do not replace a list element in place (`xs[i] = v` on a list of objects leaks the old element). Build a
  new list.
- Never name a method `finalize`: that is Loup's finalizer. It runs when the object dies, and the compiler then
  assumes that every release in the whole program may do what it does: every `o.xs!` of an optional list field
  copied the list and leaked the copy (`tools/lint/finalizers.py`).
- End a program with `exitNow(code)`, never `exit(code)`: since 1.36.2 that raises SystemExit and unwinds, so a
  `catch (Exception)` stops it and a server waits for all its tasks (`tools/lint/exits.py`).
- No two top-level functions with the same name in different modules; callers can stop freeing what they
  pass or get back. Give them distinct names (`tools/leakcheck/dupfuncs.py` lists the existing ones).
- No Loup class may take a Loup built-in type name (`Result`, `Option`, `String`, `List`, ...): it shadows the
  built-in or miscompiles/leaks natively. Node classes named otherwise than their C struct: `NodeList` (List),
  `ResultPlan` (the Result plan node), `StringValue` (the String value node); the table and a generator check
  that refuses new clashes are in `tools/nodes/node_model.py` (user decision 2026-12-06). Tags, node-dump labels
  and EXPLAIN keep upstream's names.
- Natively, the server never frees the payload (a string or a struct) of a `Result` or of fmgr's `Datum`.
  One function anywhere in the program is enough to turn that off for every value of the type, for example
  one whose payload is a `not` or a string `!=` (`Ok(a != b)`), or one that keeps an extracted payload
  (`Ok(n) => Datum.Numeric(n)`). This is why the numeric and datetime checks grow. So do not allocate a new
  object per call just to return it in a `Result`: cache it as a class instance, as
  `pg_newlocale_from_collation` does.
