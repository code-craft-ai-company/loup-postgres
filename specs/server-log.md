# The server log (E01.14, E01.15)

Upstream: `utils/error/elog.c`, `csvlog.c`, `jsonlog.c`, `postmaster/syslogger.c`, `tcop/postgres.c`,
`tcop/backend_startup.c`.

| Part | Module |
|---|---|
| `log_line_prefix`, the stderr, CSV and JSON formats, level comparison | `backend/utils/error/log_format.loup` (no I/O) |
| thresholds, destinations, the server's own messages | `backend/utils/error/server_log.loup` |
| log files: names, `current_logfiles`, rotation by age, size and request | `backend/postmaster/syslogger.loup` |
| a session's entries: `log_statement`, `log_duration`, `log_min_duration_*`, sampling, connection lines | `backend/tcop/session_log.loup` |
| `strftime` patterns of `log_filename` and `%t`/`%m` | `timezone/strftime.loup` |
| the client's address (`getpeername`) | `port/peer_sys.loup` |

- An error or notice reaches the log where the session sends it to the client (`recoverFromError`, `flushNotices`), so an
  error that PL/pgSQL or a savepoint handles is not logged, as upstream.
- `LogProc` stands for the globals a backend's log lines show (pid, user, database, ps display, virtual and real
  transaction id, `debug_query_string`). The pids are the sessions' virtual ones, also in `%c` and `%p`.
- The collector is no process of its own: entries are appended to the files directly, and the postmaster's loop (every
  100 ms) does the rotation. `pg_rotate_logfile()` and `pg_ctl logrotate` (SIGUSR1) set a flag for it.
- Before the settings exist, messages go to stderr without a prefix.

Not done: `log_destination = syslog`; `log_parameter_max_length_on_error`; `log_lock_waits`, `log_temp_files`,
`log_autovacuum_min_duration`, `log_replication_commands`, `log_*_stats`, `log_hostname`; the
log's `DETAIL: Signal sent by PID ...` of a terminated session; `%P` (no parallel workers) and `%Q` (query ids).

Tests: `tests/unit/error/log_format_test.lpscr` (entries a PostgreSQL 19.0 server wrote, in all three formats),
`tests/unit/tcop/session_log_test.lpscr` (which entries a session's statements produce),
`tests/unit/postmaster/syslogger_test.lpscr`, `tests/unit/timezone/strftime_test.lpscr`.
