# A module's list passed as an argument may be a copy that is freed after the call

Loup main 082df382cb (after 1.36.2), `loup build --runtime libos`, 29 Dec 2026. Seen in the server only.

`elementsOf(SHA_CONSTANTS)` gives the address of a list's elements to an `asm` function. In small programs the list
itself is passed. In the server a temporary copy is made, passed, and freed when `elementsOf` returns, so the address
points into freed memory. SHA-256 with the processor's instructions read wrong constants.

It is no miscompile: nothing says that the caller sees the list itself. But it costs a copy on every such call where a
borrow would do, and only large programs show it.

**Asked:** pass a module variable's list as a borrow, as the small program does, when the callee does not change it.

**What we do:** constants that vector code reads lie in memory of their own (`fixedWords`, source/port/list_memory.loup).
