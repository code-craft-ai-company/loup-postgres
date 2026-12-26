# Sessions on one thread

Upstream has a process per connection. This server has one process with one thread, so a session runs only when the
others let it.

- Each statement runs on its own stack (`source/backend/tcop/statement_stack.loup`). When it has to wait (a lock,
  `pg_sleep`, a latch), the stack stays as it is and the other sessions go on.
- A statement that computes gives way too. `CHECK_FOR_INTERRUPTS()`
  (`source/backend/utils/init/interrupts.loup`) looks at the clock about once a millisecond; after 20 ms the other
  sessions run, then the statement looks for a cancel request, a termination and the end of `statement_timeout` and the
  other timeouts. The calls stand where upstream has them: for every row a plan node returns, every row a scan
  filters out, every sort comparison, every row of a function in FROM, every PL/pgSQL statement.
- `VACUUM` gives way at every page of the table, `ANALYZE` at every page and row of the sample, `CREATE INDEX` at every
  page read and every tuple written. A pass over an index that removes entries does not: these passes read the index in
  physical order and rely on no page being split behind them (upstream has vacuum cycle IDs and page-level protocols
  for that).
- Code that must know whether others ran compares `lockBackend(pid).sleeps` before and after.
- What upstream keeps in variables of the backend process is kept per backend here, by `MyProc().pid`.
- Messages for the client wait in the statement's `OutBuffer` (`tcop/simple_query.loup`) and are sent when there are
  8 kB of them, when one of them is a report, and at the end. Until the client takes them, the other sessions run. In
  the extended protocol replies are kept in the connection (`libpq/pqcomm.loup`) until Sync, Flush, a report or 8 kB.
- A client that is gone is noticed when a send fails or, with `client_connection_check_interval`, by asking the socket.
  The statement then ends with "connection to client lost" (08006), as upstream's ProcessInterrupts does.
- What functions without a session read (`quote_all_identifiers`, `array_nulls`, `debug_print_*`,
  `extra_float_digits`) are globals of the running statement: `tcop/statement_state.loup` saves and restores them
  around waits.
