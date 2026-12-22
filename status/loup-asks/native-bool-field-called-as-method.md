# A bool field called as a method type-checks and crashes natively

Status: REDUCED (2026-12-22), not filed. Loup 1.36.1, `loup build --runtime libos`.

`e.done()` where `done` is a `bool` field passes `loup check`; the native program dies with SIGSEGV. Expected: a compile error.

```loup
@mode(host.native)

class Entry { pub var done: bool = false; pub func constructor() { } }

func main(): int {
    let e = Entry();
    print("before");
    if (e.done()) { print("yes"); } else { print("no"); }
    return 0;
}
```

Found in pg_restore: `toc.eof()` where `eof` is a field.
