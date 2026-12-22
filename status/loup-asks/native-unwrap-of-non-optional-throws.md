# `x!` on a value that is not optional type-checks and throws natively

Status: REDUCED (2026-12-22), not filed. Loup 1.36.1, `loup build --runtime libos`.

`loup check` accepts `o!` where `o` is a plain class value. The native program then ends with "uncaught exception —
exiting 1 (no readable message was published)". Expected: a compile error, or a no-op. The program should print `p`
twice; it prints it once.

```loup
@mode(host.native)

class Params { pub var name: string = "p"; pub func constructor() { } }
class Options { pub var params: Params = Params(); pub func constructor() { } }

func show(p: Params): void { print(p.name); }

func main(): int {
    let o: Options = Options();
    show(o.params);
    show(o!.params);
    return 0;
}
```

Found in pg_restore: `ropt!.cparams` with `ropt: RestoreOptions` ended every `pg_restore -C -d`.
