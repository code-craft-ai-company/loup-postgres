# A struct pushed from a loop over a stored list is freed after the loop (Loup 1.36.1 and `main` d3d58a2dca, native)

`for (p in someGlobal) { keep.push(p); }` where the list holds structs: when the may-write summary can't prove that the
body leaves `someGlobal` alone, the loop iterates a copy (`own_loop_borrowed_iterable` in `ir/lower_mir.loup`,
`borrow_scope_entry` answers `copy:LU<S>;|MLU<S>;`), and the copy with its element blocks is dropped at the loop's exit.
`push` of the loop variable stores the element's block without a copy, so `keep` holds freed blocks. The next
`someGlobal = keep` copies them, and with other allocations in between the program reads other data or crashes.

The PostgreSQL server crashed this way at the end of a session after some 40 sessions had come and gone. Small programs
don't show it, because their summary proves the loop harmless; `LOUP_OWN_NO_ELIDE=1 loup build ...` takes the
copy always: the program below then prints `step 23 bad 3` and more, instead of only `done 20`.

Only a direct `push` of the loop variable (onto a local list or a field's) is affected. Correct: `let q = p; push(q)`,
a loop over a local (`let all = someGlobal;`), an index loop, `return p`, `Some(p)`, `[p]`, `d[k] = p`, a constructor or
`edits` argument, an assignment to an outer variable, a loop over `.enumerate()`.
Before loup#2377 the copy was dropped with `LX`, which left the element blocks.

Wanted: `push` of a loop variable whose list is such a scope copy must copy the struct, as `let q = p` does.

```loup
@mode(host.native)

struct Port {
    pub let pid: int;
    pub let host: string;
    pub let port: int;
}

var ports: list[Port] = [];

func hostOf(i: int): string { return "10.0.0." + i.to_string(); }

func forget(pid: int): void {
    var keep: list[Port] = [];
    for (p in ports) { if (p.pid != pid) { keep.push(p); } }
    ports = keep;
}

func note(pid: int, host: string): void {
    forget(pid);
    ports.push(Port(pid = pid, host = host, port = pid * 3));
}

func fill(n: int): list[int] {
    var o: list[int] = [];
    for (var i = 0; i < n; i = i + 1) { o.push(i + 4000); }
    return o;
}


func check(when: string): void {
    var bad = 0;
    for (p in ports) { if (p.host != hostOf(p.pid) or p.port != p.pid * 3) { bad = bad + 1; } }
    if (bad > 0) { print(when + " bad " + bad.to_string() + "\n"); }
}

func main(): void {
    var seed = 7;
    var junk: list[list[int]] = [];
    var live: list[int] = [];
    var next = 1;
    for (var r = 0; r < 3000; r = r + 1) {
        seed = (seed * 1103515245 + 12345) & 2147483647;
        let x = (seed >> 8) & 255;
        if (x < 128 and live.length() < 60) {
            note(next, hostOf(next));
            live.push(next);
            next = next + 1;
        } else if (live.length() > 0) {
            let k = x - (x / live.length()) * live.length();
            let pid = live[k];
            forget(pid);
            var rest: list[int] = [];
            for (l in live) { if (l != pid) { rest.push(l); } }
            live = rest;
        }
        junk.push(fill(3 + (x & 15)));
        if (junk.length() > 300) { junk = []; }
        check("step " + r.to_string());
    }
    print("done " + ports.length().to_string() + "\n");
}
```

Workaround: `let own = p; keep.push(own);`. `tools/lint/struct_loop_push.py` finds the places.
