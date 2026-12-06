# A user class named `String` leaks when released through a base-class reference natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), an instance of a user class called `String` whose last
reference has a base-class type (`Base?`, an element of `list[Base]`) is never freed: memory grows with every
iteration. The same code with the class renamed (`Strung`) stays flat, and so does a `String` whose last
reference is typed `String`. Probably the same family as `native-class-named-list.md` (a user class named like
a built-in type).

It matters here because the node class for upstream's String value node (`backend/nodes/generated/value.loup`)
is called `String`, and every name in a raw parse tree is one: raw_parser natively leaks ~140 bytes per name
that is freed through a `Node?`. (It is not the only growth: the native raw-parse checker over 4,000 regress
queries peaks at 59 MB, and at 53 MB with the class renamed in a scratch copy; the rest is not isolated yet.)

Repro (package with this as `src/main.loup`, `loup build --runtime libos -o strleak`):

```loup
@mode(host.native)

class Base {
    pub let tag: int;
    pub func constructor(tag: int) { self.tag = tag; }
}

class String : Base {
    pub var sval: string? = None;
    pub func constructor() { super(1); }
}

class Strung : Base {
    pub var sval: string? = None;
    pub func constructor() { super(2); }
}

func mkString(i: int): String {
    let v = String();
    safe { v.sval = Some("abcdefghijklmnopqrstuvwxyz0123456789" + i.to_string()); }
    return v;
}

func mkStrung(i: int): Strung {
    let v = Strung();
    safe { v.sval = Some("abcdefghijklmnopqrstuvwxyz0123456789" + i.to_string()); }
    return v;
}

func main(): void {
    let argv = args();
    let mode = argv[0];
    let n = argv[1].to_int();
    var i = 0;
    var total = 0;
    while (i < n) {
        if (mode == "string-opt") {
            let x: Base? = Some(mkString(i));
            total = total + 1;
        } else if (mode == "strung-opt") {
            let x: Base? = Some(mkStrung(i));
            total = total + 1;
        } else if (mode == "string-let") {
            let v = mkString(i);
            let x: Base? = Some(v);
            total = total + 1;
        } else if (mode == "string-list") {
            let x: Base = mkString(i);
            let e: list[Base] = [x];
            total = total + e.length();
        } else if (mode == "strung-list") {
            let x: Base = mkStrung(i);
            let e: list[Base] = [x];
            total = total + e.length();
        }
        i = i + 1;
    }
    print(total.to_string() + "\n");
}
```

Maximum RSS (`/usr/bin/time -f %M`, `./strleak <mode> <n>`):

| mode | n = 1000 | n = 20000 |
| --- | --- | --- |
| string-opt | 1048 KB | 4888 KB |
| strung-opt | 792 KB | 792 KB |
| string-let | 792 KB | 792 KB |
| string-list | 1048 KB | 4888 KB |
| strung-list | 792 KB | 792 KB |

Expected: all flat.

Narrowed (memleak investigation): the leak needs a function DECLARED to return `String` whose result goes
straight into `Some(...)` or a list (`string-opt`, `string-list`). The same function's result bound to a
`String` local first (`string-let`), `Some(String())` with no function in between, and a function declared to
return the base class or `Option[...]` are all freed.

Workaround applied: `makeString` (backend/nodes/value.loup), the only function that returned `String`, is
now declared to return `Node`. That and the other parser fixes (native-same-name-function-leak.md,
native-struct-field-method-arg-leak.md, native-downcast-call-result-leak.md) took native raw parsing from
~21 KB per query to flat: `LOUP_ARC_LIVE` ends at `total=0 vobj=0` after six passes over 2,021 regress
queries, and tools/leakcheck.sh's `parse` subsystem checks it stays that way.
