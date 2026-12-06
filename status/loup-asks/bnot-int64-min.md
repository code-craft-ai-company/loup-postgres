# `bnot` of INT64_MIN throws NumericOverflowError under `loup run` (Loup 1.36.0)

Bitwise NOT never overflows (core §1-4.1.1 lists only `+ - * / % // **` and unary `-` as checked), and
`bnot -9223372036854775808` is `9223372036854775807`. The self-hosted interpreter (`loup run`, and so
`loup test`) throws instead; Stage0 (`loup-bootstrap run`) is right.

Repro (`bnot_min.loup`):

```loup
@mode(host.scripted)

let x = -9223372036854775808;
println(bnot x);
let y = -9223372036854775807;
println(bnot y);
```

```
$ loup run bnot_min.loup
NumericOverflowError: arithmetic overflow: result does not fit int64
$ loup-bootstrap run bnot_min.loup
9223372036854775807
9223372036854775806
```

Looks like `bnot x` is lowered as the checked `-x - 1` on that lane.

Workaround in loup-postgresql: `int2not` / `int4not` / `int8not` (source/backend/utils/adt/int.loup,
int8.loup) compute `-1 - x`, which equals `bnot x` and cannot overflow for any int64.
Found by the generated test `tests/unit/adt/generated_int8_test.lpscr` (int8not of INT64_MIN).
