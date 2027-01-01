#!/usr/bin/env python3
"""Install the control and script files of the extensions this server implements (what upstream's "make install" in
contrib/ copies to share/extension and share/tsearch_data; the libraries themselves are part of the server, source/contrib/libraries.loup).

    python3 -I tools/contrib/install_extensions.py DIR             # the contrib modules into DIR
    python3 -I tools/contrib/install_extensions.py DIR --tests     # and those of src/test/modules
    python3 -I tools/contrib/install_extensions.py DIR --upstream PATH   # another copy of the PostgreSQL source

DIR is a share directory, or (without the dictionaries' rules) any directory to be named in extension_control_path.
"""
import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


# The directories in contrib/ that no library is named after: intarray's is _int, spi has one library per
# trigger, xml2's is pgxml, and intagg only has SQL files.
# ... and the libraries of the transforms for PL/Python end in 3.
OTHER_DIRS = ["hstore_plpython", "intagg", "intarray", "jsonb_plpython", "ltree_plpython", "spi", "xml2"]

# The languages that no cluster has from the start (src/pl).
LANGUAGES = ["plperl", "plpython", "tcl"]


def upstream_dir():
    """The PostgreSQL source: the checkout's, or for a git worktree the main checkout's."""
    for base in (ROOT, os.path.join(ROOT, "..", "..", "..")):
        path = os.path.join(base, "third_party", "postgresql-19.0")
        if os.path.isdir(os.path.join(path, "contrib")):
            return path
    sys.exit("install_extensions.py: no third_party/postgresql-19.0")


def implemented_modules():
    """moduleLibraries() of source/contrib/libraries.loup."""
    with open(os.path.join(ROOT, "source", "contrib", "libraries.loup"), encoding="utf-8") as f:
        text = f.read()
    body = re.search(r"func moduleLibraries\(\): list\[string\] \{(.*?)\}", text, re.S).group(1)
    return re.findall(r'"([^"]+)"', body)


def install(source, share):
    dest = os.path.join(share, "extension")
    rules = os.path.join(share, "tsearch_data")
    n = 0
    for name in sorted(os.listdir(source)):
        if name.endswith(".rules"):  # the dictionaries' files
            os.makedirs(rules, exist_ok=True)
            shutil.copyfile(os.path.join(source, name), os.path.join(rules, name))
            n += 1
        if name.endswith(".control") or (name.endswith(".sql") and "--" in name):
            shutil.copyfile(os.path.join(source, name), os.path.join(dest, name))
            n += 1
    return n


def install_python(share):
    """The library of PL/Python's interpreter (source/pl/plpython/plpy_files.loup reads it)."""
    n = 0
    for part in ("own", "lib"):
        dest = os.path.join(share, "python", part)
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(os.path.join(ROOT, "source", "port", "python", part), dest)
        n += sum(len(files) for _, _, files in os.walk(dest))
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--tests", action="store_true")
    ap.add_argument("--upstream")
    args = ap.parse_args()
    upstream = args.upstream or upstream_dir()
    dest = os.path.join(args.dir, "extension")
    os.makedirs(dest, exist_ok=True)
    n = 0
    for module in implemented_modules() + OTHER_DIRS:
        source = os.path.join(upstream, "contrib", module)
        if os.path.isdir(source):
            n += install(source, args.dir)
    for language in LANGUAGES:
        n += install(os.path.join(upstream, "src", "pl", language), args.dir)
    n += install_python(args.dir)
    if args.tests:
        modules = os.path.join(upstream, "src", "test", "modules")
        for module in implemented_modules() + ["test_extensions"]:
            if os.path.isdir(os.path.join(modules, module)):
                n += install(os.path.join(modules, module), args.dir)
    print("%d files in %s" % (n, args.dir))


if __name__ == "__main__":
    main()
