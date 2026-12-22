#!/bin/bash
# Builds tests/native/sysprobe.lphc natively and compares what it prints with tests/native/sysprobe.out. Run it after a
# change to source/port/*_sys.loup, before the long server build. --update writes the expected output.
cd "$(dirname "$0")/.." || exit 1
root=$PWD
. tools/env.sh
unset LOUPPATH
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/p/source" "$work/data"
for d in backend common port timezone; do ln -s "$root/source/$d" "$work/p/source/$d"; done
cp tests/native/sysprobe.lphc "$work/p/source/main.lphc"
cat > "$work/p/sysprobe.lppkg" <<'M'
name = "sysprobe"
version = "1.0.0"
loup = "1.20.0"

[build]
entry = "source/main.lphc"
delivery = "native"
profile = "release"
strict_deps = false
separate = false

[permissions]
grant = ["net", "fs", "proc", "entropy"]
M
(cd "$work/p" && loup build --runtime libos -o probe > build.log 2>&1) || { grep -v warning "$work/p/build.log" | tail -20; exit 1; }
"$work/p/probe" "$work/data" > "$work/out" 2>/dev/null
echo "exit $?" >> "$work/out"
if [ "$1" = --update ]; then cp "$work/out" tests/native/sysprobe.out; exit 0; fi
diff tests/native/sysprobe.out "$work/out" && echo "sysprobe: ok"
