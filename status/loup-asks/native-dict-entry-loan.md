# An object read from a dict is freed by `remove` while it is in use (Loup 1.36.1, native libOS lane)

`let k = D[a]; D.remove(a); D.set(b, k);` stores a freed object: `let k = D[a]` takes no reference. A list read the
same way is counted and survives. Prints `300 6 0` natively, `300 3 7` is right.

```loup
@mode(host.native)

class Keys {
    pub var keys: list[int] = [];
    pub func constructor() { }
}
var D: dict[int, Keys] = {};

func fill(pid: int): void {
    let k = Keys();
    var kk = k;
    safe { kk.keys = [pid, 2, 3]; }
    D[pid] = k;
}
func move(a: int, b: int): void {
    if (not D.contains(a)) { return; }
    let k = D[a];
    let keys = k.keys;
    var n = 0;
    for (x in keys) { n = n + x; }
    D.remove(a);
    D.set(b, k);
}
func noise(): int {
    var n = 0;
    for (var i = 0; i < 50; i = i + 1) { let k = Keys(); var kk = k; safe { kk.keys = [i, i, i, i, i, i]; } n = n + k.keys.length(); }
    return n;
}
func main(): void {
    fill(7);
    move(7, 9);
    let q = noise();
    let k = D[9];
    print(q.to_string() + " " + k.keys.length().to_string() + " " + k.keys[0].to_string() + "\n");
}
```

Workaround: copy what is needed into a new object before the entry is removed.
