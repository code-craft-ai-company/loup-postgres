<a id="xplang"></a>

# Procedural Languages

PostgreSQL allows user-defined functions to be written in other languages besides SQL and C. These other languages are generically called *procedural languages* (PLs). For a function written in a procedural language, the database server has no built-in knowledge about how to interpret the function's source text. Instead, the task is passed to a special handler that knows the details of the language. The handler could either do all the work of parsing, syntax analysis, execution, etc. itself, or it could serve as “glue” between PostgreSQL and an existing implementation of a programming language. The handler itself is a C language function compiled into a shared object and loaded on demand, just like any other C function.

There are currently four procedural languages available in the standard PostgreSQL distribution: PL/pgSQL ([PL/pgSQL — SQL Procedural Language](../plpgsql/README.md)), PL/Tcl ([PL/Tcl — Tcl Procedural Language](../pltcl/README.md)), PL/Perl ([PL/Perl — Perl Procedural Language](../plperl/README.md)), and PL/Python ([PL/Python — Python Procedural Language](../plpython/README.md)). There are additional procedural languages available that are not included in the core distribution. [External Projects](../../appendixes/external-projects/README.md) has information about finding them. In addition other languages can be defined by users; the basics of developing a new procedural language are covered in [Writing a Procedural Language Handler](../../internals/plhandler/README.md).


## Contents

- [Installing Procedural Languages](xplang-install.md)
