# `core.math.pow` with an integer exponent: inexact, and throws for |y| >= 2^63 (Loup 1.36.0)

Under `loup run` / `loup test`, `core.math`'s `sin`, `exp`, `log`, ... return glibc's results bit for
bit, and so does `pow` for a non-integer exponent. For an integer exponent `pow` takes a different route
(repeated multiplication, by the look of it):

1. The result is off by an ulp or more for most inputs. Of 2,781 random `(x, y)` cases checked against
   glibc 2.43 (`math.pow` in Python), 1,472 differ, and all of them have an integer `y`. For example,
   `pow(10.0, -3.0)` gives `0x3f50624dd2f1a9fd`, but glibc (and PostgreSQL's `power(10, -3)`) gives
   `0x3f50624dd2f1a9fc`.
2. An integer `y` beyond the int64 range throws:

```loup
@mode(host.dual)
from core.math import (pow);
func main() {
    println(pow(0.5, 1e20));   # glibc: 0
}
```

```
$ loup run powt.loup
NumericOverflowError: conversion overflow: 100000000000000000000.0 does not fit int
```

3. `pow(-0.0, 0.5)` returns `-0`. C99 (F.10.4.4) requires `+0` for `y > 0` that is not an odd integer.

Workaround in loup-postgresql: `source/port/libm.loup` `pow` decides zero `x` and huge `y` itself. It
computes integer exponents by square-and-multiply in double-double arithmetic with a single final
rounding (`powi`), which matches glibc on all 3,152 cases of a stress set (subnormal results, |y| up to
2^62, x near 1). Non-integer exponents still go to `core.math.pow`.

Found by the generated test `tests/unit/adt/generated_float_math_test.lpscr` (`dpow`).
