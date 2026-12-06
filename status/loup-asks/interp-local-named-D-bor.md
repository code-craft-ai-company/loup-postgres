# Interpreter: `D | H` on a local named `D` fails with "unsupported intrinsic or unknown function 'D.op_bor'"

Loup 1.36.0, `loup test` / `loup run` (interpreter). In source/backend/utils/adt/timestamp.loup (functions
intervaltypmodin/out, AdjustIntervalForTypmod), locals `let D = INTERVAL_MASK(DAY); let H = ...;` and then
`r == (D | H)` throw `unsupported intrinsic or unknown function 'D.op_bor'`: the interpreter resolves `D` in
`D | H` as a type and looks for an operator method on it. The sibling locals Y, M, H, N, S work, and a
stand-alone script with `let D = 8; let H = 1024; return D | H;` works too, so something in the module's import
graph makes `D` resolve as a type name. Not isolated further.

Workaround: the locals are named `Dd`. Found when merging E09.7 (the generated interval tests failed with
296 + 192 + 18 cases).
