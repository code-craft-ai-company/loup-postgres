# Native: the defaults of a function that is renamed are not found

Found on Loup 1.36.1 (2026-12-26), libOS lane.

Two modules of a program each have a top-level function `say`; the one in `a.loup` has default arguments.

```loup
# a.loup
func say(message: string, line: int, code: string = "00000"): void { ... }
pub func work(): void { say("hello", 1); }

# b.loup
func say(message: string): void { ... }
```

`loup build --runtime libos` renames `a.loup`'s to `__q125_say`, and its call sites then name `__q125_say$default$2`, which
does not exist: `the name resolves to no function, intrinsic, extern or function value on this lane (loup#1025)`.
`loup check` and `loup test` accept the program.

Asked for: the thunks of the defaults renamed with their function.

Here: `tools/lint/default_arg_names.py` finds such functions.
