# A constant `0.0 / 0.0` has a different NaN sign on the two lanes (Loup 1.36.0)

```loup
@mode(host.dual)
from common.ryu_common import (double_to_bits);

func zero(): float { return 0.0; }

func main() {
    println(double_to_bits(0.0 / 0.0).to_string());
    let z = zero();
    println(double_to_bits(z / z).to_string());
}
```

```
$ loup run main.loup
-2251799813685248        # 0xfff8000000000000: x86-64's default NaN, sign set
-2251799813685248
$ loup build --runtime libos -o prog && ./prog
9221120237041090560      # 0x7ff8000000000000: the constant folder's NaN, sign clear
-2251799813685248
```

The division is folded at compile time in the native build, and the folder produces the positive quiet
NaN. The same division at run time gives the hardware's negative NaN on both lanes. The NaN's bits are
visible to programs, through bit casts and through PostgreSQL's `float8send`, so the two lanes disagree.

Ask: fold invalid operations to the target's default NaN (0xfff8000000000000 on x86-64), or do not fold
them.

Workaround in loup-postgresql: math code returns `port.libm_fp.defaultNan()`, a bit pattern, rather than
writing `0.0 / 0.0`.
