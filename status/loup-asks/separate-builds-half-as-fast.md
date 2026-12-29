# `separate = true` gives a program half as fast as the whole-program build

Loup main 082df382cb (after 1.36.2), `loup build --runtime libos`, x86-64, 29 Dec 2026.

Incremental builds work for our server: 1,711 units, 3.5 minutes for all of them against 11 for the whole program, and
seconds for a small change's units. The program they give is much slower, so we cannot use it as our normal build.
The same `.ll`, ms in our benchmark (two servers one after the other, the machine alike):

| Step | separate | whole program |
|---|---|---|
| scan1 | 204 | 52 |
| index build | 658 | 187 |
| update | 1,161 | 393 |
| sort of text | 1,095 | 324 |
| lookups by index | 440 | 153 |
| PL/pgSQL loop | 234 | 78 |

(The two columns were measured on different occasions with different load; the ratio within one evening was about 2.)

**Why:** `compile_ll_to_obj_plan` (loup_llbe.loup) turns off about 40 settings of the `exe:` path: division by
constants, overflow pairs, chain layout, shrink-wrapping, and so on. And a call into another unit is never inlined, so
every list access and count change through a small runtime function stays a call.

**Asked:**

1. For the units of `separate_hosted_objects`, the `exe:` path's settings (they are ordinary x86-64 code; Helios's
   objects keep today's).
2. The bodies of small functions of other units in each unit that calls them, marked `available_externally`, as
   clang's ThinLTO does.
3. `LOUP_LLBE_MAP` in this mode: we need the addresses for our profiler.

**Until then:** `separate = false` in `loup-postgresql.lppkg`, and `tools/build.sh --separate` for a quick look.
