# Object references that nothing gives back

Found 2026-12-30 on toolchain 2477adfb (both compilers, native): four ways to leak one object, or one list, each time the
code runs. The planner used all four, so every planned statement kept 1-25 KB. `LOUP_ARC_LIVE=1` shows them in small programs.

1. An element read straight off the list a call returns:

   ```loup
   let first = cells(x)[0];        # the list cells() built is never freed
   ```

   Bind the list first, or use a helper that returns the element (`nthCell` in `backend/nodes/list.loup`).

2. A `var` that starts as a loop's `Option` element and is assigned something else later:

   ```loup
   for (c in cells) {              # cells: list[Node?]
       var e = c;
       if (c!.tag == T_RestrictInfo) { let r: RestrictInfo = c! as RestrictInfo; e = r.clause; }
   }
   ```

   The lowering does not know the type of `c`, so `e` is taken for a loan (`classify_arc_binding`, loup#2309's rule), while
   the assignment does take a count: nobody gives it back. `let e0: Node? = c; var e = e0;` states the type and is clean.

3. The same through a cast: `var s: T = x! as T; while (..) { let l: T = s.f! as T; s = l; }`. Write
   `let s0: T = x! as T; var s = s0;`.

4. A field that holds a list or an object, read off a call and stored: `q.push(f(x).fld)`, `o.fld = f(x).fld`,
   `[f(x).fld]`, `c = f(x).fld;`. Bind `f(x)` to a `let` first. Harmless: `let c = f(x).fld`, `return f(x).fld`,
   passing it on as an argument, and fields that hold numbers.

`tools/lint/loaned_vars.py` finds 1 to 3.

Fixed in the pinned toolchain (loup 6aa55c2f): a cast of a loop's element that a function returns
(`for (t in cells(l)) { let x: T = t! as T; if (..) { return x; } }`) leaked a count, and with it the element.

What we ask for: type a for-in variable of a `list[Option[C]]` as the lowering types a declared `Option[C]` local (every
store into the variable must then count as well), and give the temporaries of 1 and 4 an owner.
