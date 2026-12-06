# Native: binding or storing a list field copies the whole list (Loup 1.36.0, libOS lane)

On the libOS lane (`loup build --runtime libos`), `let b = obj.field` where the field is a `list[int]` and
`obj.field = l` both copy every element, so they cost O(size). Reading `obj.field[i]` directly costs O(1), and
binding a class-typed field (`let c = o.c`) is O(1). The copy matters when either happens once per call of a
function that runs many times on a large list: the loop becomes quadratic.

```loup
@mode(host.native)

class C {
    pub var str: list[int] = [];
    pub func constructor() {}
}

func viaLet(edits v: C, i: int): int {
    let b = v.str;          # copies v.str
    return b[i];
}

safe func viaFresh(str: list[int], i: int): int {
    var w = C();
    w.str = str;            # copies str
    return w.str[i];
}

safe func main(): void {
    let n = args()[0].toInt();
    var l: list[int] = [];
    for (var i = 0; i < n; i = i + 1) { l.push(i % 7); }
    var v = C();
    v.str = l;
    var t = 0;
    for (var i = 0; i < n; i = i + 1) { t = t + viaLet(edits: v, i); }   # or viaFresh(l, i)
    println(t.to_string());
}
```

| n | `viaLet` | `viaFresh` | `v.str[i]` read directly |
|---|---|---|---|
| 20,000 | 2151 ms | 1030 ms | 15 ms |
| 40,000 | 7684 ms | 4288 ms | 17 ms |

Expected: O(1) for both (a reference to the same list, copied on write if value semantics need it).

Workarounds used in this repository:
- the regex matcher (`source/backend/regex/regexec.loup`) indexes `v.re.locolormap[c]` directly, not through a
  `let` in each `longest` / `shortest` call (2048 elements copied per call);
- the string searched is wrapped once in a `RegexData` object (`pg_regexec_data`), so callers that run many
  searches over one string (replace_text_regexp, setup_regexp_matches) do not copy it into `ExecVars` on each
  search.
This complements native-struct-arg-copies-list.md (the same cost when a struct holding a list is passed).
