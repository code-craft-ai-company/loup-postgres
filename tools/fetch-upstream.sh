#!/usr/bin/env bash
# fetch-upstream.sh — download, verify and unpack the pinned PostgreSQL source.
#
# Usage: tools/fetch-upstream.sh [VERSION]      (default 19.0)
# Result: third_party/postgresql-<VERSION>/ (gitignored). Idempotent: an
# already-verified tarball is not downloaded again, an unpacked tree is kept.
# Only fetches, verifies and unpacks: no build, no test vendoring.
set -euo pipefail

VERSION="${1:-19.0}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${ROOT}/third_party"
NAME="postgresql-${VERSION}"
TARBALL="${NAME}.tar.bz2"
URL="https://ftp.postgresql.org/pub/source/v${VERSION}/${TARBALL}"

mkdir -p "${DEST}/downloads"
cd "${DEST}/downloads"

if [[ ! -f "${TARBALL}.sha256" ]]; then
    curl -fsSL -o "${TARBALL}.sha256.part" "${URL}.sha256"
    mv "${TARBALL}.sha256.part" "${TARBALL}.sha256"
fi
expected="$(awk '{print $1}' "${TARBALL}.sha256")"

verify() { [[ -f "${TARBALL}" ]] && [[ "$(sha256sum "${TARBALL}" | awk '{print $1}')" == "${expected}" ]]; }

if ! verify; then
    curl -fsSL -o "${TARBALL}.part" "${URL}"
    mv "${TARBALL}.part" "${TARBALL}"
    verify || { echo "fetch-upstream: checksum mismatch for ${TARBALL}" >&2; rm -f "${TARBALL}"; exit 1; }
fi
echo "fetch-upstream: ${TARBALL} sha256 ${expected} verified"

if [[ ! -f "${DEST}/${NAME}/COPYRIGHT" ]]; then
    rm -rf "${DEST}/${NAME}.unpacking"
    mkdir -p "${DEST}/${NAME}.unpacking"
    tar -xjf "${TARBALL}" -C "${DEST}/${NAME}.unpacking"
    rm -rf "${DEST:?}/${NAME}"
    mv "${DEST}/${NAME}.unpacking/${NAME}" "${DEST}/${NAME}"
    rmdir "${DEST}/${NAME}.unpacking"
fi
echo "fetch-upstream: ${DEST}/${NAME}"
