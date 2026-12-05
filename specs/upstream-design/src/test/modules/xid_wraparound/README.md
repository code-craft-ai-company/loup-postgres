# src/test/modules/xid_wraparound/README

> Upstream PostgreSQL 19.0 design document `src/test/modules/xid_wraparound/README`, converted to markdown without rewording (code and diagrams in fenced blocks).

This module contains tests for XID wraparound. The tests use two
helper functions to quickly consume lots of XIDs, to reach XID
wraparound faster.
