# `reinterpretChecked[int, float]` gives a wrong number natively (Loup 1.36.1)

```loup
@mode(host.native)
func bits(): int { return 4629700416936869888; }    # the bits of 32.0

func main(): int {
    var rate = reinterpretChecked[int, float](bits());
    if (rate <= 0.0) { println("not positive"); }    # not printed
    if (rate < 32.0) { println("below 32"); }        # printed: wrong
    return 0;
}
```

Built with `loup build --runtime libos`. `reinterpret[int, float]` in an `@unsafe` function
(`common.ryu_common.bits_to_double`) gives 32.0. Trying to print `reinterpretChecked[float, int](x)` stops the
build with "rendering enum `Result.Ok` natively", so the call seems to give a `Result` that the checker lets
through as a `float`.

Ask: either make the type of the call `Result[float, ...]` in the checker too, or lower it to the plain value.
Here: use `bits_to_double` / `double_to_bits`. It made `pg_basebackup --max-rate=32` fail.
