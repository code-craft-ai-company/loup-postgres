# libOS native build: a typed let bound from a downcast of a field is a borrow (Loup 1.36.1)

Status: REDUCED (wave 14h, 2026-12-15), not filed. Standalone repro below. Worked around in loup-postgresql
(`source/backend/optimizer/prep/pullup.loup`, flatten_simple_union_all).

## The bug

Under `loup build --runtime libos`, `let top: SetOp = q.setOps! as SetOp;` (a downcast of an optional class
field, the let's type written) binds `top` without a retain. When the field is then cleared
(`q.setOps = None;`) and the field was the object's only owner, the object is freed while `top` is still in
use, and the next allocations of the same size reuse its memory. `loup run` is correct.

Found in the server: REFRESH MATERIALIZED VIEW of a `UNION ALL` view failed with "unrecognized node type: 6"
(a Var had taken the freed SetOperationStmt's memory). flatten_simple_union_all binds the query's
setOperations tree with such a downcast, clears `parse.setOperations` (as upstream does) and then walks the
tree. For a freshly analysed query something else still held the tree, so plain `SELECT ... UNION ALL ...`
worked; a query read back from pg_rewrite had the field as its only owner.

## Repro (one file)

`src/main.loup` in a package with `entry = "src/main.loup"`, `delivery = "native"`;
`loup build --runtime libos -o r && ./r` prints `tag 6 (expected 20)`; `loup run src/main.loup` prints
`tag 20 (expected 20)`.

```loup
@mode(host.native)

class Node {
    pub var tag: int = 0;
    pub func constructor(tag: int) { self.tag = tag; }
}

class Ref : Node {
    pub var idx: int = 0;
    pub func constructor(idx: int) {
        super(10);
        self.idx = idx;
    }
}

class SetOp : Node {
    pub var larg: Node? = None;
    pub var rarg: Node? = None;
    pub func constructor() { super(20); }
}

class Query {
    pub var setOps: Node? = None;
    pub var made: list[Node] = [];
    pub func constructor() {}
}

safe func build(): Query {
    var q = Query();
    var s = SetOp();
    let l: Node = Ref(1);
    let r: Node = Ref(2);
    s.larg = Some(l);
    s.rarg = Some(r);
    let sn: Node = s;
    q.setOps = Some(sn);
    return q;
}

safe func flatten(q: Query): int {
    var parse = q;
    let top: SetOp = parse.setOps! as SetOp;
    parse.setOps = None;
    # new objects of the same size reuse the freed memory
    for (var i = 0; i < 8; i = i + 1) {
        let v = SetOp();
        v.tag = 6;
        parse.made.push(v);
    }
    return top.tag;
}

safe func main(): void {
    let q = build();
    let t = flatten(q);
    print("tag " + t.to_string() + " (expected 20)");
}
```

## Workaround

Keep a real reference until the downcast value is no longer used: `let keep: list[Node?] = [parse.setOps];`
before clearing the field (a list retains its elements), or do not clear the field while the let lives.

## Second trigger (wave 14j)

A `BEGIN ATOMIC` SQL function whose body is a top-level `UNION ALL` hit the same free: the body is read back
with stringToNode, so `parse.setOperations` is again the tree's only owner.

```sql
CREATE FUNCTION u9() RETURNS SETOF int LANGUAGE sql BEGIN ATOMIC SELECT 2 UNION ALL SELECT 1; END;
SELECT * FROM u9();   -- before the workaround: ERROR:  unrecognized node type: 6
```

The same workaround in flatten_simple_union_all covers it.
