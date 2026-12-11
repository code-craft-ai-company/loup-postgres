# libOS native build: `let x = o.f` of a field `o` inherits from its base class takes no reference (Loup 1.36.1)

Status: REDUCED (wave 13a, 2026-12-11), not filed. Standalone repro below. Worked around in loup-postgresql.

## The bug

Under `loup build --runtime libos`, `let x = o.f;` where `f` is a reference-typed field (here an `Option` of a
class) that `o`'s static type INHERITS from a base class binds `x` without a retain, and never releases `x`
either: the let is a borrow of the field. When the field is then overwritten while `x` is live, the overwrite
releases the old value, which frees it if the field was its only owner, and `x` dangles. Storing `x` back
(`o.f = x;`) retains and stores the freed object, and the next overwrite releases it again (double free).
The same read through a variable typed as the declaring class retains correctly. The let's type written out
(`let x: T? = o.f;`) changes nothing. `loup run` is correct.

The field being declared in another module is not needed, nor recursion, nor the field type being a subclass of
anything.

## Repro (one file)

`main.loup` in a package with `entry = "main.loup"`, `delivery = "native"`; `loup build --runtime libos -o r`:

```loup
@mode(host.native)

class Obj {
    pub var v: int = 0;
    pub func constructor(v: int) { self.v = v; }
}

class Base {
    pub var item: Obj? = None;
    pub func constructor() {}
}

class Sub : Base {
    pub func constructor() { super(); }
}

func val(o: Obj?): int {
    match (o) {
        Some(x) => { return x.v; }
        None => { return -1; }
    }
}

# allocates objects of Obj's size, so a freed Obj is reused
func churn(n: int): int {
    var junk: list[Obj] = [];
    var k = 0;
    while (k < 50) { junk.push(Obj(n)); k = k + 1; }
    return junk.length();
}

# the field read through a subclass-typed parameter
safe func saveRestoreSub(s0: Sub): int {
    var s = s0;
    let save = s.item;
    s.item = Some(Obj(2));
    churn(999);
    s.item = save;
    churn(998);
    return val(s.item);
}

# the same through a base-typed parameter: correct
safe func saveRestoreBase(s0: Base): int {
    var s = s0;
    let save = s.item;
    s.item = Some(Obj(2));
    churn(999);
    s.item = save;
    churn(998);
    return val(s.item);
}

safe func main(): void {
    var a = Sub();
    a.item = Some(Obj(1));
    let r1 = saveRestoreSub(a);
    var b = Sub();
    b.item = Some(Obj(1));
    let r2 = saveRestoreBase(b);
    print("sub " + r1.to_string() + ", base " + r2.to_string() + " (want 1, 1)\n");
}
```

`loup run main.loup` prints `sub 1, base 1 (want 1, 1)`; the native build prints `sub 999, base 1 (want 1, 1)`
(the saved Obj was freed by the overwrite and reused by churn). In the IR (`LOUP_DUMP_LLVM_IR=1` keeps the .ll),
saveRestoreBase has `call @loup_arc_retain` right after the field load bound to `save`; saveRestoreSub has none,
and no release of the local at the end.

Files: $LOUP_PG_SCRATCH/wave13-param-nestloop/repro3/ (this repro), repro2/ (the planner's shape: PlannerInfo in
one module, PRoot : PlannerInfo in another, a recursive save/overwrite/restore of curOuterRels; native output
`{ }{ 59847312 4002 }{ 59862696 4001 }` for `{ }{ 12 }{ 12 11 }`), repro1/ (the same with the field declared in
the class itself: correct).

## How it hit loup-postgresql

PRoot (the planner's root) extends the generated PlannerInfo, which declares curOuterRels. create_nestloop_plan
did

```loup
var r = root;                                   # root: PRoot
let saveOuterRels = r.curOuterRels;             # borrowed, no reference
...
r.curOuterRels = bms_union(r.curOuterRels, outerrelids);   # frees the saved set if the field owned it alone
let inner_plan = create_plan_recurse(root, asPath(best_path.innerjoinpath), 0);
r.curOuterRels = saveOuterRels;                 # stores the freed set
```

curOuterRels is None at the top of create_plan, so only a NestLoop planned inside another NestLoop's inner side
(a parameterized NestLoop: regress/indexing#2, psql#78, #80, #173, #207, indexing#107) saved a real Bitmapset. Its
one-member set was freed by the union, restored dangling, and released again by the outer NestLoop's restore:
the double-freed Bitmapset with a one-element list that the earlier narrowing found on the stack, the freed
string buffer in the notYet message, and the stack overflow in the release path once the free list was
corrupt. The IR of the plan runner (runner-a/a.ll in the scratch folder) shows the field load at offset 152 bound
to the local with no retain, the overwrite releasing the old value, and the restore retaining the local.

native-field-let-then-clear.md (make_subplan: `let plan_params = root.plan_params; ... r.plan_params = None`) is
the same bug: plan_params is also a PlannerInfo field read through a PRoot.

Plan runner built with the old let and with variants selected by an environment variable (runner-a):
the old let and the typed let segfault on the six records; a copy (`bms_copy(r.curOuterRels)`) and a rebuild
from the members (match) print exactly the interpreter's plans.

## Workaround in loup-postgresql

create_nestloop_plan saves `bms_copy(r.curOuterRels)` (a call result, owned by the let), and the notYet for
parameterized NestLoops is gone. General rule until this is fixed: do not keep a `let` of an object read from a
field the variable's type inherits (PRoot's PlannerInfo fields, a Plan subclass's Plan fields, a Path subclass's
Path fields) across anything that may overwrite that field; copy it, or read it with `match`.

$LOUP_PG_SCRATCH/wave13-param-nestloop/ir_borrow_scan.py lists, in a kept IR file, unretained field loads bound
to locals whose offset is overwritten later in the same function with the local read afterwards (a heuristic:
offsets are not tied to classes, and overwrites done in callees are not seen). On the plan runner it finds only
create_nestloop_plan among real candidates (the other hits are scalar fields or other objects).
