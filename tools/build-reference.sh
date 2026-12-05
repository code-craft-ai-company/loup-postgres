#!/usr/bin/env bash
# Build the REFERENCE PostgreSQL 19.0 (never shipped): its client tools drive the upstream test suites
# against the Loup server (psql, pg_regress, isolationtester), and its server is the differential oracle.
# Installs into third_party/pg-ref. Needs gcc, make, perl, zlib and OpenSSL headers; bison, flex and m4
# are taken from Ubuntu packages unpacked into third_party/buildtools (no root needed).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TP="$ROOT/third_party"
SRC="$TP/postgresql-19.0"
BUILD="$TP/pg-ref-build"
PREFIX="$TP/pg-ref"
TOOLS="$TP/buildtools"
JOBS="${JOBS:-2}"
ulimit -c 0
[ -d "$SRC" ] || { echo "build-reference: $SRC missing; run tools/fetch-upstream.sh" >&2; exit 1; }

if [ ! -x "$TOOLS/root/usr/bin/bison" ]; then
    mkdir -p "$TOOLS/debs" && (cd "$TOOLS/debs" && apt-get download bison flex m4)
    for deb in "$TOOLS"/debs/*.deb; do dpkg -x "$deb" "$TOOLS/root"; done
fi
export BISON_PKGDATADIR="$TOOLS/root/usr/share/bison" M4="$TOOLS/root/usr/bin/m4" PATH="$TOOLS/root/usr/bin:$PATH"

mkdir -p "$BUILD"
cd "$BUILD"
if [ ! -f config.status ]; then
    "$SRC/configure" --prefix="$PREFIX" --without-icu --without-readline --with-openssl \
        BISON="$TOOLS/root/usr/bin/bison" FLEX="$TOOLS/root/usr/bin/flex" > configure.log 2>&1
fi
make -j"$JOBS" > make.log 2>&1
make -j"$JOBS" -C src/test/regress > make-regress.log 2>&1
make -j"$JOBS" -C src/test/isolation > make-isolation.log 2>&1
make install > install.log 2>&1
# pg_regress and isolationtester are not installed by `make install`; place them beside psql.
install -m 755 src/test/regress/pg_regress src/test/isolation/isolationtester src/test/isolation/pg_isolation_regress "$PREFIX/bin/"
install -m 755 src/test/regress/regress.so "$PREFIX/lib/" 2>/dev/null || true
"$PREFIX/bin/psql" --version
"$PREFIX/bin/postgres" --version
