# Wave 16b: PL/Perl (2027-01-01, cloud session, branch claude/upbeat-fermat-kkbd4s)

- E16.3: PL/Perl and PL/PerlU: the interpreter in source/port/perl, the handler in source/pl/plperl, what it shares with
  PL/Tcl in source/pl/pl_spi.loup. What is missing of Perl is listed in specs/procedural-languages.md.
- To compare: `tools/build_tools.sh perlrun; python3 tools/perl/compare.py tools/perl/cases/NAME.pl` (needs perl 5.38).
  Known differences: 1 of 20 in regex, 1 of 8 in text, 5 of 8 in warnings, 1 of 1 in syntax (the messages after the
  first error).
- Unit test: tests/unit/pl/perl_test.lpscr.
- The interpreter is 5 to 40 times slower than perl; not tuned yet.
- Next: E16.2 PL/Python, E16.5 transforms.
