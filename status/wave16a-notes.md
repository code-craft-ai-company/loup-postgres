# Wave 16a: PL/Tcl (2027-01-01, cloud session, branch claude/upbeat-fermat-kkbd4s)

- E16.1: specs/procedural-languages.md. E16.4: PL/Tcl and PL/TclU, the Tcl interpreter in source/port/tcl, the handler in
  source/pl/tcl. What is missing of Tcl is listed in the spec.
- To compare: `tools/build_tools.sh tclsh; python3 tools/tcl/compare.py tools/tcl/cases/NAME.tcl` (needs tclsh8.6; `--short`
  for clock.tcl). Known differences: 4 of 284 in binary (uuencode of malformed text), 6 of 38 in interp (errorInfo that the
  comparison itself leaves), 14 of 1526 in clock (years before Christ, dates beyond 32 bits, Tcl's own %Q scan), 38 of 686
  in strings, 4 of 586 in control, 6 of 406 in misc, 14 of 242 in procs.
- The suite of upstream: extension pltcl in the database, then pg_regress with --inputdir=src/pl/tcl.
- PL/pgSQL, found on the way: EXECUTE of several statements runs them one by one; PG_EXCEPTION_CONTEXT has the callers.
- Slow spot: `dict set` copies the dictionary each time.
- Next: E16.3 PL/Perl, E16.2 PL/Python, E16.5 transforms.
