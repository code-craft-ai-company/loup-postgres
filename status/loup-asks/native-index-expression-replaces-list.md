# Native: an element read whose index expression replaces the list is freed before it is used

`p.names[swap(p)]`, where `swap` stores another list in `p.names`: natively the element that was read belongs to the old
list, and that list is released right after the read, before the element has a count of its own. Loup 1.36.1 ends with a
segmentation fault; loup main (cd94c2b673) prints freed memory. `loup run` prints the expected `name 0!` and `3`.

The held list has to live until the element is retained (or the whole expression is done). Our sources do not use the
pattern; bind the index first (`let i = swap(p); p.names[i]`) where it could happen.

```loup
@mode(host.native)

class Page {
    pub var names: list[string];
    pub func constructor() { self.names = ["name " + "0", "name " + "1"]; }
}

func swap(q: Page): int {
    var p = q;
    var fresh: list[string] = [];
    for (i in 0..3) { fresh.push("new " + i.to_string()); }
    safe { p.names = fresh; }
    return 0;
}

func inPlace(p: Page): string { return p.names[swap(p)] + "!"; }

func main(): void {
    let p = Page();
    println(inPlace(p));
    println(p.names.length().to_string());
}
```
