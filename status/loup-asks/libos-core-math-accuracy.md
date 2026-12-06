# `core.math` on the libOS lane is not glibc-accurate, and is badly wrong at the edges (Loup 1.36.0)

Under `loup run` / `loup test`, `core.math`'s transcendental functions return the host libm's results,
which match glibc 2.43 bit for bit (the exception is `pow` with an integer exponent; see core-math-pow.md).
In a native `loup build --runtime libos` binary they are pure-Loup approximations instead. PostgreSQL's
float8 functions return glibc's results byte for byte, so a native server built on `core.math` would
print different last digits. For large arguments and tiny ones it would print plainly wrong values.

Measured with 143 inputs per function (0.1 ... 1e300, random values in [-10, 10] and in 1e-10 ... 1e10,
domain-restricted per function). Each result is compared against glibc 2.43 (Python's `math`), as bit
patterns:

| function | cases | differ from glibc | max ulp | worst cases |
|---|---|---|---|---|
| sin | 143 | 66 | huge | sin(1e22) = 3.8e+110, sin(1e300) = NaN; sin(pi) = 1.224646799076922e-16 (glibc 1.2246467991473532e-16) |
| cos | 143 | 68 | huge | cos(1e22) = 3.5e+106, cos(1e300) = NaN |
| tan | 143 | 74 | huge | tan(1e22) = 10787.89, tan(1e300) = NaN |
| asin | 45 | 13 | 2 | |
| acos | 45 | 11 | 1 | |
| atan | 143 | 43 | 2 | |
| exp | 117 | 62 | 3 | |
| log | 110 | 26 | 1 | |
| log10 | 110 | 80 | 3 | |
| sqrt | 110 | 0 | 0 | but sqrt(DBL_MAX) is 1 ulp high (6,010-case run) |
| cbrt | 143 | 76 | 2 | |
| sinh | 117 | 92 | huge | sinh(1e-300) = 0, sinh(1e-8) = 9.999999883714139e-09 |
| cosh | 117 | 55 | 3 | |
| tanh | 143 | 59 | huge | tanh(1e-300) = 0, tanh(1e-8) = 1.0000000061269894e-08 |
| pow | 7 | 4 | 3 | (non-integer exponents) |

Repro: any native program calling `core.math.sin(1e22)` prints `3.8130258138335485e+110`; under `loup run`
it prints `-0.8522008497671888`. The generator and comparison scripts are in the float worktree scratch
(`acc/gen.py core.math` writes `main.loup` and `want.txt`; `acc/cmp.py want.txt <output>` builds the table).

Ask: link the libOS lane against a correctly rounded or glibc-equivalent libm (CORE-MATH, or the ARM
optimized-routines code that glibc uses for exp/log/pow/sin/cos). At least do proper range reduction
(Payne-Hanek) for sin/cos/tan and use the small-argument paths of sinh/tanh.

Effect on loup-postgresql: `source/port/libm.loup` routes every math call through one module.
- `sqrt` is corrected there to the correctly rounded result on both lanes (residual check).
- Integer-exponent `pow` is computed there.
- The other functions inherit the libOS lane's error. The generated unit tests run under the interpreter
  and pass. Built natively, `generated_float_math_test` shows 734 mismatches out of 4,316, all in these
  functions or in musl ports that call `exp`/`log`. None are in `sqrt` or integer-exponent `pow`. The other generated float tests (input, output, operators, casts, regress bit patterns)
  pass natively with 0 mismatches.
- numeric (E09.3) uses float `log10` only for estimates that upstream truncates to int (result weights, the
  working precision of ln/log/power). Natively `log10(10)` is 0.9999999999999998 and `log10(100)`
  1.9999999999999996, which truncate one too low: 125 of the 27,657 native numeric cases printed one digit
  too many. numeric.loup now takes those estimates exactly (`ilog10` on integer digits, `log10_est` exact at
  powers of ten); the native numeric check (`tools/numeric_native_check.sh`) passes all cases.
