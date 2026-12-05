<a id="plperl"></a>

# PL/Perl — Perl Procedural Language

PL/Perl is a loadable procedural language that enables you to write PostgreSQL functions and procedures in the [Perl programming language](https://www.perl.org).

The main advantage to using PL/Perl is that this allows use, within stored functions and procedures, of the manyfold “string munging” operators and functions available for Perl. Parsing complex strings might be easier using Perl than it is with the string functions and control structures provided in PL/pgSQL.

To install PL/Perl in a particular database, use `CREATE EXTENSION plperl`.

> [!TIP]
> If a language is installed into `template1`, all subsequently created databases will have the language installed automatically.

> [!NOTE]
> Users of source packages must specially enable the build of PL/Perl during the installation process. (Refer to [Installation from Source Code](../../admin/installation/README.md) for more information.) Users of binary packages might find PL/Perl in a separate subpackage.


## Contents

- [PL/Perl Functions and Arguments](plperl-funcs.md)
- [Data Values in PL/Perl](plperl-data.md)
- [Built-in Functions](plperl-builtins.md)
- [Global Values in PL/Perl](plperl-global.md)
- [Trusted and Untrusted PL/Perl](plperl-trusted.md)
- [PL/Perl Triggers](plperl-triggers.md)
- [PL/Perl Event Triggers](plperl-event-triggers.md)
- [PL/Perl Under the Hood](plperl-under-the-hood.md)
