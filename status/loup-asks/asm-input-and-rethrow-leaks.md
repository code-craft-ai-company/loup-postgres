# Native leaks found with b59 (2026-12-30): a list given to `asm`, a conditional rethrow, a base method that only throws

## 1. A list passed to a function whose `asm` block reads it was never freed — fixed

`func addressOf(xs: list[int]): int { asm { .. in: "rdi" = xs } }`: the parameter counted as kept (an `asm` use was not
among the uses that only borrow), so every caller, and every function that handed its own parameter on, gave its list
away and nobody freed it. Here: `rawBytes` / `rawTextOf` (the block copy between text and bytes), SHA-256, CRC, AES-GCM;
every text column of 16 bytes or more that the server sent lost its byte list.
Fix (both compilers): an `asm` block that calls no code only reads its inputs. Test `memory/asm_input_lent`.

## 2. `catch (E as e) { if (c) { throw e; } .. }` leaked `e` when `c` was false — fixed

The `throw` recorded `e` as moved out for the whole function, not only for its own path. Every error a PL/pgSQL
`EXCEPTION` block handled was lost (1.1 to 2 KB). The same rule moved the count of a binding made outside the `try`
it was thrown in (`let x = E(); try { throw x; } catch ..`), a use after free when `x` was used again.
Fix (both compilers): as `return` does, the mark goes back after the throw; a binding that outlives the handler keeps
its count and the error in flight takes its own. Test `memory/throw_on_one_path`.

## 3. `Option[string]` answered by an overriding method, when the base method only throws — open

```
class Sess { pub func text(i: int): string? { throw RuntimeError("no"); } }
class Real : Sess { override pub func text(i: int): string? { return Some("number " + i.to_string()); } }
match s.text(i) { Some(r) => { .. } None => {} }     # s: Sess holding a Real: the text is never freed
```

loup-llvm only (Stage0 frees it). A function that never returns holds "returns-owned" vacuously, a method does not
("a call of a base class's method that only throws runs an override", codegen_llvm.loup near 45349), so the call through
the base class is not known to hand its text over. It could ask the overriding methods instead.
Way around: let the base method return a call of a function that throws: `return noText(e);` with
`func noText(e: PgError): string? { throw e; }` (backend.utils.fmgr.fmgrsession).
