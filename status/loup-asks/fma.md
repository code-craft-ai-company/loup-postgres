# No fused multiply-add in Loup (1.36.0)

`core.math` has no `fma(a, b, c)` (one rounding of `a*b + c`), and the native compiler never contracts
`a*b + c`. Floating-point code that is meant to give glibc's bits needs fma all the time:
- every CORE-MATH function calls it;
- glibc's exp, log, pow and expm1 run as `-mfma` builds on x86-64, where GCC fuses `a*b + c`.

loup-postgresql emulates it exactly in `source/port/libm_fp.loup`:
- Fast path: Dekker's product, TwoSum, and a round-to-odd sum (Boldo-Melquiond), about 20 flops.
- Fallback: musl's integer fma.c, for exponents near the range limits.

The emulation matches the hardware instruction on 2e8 random triples. It is the largest single cost of
the math ports. An emulated fma takes about 16-24 ns per call natively; exp makes 8 of them, which is
already about ten times glibc's whole exp.

Ask: `core.math.fma(a: float, b: float, c: float): float`, lowered to the hardware instruction where the
target has one (x86-64 with FMA3, aarch64). On other targets it could use a correct software fallback,
such as musl's.
