#!/usr/bin/env bash
# build-manual-md.sh — regenerate docs/postgresql-19/ (the PostgreSQL manual in markdown).
#
# Usage: PANDOC=/path/to/pandoc tools/docs/build-manual-md.sh [WORKDIR]
#   PANDOC   pandoc >= 3.x (default: `pandoc` on PATH). Built with pandoc 3.14.
#   WORKDIR  scratch directory for the copied DocBook sources (default: a mktemp dir).
#
# Steps: tools/fetch-upstream.sh; copy doc/src/sgml to WORKDIR; generate the tables the
# upstream build generates (version, SQL features, errcodes, keywords, wait events, meson
# targets) with upstream's own Perl generators; convert with convert_pg_manual.py.
# The upstream source tree itself is never modified.
set -euo pipefail

VERSION=19.0
MAJOR=19
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PG="${ROOT}/third_party/postgresql-${VERSION}"
OUT="${ROOT}/docs/postgresql-${MAJOR}"
PANDOC="${PANDOC:-pandoc}"
WORK="${1:-$(mktemp -d)}"

"${ROOT}/tools/fetch-upstream.sh" "${VERSION}" >/dev/null
command -v "${PANDOC}" >/dev/null || { echo "build-manual-md: pandoc not found (set PANDOC)" >&2; exit 1; }

rm -rf "${WORK}/sgml"
mkdir -p "${WORK}"
cp -r "${PG}/doc/src/sgml" "${WORK}/sgml"
S="${WORK}/sgml"
CAT="${PG}/src/backend/catalog"

printf '<!ENTITY version "%s">\n<!ENTITY majorversion "%s">\n' "${VERSION}" "${MAJOR}" > "${S}/version.sgml"
perl "${S}/mk_feature_tables.pl" YES "${CAT}/sql_feature_packages.txt" "${CAT}/sql_features.txt" > "${S}/features-supported.sgml"
perl "${S}/mk_feature_tables.pl" NO "${CAT}/sql_feature_packages.txt" "${CAT}/sql_features.txt" > "${S}/features-unsupported.sgml"
perl "${S}/generate-errcodes-table.pl" "${PG}/src/backend/utils/errcodes.txt" > "${S}/errcodes-table.sgml"
perl "${S}/generate-keywords-table.pl" "${PG}/doc/src/sgml" > "${S}/keywords-table.sgml"
(cd "${S}" && perl "${PG}/src/backend/utils/activity/generate-wait_event_types.pl" --docs \
    "${PG}/src/backend/utils/activity/wait_event_names.txt")
(cd "${S}" && perl generate-targets-meson.pl targets-meson.txt generate-targets-meson.pl > targets-meson.sgml)

rm -rf "${OUT}.new"
python3 -I "${ROOT}/tools/docs/convert_pg_manual.py" --sgml "${S}" --out "${OUT}.new" --pandoc "${PANDOC}"
{ echo "# PostgreSQL COPYRIGHT"; echo; echo '```'; cat "${PG}/COPYRIGHT"; echo '```'; } > "${OUT}.new/COPYRIGHT.md"
rm -rf "${OUT}"
mv "${OUT}.new" "${OUT}"
echo "build-manual-md: $(find "${OUT}" -name '*.md' | wc -l) markdown files in ${OUT}"
