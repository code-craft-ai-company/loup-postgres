# Wave 16c: PL/Python and the transforms (2027-01-01, cloud session, branch claude/upbeat-fermat-kkbd4s)

- E16.2: PL/Python: the interpreter in source/port/python (Python 3.12), the handler in source/pl/plpython; design and
  differences in specs/procedural-languages.md. Python's library is installed in share/python
  (`tools/contrib/install_extensions.py DIR`).
- E16.5: source/contrib/{bool,hstore,jsonb}_plperl and {hstore,jsonb,ltree}_plpython.
- To compare: `tools/build_tools.sh pyrun; python3 tools/python/compare.py tools/python/cases/NAME.py` (needs
  python3.12). Unit test: tests/unit/pl/python_test.lpscr.
- A name that the standard library calls on its own values (`toInt`) kept lists of Datum from being released:
  status/loup-asks/may-write-field-named-like-a-method.md; after a server build run tools/leakcheck/unfreed_types.sh.
- PL/Perl got what the transform suites showed: whole numbers in fractions, `$|` of each file handle, `*glob{THING}`,
  Data::Dumper's quotes.
- Left: of CPython's own tests some of test_patma, test_syntax and test_typing; the messages after a syntax error.
