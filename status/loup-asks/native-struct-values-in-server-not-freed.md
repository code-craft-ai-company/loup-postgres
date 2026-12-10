# Native: struct values held by a class or returned in a cached list are never freed in the server (Loup 1.36.1)

Not filed. Found by wave 12a (status/wave12a-notes.md). On the libOS lane (`loup build --runtime libos`), with
the server's GUC module linked in, struct values that a class instance owns are not released when the instance
dies, and the copies a function makes when it returns a module-level `list[S]` of structs are not released either.
The same shapes in a small program of their own are freed correctly (wave 12a's `census/` micro tests), so the
verdict depends on the rest of the program, like the per-type payload verdict of
native-result-payload-release-disabled.md.

Repro: a native program that imports the server's GUC module (it builds in 1-2 minutes with
`LOUPPATH=<checkout>/source`), with the census builtins:

```loup
@mode(host.native)

from backend.utils.misc.guc import (GucSession);

var LAST_A: int = 0;
var LAST_V: int = 0;

func probe(label: string): void {
    let a = loup_arc_live() as int;
    let v = __loup_runtime_vobj_live_count() as int;
    printErr("[probe] " + label + " objects " + (a - LAST_A).to_string() + " vobj " + (v - LAST_V).to_string());
    LAST_A = a;
    LAST_V = v;
}

func main(): void {
    let base = GucSession();
    probe("base");
    for (var i = 0; i < 100; i = i + 1) { let s = GucSession(); }
    probe("new x100");
    for (var i = 0; i < 100; i = i + 1) { let c = base.copy(); }
    probe("copy x100");
    var sess = base.copy();
    probe("one copy");
    for (var i = 0; i < 100; i = i + 1) {
        safe { sess.setFromSQL("work_mem", Some("4MB"), false); }
    }
    probe("SET work_mem x100");
}
```

At commit a9004b0 (`GVal`, the value of a GUC, a `struct` held in `GucVar` class fields `cur`, `reset` and
`boot`; `UnitConv`, the unit conversion table entry, a `struct` in a module-level list that `unitTable()`
returns):

```
[probe] new x100 objects 0 vobj 85200       # 852 value blocks per GucSession() never freed
[probe] copy x100 objects 0 vobj 127800     # 1278 per copy
```

With `GVal` a class (all fields `let`), new and copy leave 0. `SET work_mem` then still left 25 value blocks
per call (`[probe] SET work_mem x100 objects 1 vobj 2543`): `unitTable()` returns `MEMORY_UNITS`, a
`list[UnitConv]` of 25 structs, and the 25 element copies were never freed. The server now makes `UnitConv` and
datetime's `DateTkn` (the same shape: `datetktbl()` returns a cached `list[DateTkn]`) classes; with `UnitConv` a
class, `SET work_mem x100` leaves 0 value blocks.

Expected: a struct is a value; its copies are released when their owner (the class instance, the returned list)
is released, as in the small program.

Workaround in the server: make an immutable struct that is stored in a class or in a cached table a class.
