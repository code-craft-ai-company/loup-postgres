# Native: per-call cost proportional to the size of a struct's list or a string argument (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), two patterns cost time proportional to the size of the data
on every call, where O(1) is expected. Loops over large values become quadratic.

## 1. Passing a struct that holds a list

```loup
struct V {
    pub var buf: list[int] = [];
    pub var off: int = 0;
}

func digitOf(v: V, i: int): int { return v.buf[v.off + i]; }

func main() {
    var l: list[int] = [];
    for (var i = 0; i < 80000; i = i + 1) { l.push(i); }
    let v = V(buf = l, off = 0);
    var t = 0;
    for (var i = 0; i < 80000; i = i + 1) { t = t + digitOf(v, i); }   # 19.6 s
    println(t.to_string());
}
```

| elements | time |
|---|---|
| 20,000 | 1.03 s |
| 40,000 | 4.46 s |
| 80,000 | 19.63 s |

The time grows with the square of the size, so every call copies or walks the buffer (about 1 ns per element).
Some variants are fast (0.00 s at 80,000):
- the same loop over `l` passed as a plain `list[int]` (`func f(l: list[int], i: int)`);
- one call that takes `v` and loops inside, reading `v.buf[...]` or a local `let b = v.buf`.

## 2. `byteAt` on a string that came from a parameter

```loup
func scan(s: string): int {
    var t = 0;
    let n = s.byteLength();
    for (var i = 0; i < n; i = i + 1) { t = t + s.byteAt(i); }
    return t;
}
```

`scan` of an 80,000-byte ASCII string takes 4.5 s; at 160,000 bytes it takes 20 s. The string was built either
by `+` or by `bytesFromInts(list).toString()`; both are slow. These variants are just as slow:
- copying the parameter into a local first (`var loc = s;`);
- a `while` loop;
- a constant bound.

The same loop is fast (0.00 s at 160,000) when it is written in the function that built the string.
`__loup_runtime_str_byte_at` in libos_core.loup is O(1), so the extra work comes from the code around the call.
Iterating `s.scalars()` (a `list[char]`, read with `cps[i].toInt()`) is slower still: 30 s at 160,000.

## Effect on loup-postgresql

numeric.loup reads its input with `byteAt` (as every adt input function does). It passes `NumericVar` (a struct
holding the digit buffer) to helpers.
- Natively, numeric_in of a 131,071-digit literal takes about 20 s. Parsing `'0x' || repeat('F', 108852)` takes
  about 46 s. The reference server takes 0.84 s for the hex input.
- get_str_from_var used to call `dg(v, i)` once per digit. It now reads a local copy of the buffer
  (workaround for pattern 1).
- Inputs of ordinary size (numeric_big.sql's are about 1,000 digits) cost milliseconds. The native numeric
  check (`tools/numeric_native_check.sh`, 27,657 cases, inputs up to 300,000 characters) runs in about 4 s.

Ask: make a struct argument and a string argument O(1) to pass and to index natively, as a list argument is.
Scratch repro: `/mnt/data/myron/scratch/loup-postgresql/numeric/nat2/main.loup`, cases `dgc:N`, `rd:N`,
`rdl:N`, `dgl:N`, `sA:N`…`sH:N` (`nat2 <case> 1`).
