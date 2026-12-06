# `reinterpret[float, int]` of an implicitly widened `float32` returns the float32 bits (Loup 1.36.0)

A `float32` passed or assigned where a `float` is expected is widened implicitly. Arithmetic on the
widened value is right, but `reinterpret[float, int]` of it yields the 32-bit pattern of the float32
(zero-extended), not the 64-bit pattern of the double. An explicit `f as float` is right. Both
`loup run` and `loup-bootstrap run` behave this way.

Repro (`widen.loup`):

```loup
@mode(host.dual)

@unsafe("bit pattern")
func bitsOf(d: float): int { return reinterpret[float, int](d); }

func widenImplicit(f: float32): float { return f; }

func main() {
    let f: float32 = 1.5f32;
    println(bitsOf(f as float));       # 4609434218613702656 (0x3FF8000000000000): right
    println(bitsOf(widenImplicit(f))); # 1069547520 (0x3FC00000): the float32 bits
    let d: float = f;
    println(bitsOf(d));                # 1069547520 again
    println(d);                        # 1.5
    println(d == 1.5);                 # true
    println(d * 2.0);                  # 3
}
```

The widened value apparently keeps its float32 representation and only arithmetic converts it.

Workaround in loup-postgresql: the float code always widens with an explicit `x as float`
(source/backend/utils/adt/float.loup, port/libm.loup, common/ryu_common.loup).
