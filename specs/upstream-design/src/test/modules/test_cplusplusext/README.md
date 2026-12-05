# src/test/modules/test_cplusplusext/README

> Upstream PostgreSQL 19.0 design document `src/test/modules/test_cplusplusext/README`, converted to markdown without rewording (code and diagrams in fenced blocks).

test_cplusplusext - Test C++ Extension Compatibility
====================================================

This test module verifies that PostgreSQL headers and macros work
correctly when compiled with a C++ compiler.

While PostgreSQL already tests that headers are syntactically valid
C++ using headerscheck, the macros defined in those headers might
still expand to invalid C++ code.  This module catches such issues by
actually compiling and running an extension that's written in C++.
