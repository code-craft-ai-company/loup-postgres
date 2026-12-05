# Upstream PostgreSQL 19.0 design documents

PostgreSQL keeps its internal design notes as README files next to the code they describe.
These are those files, converted to markdown by `tools/docs/convert_upstream_design.py`
(text unchanged). Read the one for a subsystem before implementing it in `source/`.
License: [COPYRIGHT.md](COPYRIGHT.md).

- [errcodes.md](errcodes.md) — every SQLSTATE, from `src/backend/utils/errcodes.txt`

## src/backend

- [src/backend/access/brin/README](src/backend/access/brin/README.md) — Block Range Indexes (BRIN)
- [src/backend/access/gin/README](src/backend/access/gin/README.md) — Gin for PostgreSQL
- [src/backend/access/gist/README](src/backend/access/gist/README.md) — GiST Indexing
- [src/backend/access/hash/README](src/backend/access/hash/README.md) — Hash Indexing
- [src/backend/access/heap/README.HOT](src/backend/access/heap/README.HOT.md) — Heap Only Tuples (HOT)
- [src/backend/access/heap/README.tuplock](src/backend/access/heap/README.tuplock.md) — Locking tuples
- [src/backend/access/nbtree/README](src/backend/access/nbtree/README.md) — Btree Indexing
- [src/backend/access/rmgrdesc/README](src/backend/access/rmgrdesc/README.md) — WAL resource manager description functions
- [src/backend/access/spgist/README](src/backend/access/spgist/README.md) — SP-GiST is an abbreviation of space-partitioned GiST.  It provides a
- [src/backend/access/transam/README](src/backend/access/transam/README.md) — The Transaction System
- [src/backend/access/transam/README.parallel](src/backend/access/transam/README.parallel.md) — Overview
- [src/backend/catalog/README.attver.md](src/backend/catalog/README.attver.md) — # Attribute versioning
- [src/backend/executor/README](src/backend/executor/README.md) — The Postgres Executor
- [src/backend/jit/README](src/backend/jit/README.md) — What is Just-in-Time Compilation?
- [src/backend/lib/README](src/backend/lib/README.md) — This directory contains a general purpose data structures, for use anywhere
- [src/backend/libpq/README.SSL](src/backend/libpq/README.SSL.md) — SSL
- [src/backend/nodes/README](src/backend/nodes/README.md) — Node Structures
- [src/backend/optimizer/README](src/backend/optimizer/README.md) — Optimizer
- [src/backend/optimizer/plan/README](src/backend/optimizer/plan/README.md) — Subselects
- [src/backend/parser/README](src/backend/parser/README.md) — Parser
- [src/backend/regex/README](src/backend/regex/README.md) — Implementation notes about Henry Spencer's regex library
- [src/backend/replication/README](src/backend/replication/README.md) — Walreceiver - libpqwalreceiver API
- [src/backend/snowball/README](src/backend/snowball/README.md) — Snowball-Based Stemming
- [src/backend/statistics/README](src/backend/statistics/README.md) — Extended statistics
- [src/backend/statistics/README.dependencies](src/backend/statistics/README.dependencies.md) — Soft functional dependencies
- [src/backend/statistics/README.mcv](src/backend/statistics/README.mcv.md) — MCV lists
- [src/backend/storage/aio/README.md](src/backend/storage/aio/README.md) — # Asynchronous & Direct IO
- [src/backend/storage/buffer/README](src/backend/storage/buffer/README.md) — Notes About Shared Buffer Access Rules
- [src/backend/storage/freespace/README](src/backend/storage/freespace/README.md) — Free Space Map
- [src/backend/storage/lmgr/README](src/backend/storage/lmgr/README.md) — Locking Overview
- [src/backend/storage/lmgr/README-SSI](src/backend/storage/lmgr/README-SSI.md) — Serializable Snapshot Isolation (SSI) and Predicate Locking
- [src/backend/storage/lmgr/README.barrier](src/backend/storage/lmgr/README.barrier.md) — Memory Barriers
- [src/backend/storage/page/README](src/backend/storage/page/README.md) — Checksums
- [src/backend/storage/smgr/README](src/backend/storage/smgr/README.md) — Storage Managers
- [src/backend/utils/fmgr/README](src/backend/utils/fmgr/README.md) — Function Manager
- [src/backend/utils/mb/README](src/backend/utils/mb/README.md) — Encodings
- [src/backend/utils/mb/conversion_procs/README.euc_jp](src/backend/utils/mb/conversion_procs/README.euc_jp.md) — ���������󥳡��ǥ����Ѵ��ؿ����ɲ���ˡ
- [src/backend/utils/misc/README](src/backend/utils/misc/README.md) — GUC Implementation Notes
- [src/backend/utils/mmgr/README](src/backend/utils/mmgr/README.md) — Memory Context System Design Overview
- [src/backend/utils/resowner/README](src/backend/utils/resowner/README.md) — Notes About Resource Owners

## src/bin

- [src/bin/pg_amcheck/README](src/bin/pg_amcheck/README.md) — pg_amcheck is a command-line tool for running the amcheck extension.
- [src/bin/pgevent/README](src/bin/pgevent/README.md) — pgevent

## src/common

- [src/common/unicode/README](src/common/unicode/README.md) — This directory contains tools to download new Unicode data files and

## src/include

- [src/include/catalog/README](src/include/catalog/README.md) — See <https://www.postgresql.org/docs/devel/bki.html> about the

## src/interfaces

- [src/interfaces/ecpg/README.dynSQL](src/interfaces/ecpg/README.dynSQL.md) — descriptor statements have the following shortcomings
- [src/interfaces/ecpg/preproc/README.parser](src/interfaces/ecpg/preproc/README.parser.md) — ECPG's grammar (preproc.y) is built by parse.pl from the
- [src/interfaces/ecpg/test/connect/README](src/interfaces/ecpg/test/connect/README.md) — Programs in this directory test all sorts of connections.
- [src/interfaces/libpq/README](src/interfaces/libpq/README.md) — This directory contains the C version of Libpq, the POSTGRES frontend library.
- [src/interfaces/libpq-oauth/README](src/interfaces/libpq-oauth/README.md) — libpq-oauth is an optional module implementing the Device Authorization flow for

## src/pl

- [src/pl/plperl/README](src/pl/plperl/README.md) — PL/Perl allows you to write PostgreSQL functions and procedures in

## src/port

- [src/port/README](src/port/README.md) — libpgport

## src/test

- [src/test/README](src/test/README.md) — PostgreSQL tests
- [src/test/authentication/README](src/test/authentication/README.md) — Regression tests for authentication
- [src/test/icu/README](src/test/icu/README.md) — Regression tests for ICU functionality
- [src/test/isolation/README](src/test/isolation/README.md) — Isolation tests
- [src/test/kerberos/README](src/test/kerberos/README.md) — Tests for Kerberos/GSSAPI functionality
- [src/test/ldap/README](src/test/ldap/README.md) — Tests for LDAP functionality
- [src/test/locale/README](src/test/locale/README.md) — Locales
- [src/test/locale/de_DE.ISO8859-1/README](src/test/locale/de_DE.ISO8859-1/README.md) — de_DE.ISO-8859-1 (German) locale test.
- [src/test/locale/gr_GR.ISO8859-7/README](src/test/locale/gr_GR.ISO8859-7/README.md) — gr_GR.ISO8859-7 (Greek) locale test.
- [src/test/locale/koi8-to-win1251/README](src/test/locale/koi8-to-win1251/README.md) — koi8-to-win1251 test. The database should be created in koi8 (createdb -E koi8),
- [src/test/mb/README](src/test/mb/README.md) — README for multibyte regression test
- [src/test/modules/README](src/test/modules/README.md) — Test extensions and libraries
- [src/test/modules/dummy_index_am/README](src/test/modules/dummy_index_am/README.md) — Dummy Index AM
- [src/test/modules/dummy_seclabel/README](src/test/modules/dummy_seclabel/README.md) — The dummy_seclabel module exists only to support regression testing of
- [src/test/modules/libpq_pipeline/README](src/test/modules/libpq_pipeline/README.md) — Test programs and libraries for libpq
- [src/test/modules/oauth_validator/README](src/test/modules/oauth_validator/README.md) — Test programs and libraries for OAuth
- [src/test/modules/plsample/README](src/test/modules/plsample/README.md) — PL/Sample
- [src/test/modules/spgist_name_ops/README](src/test/modules/spgist_name_ops/README.md) — spgist_name_ops implements an SP-GiST operator class that indexes
- [src/test/modules/test_bloomfilter/README](src/test/modules/test_bloomfilter/README.md) — test_bloomfilter overview
- [src/test/modules/test_cplusplusext/README](src/test/modules/test_cplusplusext/README.md) — test_cplusplusext - Test C++ Extension Compatibility
- [src/test/modules/test_custom_types/README](src/test/modules/test_custom_types/README.md) — test_custom_types
- [src/test/modules/test_ddl_deparse/README](src/test/modules/test_ddl_deparse/README.md) — test_ddl_deparse is an example of how to use the pg_ddl_command datatype.
- [src/test/modules/test_ginpostinglist/README](src/test/modules/test_ginpostinglist/README.md) — test_ginpostinglist contains unit tests for the GIN posting list code in
- [src/test/modules/test_integerset/README](src/test/modules/test_integerset/README.md) — test_integerset contains unit tests for testing the integer set implementation
- [src/test/modules/test_json_parser/README](src/test/modules/test_json_parser/README.md) — Module `test_json_parser`
- [src/test/modules/test_misc/README](src/test/modules/test_misc/README.md) — This directory doesn't actually contain any extension module.
- [src/test/modules/test_oat_hooks/README](src/test/modules/test_oat_hooks/README.md) — OVERVIEW
- [src/test/modules/test_parser/README](src/test/modules/test_parser/README.md) — test_parser is an example of a custom parser for full-text
- [src/test/modules/test_pg_dump/README](src/test/modules/test_pg_dump/README.md) — test_pg_dump is an extension explicitly to test pg_dump when
- [src/test/modules/test_predtest/README](src/test/modules/test_predtest/README.md) — test_predtest is a module for checking the correctness of the optimizer's
- [src/test/modules/test_rbtree/README](src/test/modules/test_rbtree/README.md) — test_rbtree is a test module for checking the correctness of red-black
- [src/test/modules/test_regex/README](src/test/modules/test_regex/README.md) — test_regex is a module for testing the regular expression package.
- [src/test/modules/test_rls_hooks/README](src/test/modules/test_rls_hooks/README.md) — test_rls_hooks is an example of how to use the hooks provided for RLS to
- [src/test/modules/test_saslprep/README](src/test/modules/test_saslprep/README.md) — Tests for SASLprep
- [src/test/modules/test_shm_mq/README](src/test/modules/test_shm_mq/README.md) — test_shm_mq is an example of how to use dynamic shared memory
- [src/test/modules/unsafe_tests/README](src/test/modules/unsafe_tests/README.md) — This directory doesn't actually contain any extension module.
- [src/test/modules/xid_wraparound/README](src/test/modules/xid_wraparound/README.md) — This module contains tests for XID wraparound. The tests use two
- [src/test/perl/README](src/test/perl/README.md) — Perl-based TAP tests
- [src/test/postmaster/README](src/test/postmaster/README.md) — Regression tests for postmaster
- [src/test/recovery/README](src/test/recovery/README.md) — Regression tests for recovery and replication
- [src/test/regress/README](src/test/regress/README.md) — Documentation concerning how to run these regression tests and interpret
- [src/test/ssl/README](src/test/ssl/README.md) — SSL regression tests
- [src/test/subscription/README](src/test/subscription/README.md) — Regression tests for subscription/logical replication

## src/timezone

- [src/timezone/README](src/timezone/README.md) — This is a PostgreSQL adapted version of the IANA timezone library from
- [src/timezone/tznames/README](src/timezone/tznames/README.md) — tznames

## src/tools

- [src/tools/ci/README](src/tools/ci/README.md) — Postgres Continuous Integration (CI)
- [src/tools/ifaddrs/README](src/tools/ifaddrs/README.md) — test_ifaddrs
- [src/tools/pg_bsd_indent/README](src/tools/pg_bsd_indent/README.md) — This is a lightly modified version of the "indent" program maintained
- [src/tools/pginclude/README](src/tools/pginclude/README.md) — This directory contains some scripts and information for managing
- [src/tools/pgindent/README](src/tools/pgindent/README.md) — pgindent'ing the PostgreSQL source tree

## src/tutorial

- [src/tutorial/README](src/tutorial/README.md) — tutorial

## contrib/README

- [contrib/README](contrib/README.md) — The PostgreSQL contrib tree

## contrib/pg_plan_advice

- [contrib/pg_plan_advice/README](contrib/pg_plan_advice/README.md) — contrib/pg_plan_advice/README

## contrib/start-scripts

- [contrib/start-scripts/macos/README](contrib/start-scripts/macos/README.md) — To make macOS automatically launch your PostgreSQL server at system start,
