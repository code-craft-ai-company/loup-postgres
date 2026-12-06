# Returning a small struct costs about 100 ns on the native lane (Loup 1.36.0, `--runtime libos`)

```loup
@mode(host.dual)
struct P {
    let h: float;
    let l: float;
}

func mkP(a: float, b: float): P { return P(h = a + b, l = a - b); }
func plain(a: float, b: float): float { return a * b + 1.0; }

func main() {
    let n = int.parse(args()[1]);
    var xs: list[float] = [];
    for (var i = 0; i < 4096; i = i + 1) { xs.push(1.0 + (i as float) / 4096.0); }
    var acc = 0.0;
    if (args()[0] == "none") { for (var i = 0; i < n; i = i + 1) { acc = acc + xs[i & 4095]; } }
    if (args()[0] == "call") { for (var i = 0; i < n; i = i + 1) { acc = acc + plain(xs[i & 4095], acc); } }
    if (args()[0] == "struct") { for (var i = 0; i < n; i = i + 1) { acc = acc + mkP(xs[i & 4095], 1.0).l; } }
    println(acc.to_string());
}
```

Wall time per iteration of a native build, for 5e6 iterations on an i5-6500T:

| mode | ns/iteration |
|---|---|
| `none` (loop, list read, add) | 5-12 |
| `call` (one float function call) | 11-17 |
| `struct` (one call that returns a two-float struct) | ~120 |

A two-double value object costs about as much as a whole glibc `sin` call (~25 ns) four times over. It
looks like a heap allocation per struct. Double-double arithmetic, which every correctly rounded math
function uses, returns pairs at every step. The CORE-MATH ports in `source/port/libm_cr_*.loup` were
first written with a `DD {h, l}` struct and ran at 1-6 us per call. The fast paths were then rewritten
to keep pairs in local variables, and the slow paths still pay the cost.

Ask: return small immutable structs of scalars by value (in registers or on the stack), without
allocating. Escape analysis for structs that do not outlive the caller would also do.

Related costs measured the same way:
- `core.math.sqrt` on this lane takes ~66 ns, against ~4 ns for the hardware `sqrtsd`.
- There is no fma (`fma.md`): the exact emulation in `port/libm_fp.loup` takes ~16-24 ns per call.
- These make the math ports 5-50 times slower than glibc (table in `libos-core-math-accuracy.md`).
