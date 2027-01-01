# Procedural languages other than PL/pgSQL (roadmap E16.1)

Upstream embeds the C libraries of Tcl, Perl and Python. Here the languages themselves are written in Loup (user decision
2026-12-23: no C): an interpreter as a library below `source/port/<language>/`, which knows nothing of PostgreSQL, and
the handler that upstream has in `src/pl/<language>` in `source/pl/<language>/`.

Why not a library in the process or a program beside it:
- The server is one process for all sessions. A C interpreter that waits, calls `exit()` or damages memory would stop
  them all; one in Loup gives way to other sessions at loops and can be cancelled.
- The values and errors of the languages cross into the server without a second copy of its rules.

## What an interpreter has to offer
- It runs as `host.dual`: interpreted by unit tests, native in the server.
- A host object (`TclHost`) gives it output, the clock, sleep and a `tick()` that loops call. The server's `tick()` is
  CHECK_FOR_INTERRUPTS, its `sleep()` lets other sessions run, and `stackIsLow()` is the server's stack check.
- No state in module variables beyond what all interpreters may share: a session has its own interpreters, one for each
  user (trusted) and one for all users (untrusted), as upstream's processes do.
- `dispose()` undoes the cycles between its objects; the session's end calls it.
- The commands that need system calls (files, programs) are in a `host.native` module which the server's main program
  installs (`tcl_extra`, `tcl_files`), for interpreters that are not safe.

## PL/Tcl
`source/port/tcl/` is Tcl 8.6 (licence in its `LICENSE.md`), `source/pl/tcl/` is pltcl.c.

| Files | Contents |
|---|---|
| `tcl_parse`, `tcl_expr`, `tcl_interp`, `tcl_table`, `tcl_val` | scripts and expressions, their evaluation, variables, values |
| `tcl_control`, `tcl_vars`, `tcl_info`, `tcl_strings`, `tcl_lists`, `tcl_format`, `tcl_match`, `tcl_regex` | commands |
| `tcl_big`, `tcl_math` | integers of any size, arithmetic |
| `tcl_clock`, `tcl_dates`, `tcl_zones`, `tcl_getdate` | `clock` |
| `tcl_binary`, `tcl_interps`, `tcl_files` | `binary` and `encoding`; `interp`; files, channels and programs |

`build/tclsh` (source/test/modules/tclsh, a test program) runs scripts; `tools/tcl/compare.py` compares it with Tcl's own tclsh,
case by case: code, result, errorInfo, errorCode.

Differences from Tcl 8.6:
- Missing: coroutines and `tailcall`, TclOO, `socket`, `fileevent`, `fcopy`, `chan` beyond the plain commands, `vwait`
  on channels, `zlib`, `exit`, `load`, packages other than Tcl, `interp limit`, `cancel`, `share` and `transfer`.
- A character beyond U+FFFF is one character (Tcl 8.6: two).
- `clock` has the names of the root locale and of English; another `-locale` changes only the formats of dates.
- `exec` runs its pipeline by the shell; `cd` is the interpreter's own directory, not the process's.
- Better than upstream: a running script can be cancelled, also by `statement_timeout`.

Differences from upstream's PL/Tcl: none known in the suite of src/pl/tcl.

## PL/Perl and PL/Python
Not begun. The same division: `source/port/perl`, `source/port/python` and `source/pl/plperl`, `source/pl/plpython`.
