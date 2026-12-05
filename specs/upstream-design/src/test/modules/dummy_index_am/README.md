# src/test/modules/dummy_index_am/README

> Upstream PostgreSQL 19.0 design document `src/test/modules/dummy_index_am/README`, converted to markdown without rewording (code and diagrams in fenced blocks).

Dummy Index AM
==============

Dummy index AM is a module for testing any facility usable by an index
access method, whose code is kept a maximum simple.

This includes tests for all relation option types:
- boolean &amp; ternary
- enum
- integer
- real
- strings (with and without NULL as default)
