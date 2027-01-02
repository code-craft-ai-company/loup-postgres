# Building the server with loup's main of 2027-01-02

Two things stand in the way; neither comes from the two speed changes merged that day (main without them does the same).

1. Two modules that each have a module-level dict of the same name (`NAMED` in perl_names and py_lex, `ZONES` in tcl_zones
   and tcl_getdate): loup-llvm stops with E-CODEGEN-UNHANDLED-METHOD (`set`, `clear`). Fixed on loup's branch
   `claude/upbeat-fermat-kkbd4s` by 951383ff8d, with the test `lang/colliding_global_lists`; not on main.
2. The stack check of loup#2367 takes the limit of the thread's own stack. A statement runs on a stack of its own
   (`backend/tcop/statement_stack.loup`), which lies below it: the first function that can recurse raises
   StackOverflowError and the server ends with an illegal instruction. The limit has to be set when the stack is switched.
   For a test: `ulimit -Ss 128849018880` before the server starts puts the limit below every stack.

With 1 fixed and the `ulimit` of 2 all 243 regression tests pass.
