# `byteLength()` on a string bound from an `if` expression does not lower natively (Loup 1.36.1)

Found 2026-12-09 on Loup Lite 1.36.1, `loup build --runtime libos`. `loup run` is correct. A second case of
native-unlowered-list-string-methods.md (there: a string bound by a `match` arm on an `Option[string]`).

`let r = if (flag) { f(rest) } else { rest }; r.byteLength()` stops the build with
`E-CODEGEN-UNHANDLED-METHOD`; the same call on a string assigned with `var r = rest; if (flag) { r = f(rest); }`
lowers.

## Repro

`main.loup` with an `.lppkg` (`[build] entry = "main.loup"`, `delivery = "native"`); a copy is in
/mnt/data/myron/scratch/loup-postgresql/wave11-tochar-inet/ifexpr-repro.

```loup
@mode(host.native)

func lower(s: string): string { return s + "!"; }

func lenIf(flag: bool, rest: string): int {
    let r = if (flag) { lower(rest) } else { rest };
    return r.byteLength();
}

func lenVar(flag: bool, rest: string): int {
    var r = rest;
    if (flag) { r = lower(rest); }
    return r.byteLength();
}

func main() {
    println(lenIf(true, "héllo").to_string() + " " + lenIf(false, "héllo").to_string() + " "
        + lenVar(true, "héllo").to_string());
}
```

```
$ loup run main.loup
7 6 7
$ loup build --runtime libos -o repro
error: [E-CODEGEN-UNHANDLED-METHOD] loup-llvm has no lowering for 1 method(s): `byteLength  (in lenIf; receiver type s)`
```

Writing the type (`let r: string = if ...`) was not tried in isolation; the server took the `var` form.

## Workaround in the tree

formatting_num.loup (numProcessorToChar, the `RN` / `rn` padding) assigns a `var`; formatting.loup's DCH
month/day names and the `TZ` length check (a `match`-bound string) go through `var`s and `dchLen(s: string)`.
