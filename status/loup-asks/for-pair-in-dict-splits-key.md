# `for ((k, v) in d)` over a dict splits the key

Found on Loup 1.36.1, interpreted and native alike.

```loup
var g: dict[string, string] = {"ab": "x"};
for ((k, v) in g) { print(k + "/" + v + "\n"); }
```

prints `a/b`: the loop goes over the keys, and the pattern takes the first two characters of each key. With a key of one
character it throws `string index 1 out of range (len 1)`. There is no compile error or warning, and `d.items()` does not
exist.

**Expected:** `ab/x`, or a compile error for a pair pattern over single keys.

**Workaround:** `for (k in g.keys()) { let v = g.get(k) ?? ""; … }`.
