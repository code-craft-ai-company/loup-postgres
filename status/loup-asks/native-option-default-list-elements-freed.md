# Native: `optionalList ?? []` frees the elements of a list that lives on (Loup 1.36.1)

Not filed. Found with src/test/recovery t/040 (failover slots): the server's `synchronized_standby_slots` list held the
name "timezone" where "sb1_slot" had been set, and the server ended with "MemoryError: the libOS heap cannot grow by
3418922014268356472 bytes".

```loup
@mode(host.native)

class Ctl {
    pub var names: list[string] = [];
    pub func constructor() {}
}

func splitNames(s: string): Option[list[string]] {
    var out: list[string] = [];
    for (p in s.split(",")) { out.push(p.trim() + "_slot"); }
    return Some(out);
}

func churn(n: int): void {
    var keep: list[string] = [];
    for (i in 0..n) { keep.push("timezone" + i.to_string()); }
}

func main(): void {
    let c = Ctl();
    safe { c.names = splitNames("sb1, sb2") ?? []; }
    churn(2000);
    print(c.names.join("|") + "\n");        # expected sb1_slot|sb2_slot, prints freed memory
}
```

`loup build --runtime libos`. The list itself lives, its elements are freed when the `Option` ends. The same with
`let l = f() ?? []; c.names = l;`, with `return f() ?? [];`, with `return self.opt ?? [];` (when the field is cleared
later), and with a list of class instances. Right: a list of ints, a string, a class instance, a dict; a list passed
straight on as an argument; a list that is only read while the `Option` lives; `match` and `let l: list[string] = o!;`.

Until this is fixed: take a list of strings or objects that is stored or returned out of an Option with `match`
(tools/lint/option_default_lists.py lists the uses of `?? []` that store or return).
