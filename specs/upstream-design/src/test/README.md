# src/test/README

> Upstream PostgreSQL 19.0 design document `src/test/README`, converted to markdown without rewording (code and diagrams in fenced blocks).

PostgreSQL tests
================

This directory contains a variety of test infrastructure as well as some of the
tests in PostgreSQL. Not all tests are here -- in particular, there are more in
individual contrib/ modules and in src/bin.

Not all these tests get run by "make check". Check src/test/Makefile to see
which tests get run automatically.

```text
authentication/
  Tests for authentication (but see also below)
```

```text
examples/
  Demonstration programs for libpq that double as regression tests via
  "make check"
```

```text
isolation/
  Tests for concurrent behavior at the SQL level
```

```text
kerberos/
  Tests for Kerberos/GSSAPI authentication and encryption
```

```text
ldap/
  Tests for LDAP-based authentication
```

```text
locale/
  Sanity checks for locale data, encodings, etc
```

```text
mb/
  Tests for multibyte encoding (UTF-8) support
```

```text
modules/
  Extensions used only or mainly for test purposes, generally not suitable
  for installing in production databases
```

```text
perl/
  Infrastructure for Perl-based TAP tests
```

```text
recovery/
  Test suite for recovery and replication
```

```text
regress/
  PostgreSQL's main regression test suite, pg_regress
```

```text
ssl/
  Tests to exercise and verify SSL certificate handling
```

```text
subscription/
  Tests for logical replication
```
