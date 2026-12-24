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
- `VACUUM`, `ANALYZE` and index builds do not call it yet: they keep the server busy until they are done, or until they
  wait.
- What upstream keeps in variables of the backend process is kept per backend here, by `MyProc().pid`.
