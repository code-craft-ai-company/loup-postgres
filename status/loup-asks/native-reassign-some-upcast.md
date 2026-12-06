# Native: reassigning `Some(subclass)` to a `var x: Base?` gives E_OWN_UNKNOWN_TYPE; `as Base` frees it

Loup Lite 1.36.0, `loup build --runtime libos` (native). `loup check` and `loup run` accept both programs.

## 1. The build stops

```loup
@mode(host.native)

class Node {
    pub var tag: int = 0;
    pub func constructor() {}
}

class Str : Node {
    pub var s: string = "";
    pub func constructor(s: string) { super(); self.s = s; }
}

func mk(s: string): Str { return Str(s); }

func g(): Node? {
    var x: Node? = None;
    x = Some(mk("g"));      # Option[Str] assigned to an Option[Node] local
    let y = x;              # any later load of x that is not a direct `return x`
    return y;
}

func main(): void {
    match (g()) {
        Some(v) => { let s = v as Str; print(s.s); }
        None => {}
    }
}
```

```
internal compiler error [E_OWN_UNKNOWN_TYPE]: ownership decision `release` on register r5 of unknown type in `g`,
block 4 (r5 is defined by `loadlocal r5 slotN`)
```

Fine: the same value as the initializer (`var x: Node? = Some(mk("g"));`), `return x;` directly after the
assignment, or an argument already of the base type (`mkn(): Node`).

## 2. The obvious fix compiles but is a use-after-free

`x = Some(mk("g") as Node);` builds, but the upcast value is not retained (as in
native-downcast-not-retained.md): once the temporary dies the Option points at freed memory. Same classes:

```loup
func viaAs(flag: bool): Node? {
    var x: Node? = None;
    if (flag) {
        let f = mk("as-" + flag.to_string());
        x = Some(f as Node);
    }
    return x;
}

func viaLet(flag: bool): Node? {
    var x: Node? = None;
    if (flag) {
        let f = mk("let-" + flag.to_string());
        let n: Node = f;
        x = Some(n);
    }
    return x;
}
# main: push viaAs(true) and viaLet(true) three times, allocating 50 Str in between, then print each `s`:
# every "as-true" entry prints "let-true" (its memory was reused); `loup run` prints as-/let- alternately.
```

In parse analysis this showed up as a stack overflow (a freed FuncExpr reused inside its own parent) on
`SELECT 1 + abs(1)`.

Workaround (source/backend/parser): a typed local: `let up_x: Node = mk("g"); x = Some(up_x);`.
