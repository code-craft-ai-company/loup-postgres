# Native: a string method on a `Some(v)` binding of a `list[string?]` element does not lower

Loup Lite 1.36.1, `loup build --runtime libos` (native). `loup check` and `loup run` accept the program
(it prints 5).

```loup
@mode(host.native)

func total(names: list[string?]): int {
    var n = 0;
    for (on in names) {
        match on {
            Some(v) => { n = n + v.byteLength(); }
            None => {}
        }
    }
    return n;
}

async func main(): Task[void] {
    let names: list[string?] = [Some("abc"), None, Some("de")];
    println(total(names).to_string());
}
```

The build stops:

```
error: [E-CODEGEN-UNHANDLED-METHOD] loup-llvm has no lowering for 1 method(s): `byteLength  (in total; receiver type s)`
```

The receiver type is reported as `s`, whatever the binding is called. Binding the list (a class field or a
parameter) to a typed local first does not help. Workaround: give the binding a type, as in
`Some(v) => { let sv: string = v; n = n + sv.byteLength(); }`, which builds and prints 5.

Found in source/backend/utils/adt/ruleutils.loup's set_rtable_names (EXPLAIN, E08.10), which walks the
parent namespaces' `rtable_names: list[string?]`. Each try cost a 20-40 minute server build, because
`loup check` does not report it.
