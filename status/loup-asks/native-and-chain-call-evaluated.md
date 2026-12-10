# Native: `if (a and b and f(x).m())` takes the branch though `a` is false

Found 2026-12-10 on Loup Lite 1.36.1, `loup build --runtime libos`. Interpreted (`loup run` / `loup test`)
is correct. Probably the same family as native-and-guard-clobbers-var.md (an `and` chain miscompiled).

## Symptom

`dropInheritanceDependents` (source/backend/commands/tablecmds.loup), wave 12d's first build:

```
if (not original and obj > 0 and classOf(env.cache, obj).getBool(Anum_pg_class_relispartition)) {
    all.push(obj);      # a partition goes with its parent: not reported
    k = k - 1;
    continue;
}
```

`obj` is a rule standing for itself by its negated OID (`obj < 0`), so `obj > 0` is false and the branch must
not run. Natively it ran: `DROP TABLE wr_log` with a rule of another table depending on it (an `INSERT INTO
wr_log` action) succeeded without the "cannot drop table wr_log because other objects depend on it" error, and
left the rule behind (tests/compat/wire/rules.cases, DROP TABLE wr_log). For `obj < 0`, `classOf` returns a
tuple with no values, so had `getBool` been evaluated it should have thrown an index error; nothing was
thrown either. Views and inheritance children (`obj > 0`, relispartition false) were reported correctly.

The same SQL under the interpreted server (`loup run`) gives the error, as upstream does.

## Workaround in the tree

Nested `if`s and a typed `let` for the call result:

```
var isPart = false;
if (obj > 0 and not original) {
    let pc: CatTuple = classOf(env.cache, obj);
    if (pc.values.length() > 0) { isPart = pc.getBool(Anum_pg_class_relispartition); }
}
if (isPart) { ... }
```

## Repro

Not reduced to a small program. Whole-server: build the commit before wave 12d's fix, then
`CREATE TABLE t (a int PRIMARY KEY, b text); CREATE TABLE l (op text, a int, b text);
CREATE RULE r AS ON UPDATE TO t DO ALSO INSERT INTO l VALUES ('upd', NEW.a, NEW.b); DROP TABLE l;`
(native: DROP TABLE; interpreted and upstream: ERROR 2BP01).
