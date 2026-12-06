# `list.reverse()`, `list[int].join()` and `byteLength()` on a match-bound string do not lower natively (Loup 1.36.0)

`loup run` runs all three; `loup build --runtime libos` stops with `E-CODEGEN-UNHANDLED-METHOD`:

- `l.reverse()` on any list (`list[int]`, a list of structs);
- `l.join(sep)` on a `list[int]` (`list[string].join` lowers);
- `s.byteLength()` when `s` is bound by a `match` arm on an `Option[string]` (`Some(v) => v.byteLength()`); the same
  call on a plain `string` parameter lowers.

Repro: `main.loup` in any minimal `.lppkg` (`entry = "main.loup"`, `delivery = "native"`):

```loup
@mode(host.native)

struct P { pub let a: int; }

func lenOf(o: Option[string]): int {
    match o {
        Some(v) => { return v.byteLength(); }
        None => { return -1; }
    }
}

func lenPlain(s: string): int { return s.byteLength(); }

func main() {
    var ps: list[P] = [P(a = 1), P(a = 2)];
    ps.reverse();
    var xs: list[int] = [1, 2, 3];
    xs.reverse();
    println(ps[0].a.to_string() + " " + xs[0].to_string());
    println(lenOf(Some("héllo")).to_string() + " " + lenPlain("héllo").to_string());
    println(xs.join(","));
}
```

```
$ loup run main.loup
2 3
6 6
3,2,1
$ loup build --runtime libos -o repro
error: [E-CODEGEN-UNHANDLED-METHOD] loup-llvm has no lowering for 4 method(s): `byteLength  (in lenOf; receiver type s)`,
`reverse  (in main; receiver type L(C:P))`, `reverse  (in main; receiver type L(i))`, `join  (in main; receiver type L(i))`
```

Workarounds in loup-postgresql (E03.2 catalog store): a back-to-front copy loop (`reversed` in
source/backend/catalog/namespaces.loup); `to_string()` each int into a `list[string]` before `join`; pass the
string to a helper taking a plain `string` parameter (`utf8Bytes` in source/backend/catalog/catboot.loup).
