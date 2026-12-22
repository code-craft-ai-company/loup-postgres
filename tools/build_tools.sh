#!/bin/bash
# Builds the command-line tools that are programs of their own (source/bin/*/main.lphc) into build/, each in seconds.
# Usage: tools/build_tools.sh [TOOL...]. (initdb is the server binary: tools/build.sh.)
cd "$(dirname "$0")/.." || exit 1
root=$PWD
. tools/env.sh
unset LOUPPATH
mkdir -p build
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
[ $# -gt 0 ] || set -- $(for d in source/bin/*/main.lphc; do basename "$(dirname "$d")"; done)
bad=0
for tool in "$@"; do
    p="$work/$tool"
    mkdir -p "$p/source"
    for d in backend bin common fe_utils port timezone; do ln -s "$root/source/$d" "$p/source/$d"; done
    # modules are found from the entry file's directory
    cp "source/bin/$tool/main.lphc" "$p/source/main.lphc"
    cat > "$p/$tool.lppkg" <<M
name = "${tool//_/-}"
version = "19.0.0"
loup = "1.20.0"

[build]
entry = "source/main.lphc"
delivery = "native"
profile = "release"
strict_deps = false
separate = false

[permissions]
grant = ["fs", "proc", "entropy"]
M
    if (cd "$p" && loup build --runtime libos -o "$root/build/$tool" > build.log 2>&1); then
        echo "build/$tool"
    else
        grep -v warning "$p/build.log" | tail -15
        bad=1
    fi
done
exit $bad
