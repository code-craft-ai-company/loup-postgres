# Wave 15a: server log, archiving and recovery, tools (cloud session, branch claude/upbeat-fermat-kkbd4s)

## Contents
- E01.14, E01.15: server log (specs/server-log.md).
- E06.5: archiving, `pg_backup_start` / `pg_backup_stop`, point-in-time recovery, timelines (specs/persistence.md).
- E14.4, first part: `pg_archivecleanup`, `pg_controldata`; `tools/build_tools.sh` builds them in seconds.
  Compared with upstream's binaries: tests/native/pg_archivecleanup.sh (37 runs, identical); pg_controldata's option
  handling and the report (one line differs: our REDO location is the checkpoint's own).
- `tools/sysprobe.sh`: run it after a change to source/port/*_sys.loup. It found that every failing system call threw
  (`uint64 as int` overflows for negative results) and gave the form of a byte store loup-llbe takes
  (`mov byte ptr [rdi], sil`).

## To verify with a build
- `initdb`, start with `-D`, `kill -9` and restart, archiving with `cp`, recovery to a target, the server log against
  the reference, authentication with psql.

## Left of E14.4
- pg_resetwal, pg_checksums, pg_waldump, pg_walsummary (needs E06.6).
