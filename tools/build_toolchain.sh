#!/bin/bash
# Build the pinned Loup toolchain from its sources, for as long as the release that has what we need is not out.
# Usage: tools/build_toolchain.sh LOUP_CHECKOUT PREFIX    (an hour on 4 cores; needs cargo, clang 18, 16 GB)
# Then:  export LOUP_HOME=PREFIX, or make ~/.loup a link to it, and source tools/env.sh.
set -euo pipefail
commit=$(cat "$(dirname "$0")/toolchain-commit")
src=$(cd "$1" && pwd)
mkdir -p "$2"
prefix=$(cd "$2" && pwd)
cd "$src"
have=$(git rev-parse HEAD)
if [ "$have" != "$commit" ]; then
    echo "the checkout is at $have; the project uses $commit (git checkout $commit)" >&2
    exit 1
fi
work="$prefix/.build"
mkdir -p "$work"
CARGO_TARGET_DIR="$work/cargo" cargo build --release
boot="$work/cargo/release/loup-bootstrap"
# three groups side by side: loup-llvm alone takes longer than all the others
units() {
    "$boot" run --allow-all packaging/build-toolchain.lpscr -- --bootstrap "$boot" --no-lto \
        --build-dir "$work/$1" --prefix "$work/$1-out" --units "$2" > "$work/$1.log" 2>&1
}
pids=()
units llvm loup-llvm & pids+=($!)
units llbe loup-llbe,loup-build & pids+=($!)
units front loup-test,loup & pids+=($!)
for p in "${pids[@]}"; do wait "$p" || { echo "a unit failed, see $work/*.log" >&2; exit 1; }; done
for g in llvm llbe front; do cp -r "$work/$g-out/." "$prefix/"; done
cp "$boot" "$prefix/bin/"
"$prefix/bin/loup" --version
echo "installed in $prefix; $work can be deleted"
