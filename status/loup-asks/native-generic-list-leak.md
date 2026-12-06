# Class instances held in a `list[V]` of a generic are never freed natively (Loup 1.36.0)

On the libOS lane (`loup build --runtime libos`), objects pushed into a list whose element type is a type
parameter (`list[V]`, V instantiated with a class) are never released: memory grows with every call, while
the same code with a concrete `list[Node]` stays flat.

Repro (package with this as `src/main.loup`; run `./leak 100 gen`, `./leak 2000 gen`, then `plain`):

```loup
@mode(host.native)

class Node {
    pub let kids: list[Node];

    pub func constructor(kids: list[Node]) {
        self.kids = kids;
    }
}

class Hook[V] {
    pub func constructor() {}
    pub func make(kids: list[V]): V {
        throw Exception("abstract");
    }
}

class NodeHook : Hook[Node] {
    pub func constructor() { super(); }
    pub override func make(kids: list[Node]): Node {
        return Node(kids);
    }
}

# Reduce a stack of d leaves pairwise, as an LR parser's value stack does.
func genStack[V](h: Hook[V], d: int): int {
    var stack: list[V] = [];
    var k = 0;
    while (k < d) {
        stack.push(h.make([]));
        k = k + 1;
    }
    while (stack.length() > 1) {
        var two: list[V] = [];
        two.push(stack.pop());
        two.push(stack.pop());
        stack.push(h.make(two));
    }
    return stack.length();
}

func plainStack(d: int): int {
    var stack: list[Node] = [];
    var k = 0;
    while (k < d) {
        stack.push(Node([]));
        k = k + 1;
    }
    while (stack.length() > 1) {
        var two: list[Node] = [];
        two.push(stack.pop());
        two.push(stack.pop());
        stack.push(Node(two));
    }
    return stack.length();
}

func main(): void {
    let argv = args();
    let n = argv[0].toInt();
    let h: Hook[Node] = NodeHook();
    var i = 0;
    var s = 0;
    while (i < n) {
        if (argv[1] == "gen") {
            s = s + genStack(h, 200);
        } else {
            s = s + plainStack(200);
        }
        i = i + 1;
    }
    println(s.to_string());
}
```

Maximum RSS (`/usr/bin/time -f %M`), libOS lane:

| iterations | `gen` | `plain` |
| --- | --- | --- |
| 100 | 9.7 MB | 1.3 MB |
| 2000 | 181 MB | 1.3 MB |

Expected: `gen` flat like `plain`. (A non-generic base class with an overridden `make(kids: list[Node]): Node`
is flat too.)

Workaround used in `source/backend/parser/gram.loup`: the parser is not generic; its semantic value type is
one class (GramNode, bison's YYSTYPE), and the actions are a subclass of a non-generic GramActions.
