# `core.math` on the libOS lane is not glibc-accurate, and is badly wrong at the edges (Loup 1.36.0)

Status: worked around in loup-postgresql. `source/port/libm.loup` no longer calls `core.math` (see
"Workaround" below). The report and the ask still stand.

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
it prints `-0.8522008497671888`.

Ask: link the libOS lane against a correctly rounded or glibc-equivalent libm (CORE-MATH, or the ARM
optimized-routines code that glibc uses for exp/log/pow/sin/cos). At least do proper range reduction
(Payne-Hanek) for sin/cos/tan and use the small-argument paths of sinh/tanh. Also give it an fma
(`fma.md`) and a hardware sqrt (`core.math.sqrt` takes ~66 ns natively).

## Workaround in loup-postgresql

Every function float.c uses is now pure Loup in `source/port/`, behind the single entry point
`port/libm.loup`. The two lanes give the same bits. Origins and licences are in
`source/port/LICENSES.md`; no glibc (LGPL) code is ported.

- Where glibc 2.43 runs code with a permissive origin, that code is ported, so the result is glibc's.
  The fused operations sit where GCC's `-mfma` build of glibc fuses them, using an exact software fma
  (`port/libm_fp.loup`).
- Where glibc runs its own LGPL code, a correctly rounded CORE-MATH port stands in. It agrees with glibc
  wherever glibc rounds correctly.

Results through `port.libm`, compared with the system glibc 2.43 (x86-64, FMA). The corpus per function
was about 1e6 random inputs from 8 classes plus specials; CORE-MATH's `.wc` worst cases were run where
noted. The interpreted run used 3,000+ inputs per function and was byte-identical to native for every
function.

| function | source | differ from glibc (native = interpreted) | ns/call native (glibc) |
|---|---|---|---|
| exp, log, pow | ARM optimized-routines (glibc's algorithm) | 0 | 363 (13), 331 (8), 915 (22) |
| log10, sinh, cosh, tanh | fdlibm over exp/log/expm1 (glibc's algorithm) | 0 | 394 (16), 401 (20), 366 (16), 428 (58) |
| sqrt | core.math + exact residual correction | 0 | 151 (4) |
| asinh, acosh, atanh | CORE-MATH (also glibc's) | 0, worst cases too | 714 (59), 841 (54), 973 (40) |
| erf, erfc | CORE-MATH (also glibc's) | 0, all .wc | 554 (37), 1165 (89) |
| lgamma, tgamma | CORE-MATH (also glibc's) | 0, worst cases too | 2676 (59), 5024 (239) |
| sin, cos, tan | CORE-MATH (glibc: IBM, LGPL) | 0.12%, 0.11%, 0.20% (1 ulp) | 202 (23), 184 (22), 825 (24) |
| asin, acos, atan, atan2 | CORE-MATH (glibc: IBM, LGPL) | 0.03%, 0.01%, 0.04%, 0.03% (1 ulp) | 221 (20), 202 (25), 145 (16), 146 (36) |
| cbrt | CORE-MATH (glibc: its own cbrt, LGPL) | 51% (up to 3 ulp) | 151 (25) |

## What remains

- cbrt: glibc's cbrt is not correctly rounded (up to 3 ulp off on random inputs) and cannot be ported
  (LGPL). Its last digits differ from the reference server on about half of all arguments. The generated
  test `generated_float_math_test` accepts dcbrt within 3 ulp (41 of 89 cases differ, by 1-2 ulp).
- sin, cos, tan, asin, acos, atan, atan2: glibc's IBM code misrounds about 0.01-0.2% of arguments,
  where we give the correctly rounded result. None of the 89-case generated corpus hits one; the
  derived functions (sind, cosd, cot, ...) also match exactly there.
- atan2: CORE-MATH's own C code gives up ("Unexpected worst-case") on 25 tiny-y/x inputs of atan2.wc.
  The port returns its 192-bit result there, which is 1 ulp off on 2 of them.
- Speed: natively the ports are 5-50 times slower than glibc. The causes are Loup's, not the
  algorithms':
  - the software fma (~16-24 ns a call, `fma.md`);
  - struct returns (~100 ns each, `native-struct-cost.md`): the ports' fast paths avoid structs, but the
    slow paths still use them;
  - `core.math.sqrt` (~66 ns).
- NaN payloads and signs: `nan-constant-folding.md` and `nan-operand-propagation.md` describe two ways
  the lanes differ on NaN bits. The ports avoid both.

## Note from E09.3 (numeric)

- numeric (E09.3) uses float `log10` only for estimates that upstream truncates to int (result weights, the
  working precision of ln/log/power). Natively `log10(10)` is 0.9999999999999998 and `log10(100)`
  1.9999999999999996, which truncate one too low: 125 of the 27,657 native numeric cases printed one digit
  too many. numeric.loup now takes those estimates exactly (`ilog10` on integer digits, `log10_est` exact at
  powers of ten); the native numeric check (`tools/numeric_native_check.sh`) passes all cases.
