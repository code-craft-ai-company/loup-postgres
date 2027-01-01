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

## PL/Perl
`source/port/perl/` is an interpreter of Perl 5 written from Perl's documentation and by comparing with the installed
`perl` 5.38 (its source is under licences that do not suit and was not read); `source/pl/plperl/` is plperl.c, Util.xs
and SPI.xs. Upstream's own Perl programs (`plc_perlboot.pl`, `plc_trusted.pl`) run unchanged.

| Files | Contents |
|---|---|
| `perl_parse`, `perl_ast`, `perl_names` | programs, read into trees with their variables already in numbered slots |
| `perl_interp`, `perl_rt`, `perl_funcs`, `perl_val` | their evaluation, packages, overloading, operators, values |
| `perl_regex`, `perl_match`, `perl_format` | regular expressions; `sprintf`, `pack` |
| `perl_modules`, `perl_modtexts`, `lib/` | modules: in Loup, or in Perl (`tools/perl/gen_modtexts.py` makes the texts) |
| `perl_files` | files, directories and programs, for interpreters that are not trusted |
| `pl_spi` (in `source/pl`) | what PL/Tcl and PL/Perl share: subtransactions, prepared queries, rows |

`build/perlrun` runs programs (`--trusted`: under the operation mask); `tools/perl/compare.py` compares it with `perl`.

The operation mask of plperl (Opcode) is a flag of each built-in function: the parser refuses it with Perl's own text.

Differences from Perl 5.38:
- Missing: `DESTROY`, weak references (`weaken` does nothing), formats, smartmatch, indirect object syntax
  (`new Foo`), threads, sockets, modules that need C other than those in `perl_modules`.
- `fc`, `say`'s features and `state` are known without `use feature` in more places than Perl's.
- After a syntax error the messages that follow the first can differ.

Differences from upstream's PL/Perl:
- `plperl.on_init` runs when a session makes its first interpreter, not when the library is loaded.
- A running function can be cancelled, also by `statement_timeout`.

## PL/Python
`source/port/python/` is Python 3.12 after CPython's sources (licence in its `LICENSE.md`); `source/pl/plpython/` is upstream's
`plpy_*.c`.

| Files | Contents |
|---|---|
| `py_lex`, `py_parse`, `py_ast`, `py_scope`, `py_compile`, `py_code` | programs: from text to instructions of a machine with registers |
| `py_vm`, `py_resume`, `py_rt`, `py_make`, `py_attrs`, `py_generic`, `py_val` | their execution, generators and coroutines, classes, attributes, values |
| `py_num`, `py_text`, `py_codec`, `py_format`, `py_seq`, `py_dict`, `py_map`, `py_iter`, `py_memory` | the built-in types |
| `py_builtins`, `py_math`, `py_itertools`, `py_sre`, `py_re`, `py_misc`, `py_posix`, `py_tree`, `py_natives` | built-in functions and the modules that CPython has in C |
| `lib/`, `own/` | the library in Python: CPython's (`tools/python/vendor.py`), and replacements of modules in C |
| `pl_transform` (in `source/pl`) | the transforms of a function, for PL/Python and PL/Perl |

The library is installed in `share/python` (`tools/contrib/install_extensions.py`); each session has one interpreter.

`build/pyrun` runs programs; `tools/python/compare.py` compares it with `python3.12`.

Differences from CPython 3.12:
- No reference cycles are collected (a class made while a function runs keeps about 1 KB, a function that refers to
  itself its variables), `__del__` is not called and a weak reference keeps its object.
- Threads run to their end when they are started; no sockets, no processes, no `ctypes` and no modules that are
  compiled libraries (numpy and the like).
- The same program needs 3 to 6 times as long.

`json` is `py_json.loup` also with an indent, so the traceback of an error there has no lines of the library.

Cursors: upstream closes one when Python frees its object. Here `plpySweep` looks, after each call and before each new
cursor, which of the session's cursors only the session's list still has, by their counts of references.

Differences from upstream's PL/Python:
- A generator that a query leaves before its end (`LIMIT`) is dropped without running its `finally`.
- A running function can be cancelled, also by `statement_timeout`.

## Transforms
`contrib/{bool,hstore,jsonb}_plperl` and `contrib/{hstore,jsonb,ltree}_plpython`: their functions take and return values of the
language, so the handlers call the Loup function of the C symbol (`contrib/plperl_transforms.loup`,
`contrib/plpython_transforms.loup`). A transform with another C function is refused when it is used.
