# Wave 14u notes (cloud session, branch claude/upbeat-fermat-kkbd4s)

Fixes from the isolation suite and the regress runs of build ab873e1. **None of the items below ran in a native server
yet**; only the type check and unit tests did.

## Isolation suite on ab873e1
78 of the first 105 tests of the schedule are the same as upstream; the run stopped there (alter-table-4 hung on an output
leak). Never run: create-trigger, sequence-ddl, rowtypes-alter, async-notify and everything after them. Differing ones not
expected to be fixed: insert-conflict-specconflict, and a planner tie.

## What changed since
- Catalog row locks (`catalog/catrowlock.loup`, `access/table/catalog_lock.loup`): a writer of a pg_class / pg_database
  row waits for the other one, as GRANT and in-place updates do upstream.
- Versions of composite datums: a stored row of an older layout is deformed with that layout (attribute_version).
- Deferrable UNIQUE, PRIMARY KEY and EXCLUDE constraints: insertion only notes a possible conflict
  (`IndexTargets.recheck`), and `unique_key_recheck` (`commands/constraint.loup`) checks it at the end of the statement
  or the transaction. Before, a violation was raised at once and the internal triggers were missing.
- CREATE INDEX / REINDEX CONCURRENTLY: relations are pinned only around the build, so DROP INDEX in between works.
- Temporary schemas are emptied when a session ends; foreign key checks compare with the constraint's operators; ALTER
  INDEX on a table takes the table's lock.
- Statement output is freed after every statement, statement threads have 64 MB stacks.
- New built-ins: pg_get_wait_events, pg_config, to_ascii, pg_get_wal_resource_managers, inet_client/server_*,
  has_parameter_privilege, aclcontains and others. 2548 of the 3149 C functions exist.

## Known gaps
- CREATE INDEX in an open transaction keeps its pg_class tuple lock until commit. REINDEX CONCURRENTLY keeps the index OID.
- REPACK's loops take no lock after their commits; database locks are not taken.
- MultiXacts and clog are never truncated. SSI does not summarize.
- "more than one partition pending detach" is not reported.
