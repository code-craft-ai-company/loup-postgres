#!/usr/bin/env python3
"""
Vendor every upstream PostgreSQL test suite into tests/upstream/, verbatim, at the same relative
paths as upstream (tests/upstream/src/test/regress/..., tests/upstream/contrib/hstore/sql/...), and
keep a hash manifest so drift is detectable.

    python3 -I tools/vendor_tests.py            # copy from third_party/postgresql-<ver>/ and write MANIFEST
    python3 -I tools/vendor_tests.py --check    # verify tests/upstream against its MANIFEST (exit 1 on drift)

What is copied:
  * src/test/** in full (regress, isolation, modules, recovery, subscription, authentication, ssl,
    kerberos, ldap, icu, locale, mb, postmaster, examples, perl test framework, ...);
  * everywhere else under src/ and contrib/: every directory named t, sql, expected, specs, input,
    output, data, test or tests, in full;
  * the Makefile and meson.build of each such directory's parent, because those carry the test
    lists (REGRESS=, ISOLATION=, TAP_TESTS, meson 'tests' dictionaries) the harness needs.
"""
import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = "19.0"
UPSTREAM = ROOT / "third_party" / "postgresql-{}".format(VERSION)
DEST = ROOT / "tests" / "upstream"
MANIFEST = DEST / "MANIFEST"
TEST_DIRS = {"t", "sql", "expected", "specs", "input", "output", "data", "test", "tests"}
SUITE_FILES = ("Makefile", "meson.build")


def selected(upstream):
    """Every upstream file to vendor, as paths relative to the upstream root, sorted."""
    files = set()
    for path in (upstream / "src" / "test").rglob("*"):
        if path.is_file():
            files.add(path.relative_to(upstream))
    for top in ("src", "contrib"):
        for dirpath, dirnames, _ in os.walk(upstream / top):
            here = Path(dirpath)
            rel = here.relative_to(upstream)
            if rel.parts[:2] == ("src", "test"):
                dirnames[:] = []
                continue
            for name in list(dirnames):
                if name not in TEST_DIRS:
                    continue
                for path in (here / name).rglob("*"):
                    if path.is_file():
                        files.add(path.relative_to(upstream))
                for suite_file in SUITE_FILES:
                    if (here / suite_file).is_file():
                        files.add(rel / suite_file)
                dirnames.remove(name)
    return sorted(files)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def vendor():
    if not UPSTREAM.is_dir():
        sys.exit("vendor_tests: {} is missing; run tools/fetch-upstream.sh first".format(UPSTREAM))
    files = selected(UPSTREAM)
    if DEST.exists():
        for child in DEST.iterdir():
            if child.name not in ("README.md",):
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    lines = []
    for rel in files:
        target = DEST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(UPSTREAM / rel, target)
        lines.append("{}  {}".format(sha256(target), rel.as_posix()))
    MANIFEST.write_text("# PostgreSQL {} test suites, vendored verbatim by tools/vendor_tests.py. Do not edit.\n".format(VERSION)
                        + "\n".join(lines) + "\n")
    print("vendored {} files from PostgreSQL {} into {}".format(len(lines), VERSION, DEST.relative_to(ROOT)))


def check():
    if not MANIFEST.is_file():
        sys.exit("vendor_tests: no {}".format(MANIFEST.relative_to(ROOT)))
    expected = {}
    for line in MANIFEST.read_text().splitlines():
        if line and not line.startswith("#"):
            digest, rel = line.split("  ", 1)
            expected[rel] = digest
    present = {p.relative_to(DEST).as_posix() for p in DEST.rglob("*") if p.is_file()} - {"MANIFEST", "README.md"}
    problems = ["missing  " + rel for rel in sorted(set(expected) - present)]
    problems += ["extra    " + rel for rel in sorted(present - set(expected))]
    problems += ["changed  " + rel for rel in sorted(set(expected) & present) if sha256(DEST / rel) != expected[rel]]
    for problem in problems:
        print(problem)
    print("{}: {} files, {} problems".format(MANIFEST.relative_to(ROOT), len(expected), len(problems)))
    sys.exit(1 if problems else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="verify tests/upstream against its MANIFEST")
    args = parser.parse_args()
    check() if args.check else vendor()


if __name__ == "__main__":
    main()
