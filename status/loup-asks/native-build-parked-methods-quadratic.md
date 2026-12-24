# loup-llvm: the libOS-only refusal's walk adds the same method to a growing list for every virtual call (Loup 1.36.1)

A native build of the server (`loup build --runtime libos`, Loup 1.36.1) spends a large part of its time in one
function, `rta_pend` (`compiler/loup_llvm/codegen_llvm.loup`). Stack samples of `loup-llvm`, taken minutes apart, all
showed `emit_llvm_ir_sections_lib` > `reachable_functions_rooted` > `reachable_from_worklist` > `rta_pend`; in one
second it was called about 430 times, 2 ms a call, with the same few method names in turn.

`rta_pend` parks a method that a dispatch by name asked for until its class is constructed. It does so once for every
reachable virtual call and every class nobody has constructed so far, without looking whether the method is parked
already, and each time it copies the class's list (a list read from a dict is a value). The work grows with the square of
the number of virtual calls.

The walk's result is only used as a set (`lcalled`, `bcalled`), so parking a method once is enough:

```loup
        let l: list[string] = pending[c];
        if (l.contains(fname)) { return; }
        l.push(fname);
```

With this and two smaller changes of the same kind, the native build of the server went from 7,071 seconds to between 2,046
and 2,118 (4 cores, 16 GB, December 2026).
