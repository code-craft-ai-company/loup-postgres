# `a + b` with two NaN operands keeps a different operand's payload on the two lanes (Loup 1.36.0)

```loup
@mode(host.dual)
from common.ryu_common import (double_to_bits, bits_to_double);
func main() {
    let a = bits_to_double(-2251799813685248);      # 0xfff8000000000000 (quiet, negative)
    let b = bits_to_double(9218868437227405313);    # 0x7ff0000000000001 (signaling)
    let c = bits_to_double(9221120237041090561);    # 0x7ff8000000000001 (quiet)
    println((double_to_bits(a + b)).to_string() + " " + (double_to_bits(b + a)).to_string() + " "
        + (double_to_bits(a + c)).to_string() + " " + (double_to_bits(c + a)).to_string());
}
```

```
$ loup run main.loup
9221120237041090561 -2251799813685248 9221120237041090561 -2251799813685248
$ loup build --runtime libos -o prog && ./prog
-2251799813685248 9221120237041090561 -2251799813685248 9221120237041090561
```

Native code follows x86-64 SSE (two NaN inputs: the first operand's payload, quieted). The interpreter
keeps the second operand's. IEEE 754 leaves the choice open, but the bits are visible (bit casts,
PostgreSQL's `float8send`), so the two lanes disagree. Found porting CORE-MATH's atan2, whose
`atan2(NaN, NaN)` returns `y + x`; `port/libm_cr_atrig.loup` now picks the operand explicitly.

Ask: propagate the first NaN operand in the interpreter too (matching x86-64), at least for `+ - * /`.

Repro: /mnt/data/myron/scratch/loup-postgresql/libm/atrig/nanrepro/ (main.loup, package.lppkg).
