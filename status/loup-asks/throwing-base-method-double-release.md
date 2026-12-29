# A string from an override of a method that only throws was released twice

Loup main 082df382cb (after 1.36.2), all native lanes, 29 Dec 2026. New since loup#3393's fix.

```loup
class Host { pub func constructor() {} pub func tag(n: int): string { throw ValueError("no tag"); } }
class Real : Host { pub func constructor() { super(); }
    override pub func tag(n: int): string { return "tag " + n.to_string(); } }
func use_tag(h: Host, n: int): int { let t = h.tag(n); return t.length(); }
```

A function that never returns counts as one that hands back a fresh value block. For a method that is wrong: the call
runs an override. Here `t` was released as a value block and again as a string. In the server it was
`PLHost.runUtility`; every `CREATE TABLE AS` in PL/pgSQL damaged the heap.

**Fixed by us** in both compilers on the branch `claude/upbeat-fermat-kkbd4s` of the loup repository (the rule now holds
for plain functions only; test `tests/programs/lang/override_of_a_throwing_method.lphc`). **Asked:** take it into `main`.
