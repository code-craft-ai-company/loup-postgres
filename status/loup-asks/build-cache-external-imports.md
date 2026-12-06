# `loup build` cache misses changes to imported modules outside the package directory

Loup 1.36.0. When `LOUPPATH` points at a directory outside the package, editing a module imported from there and
running `loup build` again prints "up to date (cached)" and keeps the stale binary. Changes to modules inside the
package directory are detected.

Repro: package A with `LOUPPATH=<dir outside A>`; A imports `m` from that dir; build; edit `m`; build again → cached.

Impact here: none today (`LOUPPATH=source` is inside this package). Found during E03.1.

Impact since E09.3: `tools/numeric_native_check.sh` builds a package under `build/numeric_native_check/`
that imports numeric.loup through `LOUPPATH=source`, outside the package: an edit to numeric.loup left the
stale binary ("up to date (cached)"). The script deletes the build fingerprint (`*.loupbuild.fp`) so every
run rebuilds.
