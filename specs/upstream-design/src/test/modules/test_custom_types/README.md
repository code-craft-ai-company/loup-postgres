# src/test/modules/test_custom_types/README

> Upstream PostgreSQL 19.0 design document `src/test/modules/test_custom_types/README`, converted to markdown without rewording (code and diagrams in fenced blocks).

test_custom_types
=================

This module contains a set of custom data types, with some of the following
patterns:

```text
- typanalyze function registered to a custom type, returning false.
- typanalyze function registered to a custom type, registering invalid stats
  data.
- typanalyze function registered to a custom type, returning false when
  given a stats target.
- typanalyze function registered to a custom type, returning false on its
  second call with a stats target.
```
