#!/usr/bin/env python3
"""Compare the in-memory catalog store with a reference PostgreSQL 19.0 cluster, row by row.

The store side is the dump of tools/catalog/dump_catstore.lpscr (the catalogs as bootstrap leaves them).
The reference side is read over psql with COPY ... TO STDOUT, reg* columns cast to oid, so both sides are in
COPY text format. Rows are matched per catalog by the key of the catalog's first unique index (from the
reference postgres.bki), and each differing column is reported.

Two reference clusters are understood:
  --boot-port: a cluster holding only what `postgres --boot` made (initdb with the post-bootstrap SQL skipped,
               see specs/catalog-store.md); the store must match it exactly, apart from the physical columns.
  --full-port: a normal `initdb --no-locale -E UTF8` cluster; with both ports given, the report also lists
               what initdb's post-bootstrap steps added or changed (boot -> full), to tell expected gaps from bugs.

Usage (stdlib only, run with python3 -I):
  python3 -I tools/catalog/diff_catalog.py --dump store.dump --boot-port 55051 [--full-port 55050]
  python3 -I tools/catalog/diff_catalog.py --run --boot-port 55051      # runs the dumper first (loup run)
Exit status: 0 if the store matches the bootstrap cluster (physical columns aside), 1 otherwise.
"""

import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# pg_class columns that describe physical storage (pages, visibility map); the store does not model them.
PHYSICAL = {
    "pg_class": {"relpages", "relallvisible", "relallfrozen"},
}

REG_TYPES = {"regproc", "regprocedure", "regoper", "regoperator", "regclass", "regtype", "regconfig",
             "regdictionary", "regnamespace", "regrole", "regcollation", "regdatabase"}


def find_pg_ref():
    for base in (ROOT, os.path.join(ROOT, "..", "..", "..")):
        cand = os.path.normpath(os.path.join(base, "third_party", "pg-ref"))
        if os.path.isdir(cand):
            return cand
    return None


def unique_keys(bki_path):
    """catalog -> key columns of its first `declare unique index` in postgres.bki."""
    keys = {}
    pat = re.compile(r"^declare unique index \S+ \d+ on (\S+) using \w+\((.*)\)\s*$")
    with open(bki_path, encoding="utf-8") as f:
        for line in f:
            m = pat.match(line)
            if m and m.group(1) not in keys:
                keys[m.group(1)] = [part.strip().split()[0] for part in m.group(2).split(",")]
    return keys


def read_dump(path):
    """catalog -> (columns, rows); rows are lists of COPY-text fields."""
    cats = {}
    errors = []
    cur = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("#error "):
                errors.append(line[7:])
            elif line.startswith("#end"):
                cur = None
            elif line.startswith("#"):
                parts = line[1:].split("\t")
                cur = parts[0]
                cats[cur] = (parts[1:], [])
            elif cur is not None:
                cats[cur][1].append(line.split("\t"))
    return cats, errors


class Ref:
    def __init__(self, psql, host, port, db):
        self.psql, self.host, self.port, self.db = psql, host, port, db
        self.types = {}

    def query(self, sql):
        out = subprocess.run([self.psql, "-h", self.host, "-p", str(self.port), "-d", self.db, "-XAtq", "-c", sql],
                             check=True, capture_output=True, text=True, encoding="utf-8").stdout
        return out

    def column_types(self, catalog):
        if catalog not in self.types:
            out = self.query("SELECT attname, format_type(atttypid, NULL) FROM pg_attribute "
                             "WHERE attrelid = 'pg_catalog.%s'::regclass AND attnum > 0 ORDER BY attnum" % catalog)
            self.types[catalog] = [tuple(l.split("|", 1)) for l in out.splitlines() if l]
        return self.types[catalog]

    def rows(self, catalog, columns):
        types = dict(self.column_types(catalog))
        exprs = []
        for c in columns:
            t = types.get(c, "")
            if t in REG_TYPES:
                exprs.append('"%s"::oid' % c)
            elif t == "anyarray":
                exprs.append('"%s"::text' % c)
            else:
                exprs.append('"%s"' % c)
        out = self.query("COPY (SELECT %s FROM pg_catalog.%s) TO STDOUT" % (", ".join(exprs), catalog))
        return [l.split("\t") for l in out.split("\n") if l != ""]


def keyed(rows, columns, keycols):
    """key -> row. Without a unique key (pg_depend, pg_shdepend) the whole row plus an occurrence number is
    the key, so the comparison is of multisets of rows."""
    out = {}
    if keycols is None:
        seen = {}
        for r in rows:
            t = tuple(r)
            seen[t] = seen.get(t, 0) + 1
            out[t + ("#%d" % seen[t],)] = r
        return out
    idx = [columns.index(k) for k in keycols]
    for r in rows:
        out[tuple(r[i] for i in idx)] = r
    return out


def compare(columns, a, b, ignore):
    """(only_a, only_b, diffs{col: [(key, va, vb)]}, ndiffrows)"""
    only_a = sorted(k for k in a if k not in b)
    only_b = sorted(k for k in b if k not in a)
    diffs = {}
    ndiff = 0
    for k in a:
        if k not in b:
            continue
        ra, rb = a[k], b[k]
        rowdiff = False
        for i, c in enumerate(columns):
            if ra[i] != rb[i] and c not in ignore:
                diffs.setdefault(c, []).append((k, ra[i], rb[i]))
                rowdiff = True
        ndiff += rowdiff
    return only_a, only_b, diffs, ndiff


def fmtkey(keycols, k):
    if keycols is None:
        return "row(" + ",".join(k[:-1]) + ")"
    return ",".join("%s=%s" % (c, v) for c, v in zip(keycols, k))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump", help="store dump from tools/catalog/dump_catstore.lpscr")
    ap.add_argument("--run", action="store_true", help="run the dumper (loup run) instead of reading --dump")
    ap.add_argument("--superuser", default=os.environ.get("USER", "postgres"))
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--boot-port", type=int, help="bootstrap-only reference cluster")
    ap.add_argument("--boot-db", default="template1")
    ap.add_argument("--full-port", type=int, help="full initdb reference cluster")
    ap.add_argument("--full-db", default="template1")
    ap.add_argument("--pg-ref", default=find_pg_ref(), help="reference install (bin/psql, share/postgres.bki)")
    ap.add_argument("--catalog", action="append", help="only these catalogs")
    ap.add_argument("--samples", type=int, default=3, help="sample rows/values shown per category")
    ap.add_argument("--include-physical", action="store_true", help="also compare relpages/relallvisible/...")
    args = ap.parse_args()

    if not args.pg_ref:
        sys.exit("diff_catalog: reference install not found; pass --pg-ref")
    psql = os.path.join(args.pg_ref, "bin", "psql")
    keys = unique_keys(os.path.join(args.pg_ref, "share", "postgres.bki"))

    if args.run:
        env = dict(os.environ, LOUPPATH=os.path.join(ROOT, "source"))
        out = subprocess.run(["loup", "run", "--allow-all", os.path.join(HERE, "dump_catstore.lpscr"), "--",
                              args.superuser], check=True, capture_output=True, text=True, env=env).stdout
        dump_path = os.path.join(os.environ.get("TMPDIR", "/tmp"), "catstore.dump")
        with open(dump_path, "w", encoding="utf-8") as f:
            f.write(out)
    elif args.dump:
        dump_path = args.dump
    else:
        sys.exit("diff_catalog: give --dump FILE or --run")
    store, errors = read_dump(dump_path)
    if not args.boot_port and not args.full_port:
        sys.exit("diff_catalog: give --boot-port and/or --full-port")

    boot = Ref(psql, args.host, args.boot_port, args.boot_db) if args.boot_port else None
    full = Ref(psql, args.host, args.full_port, args.full_db) if args.full_port else None
    primary = boot or full

    for e in errors:
        print("store bootstrap error: " + e)
    total_bad = len(errors)
    summary = []
    for cat in sorted(store):
        if args.catalog and cat not in args.catalog:
            continue
        columns, srows = store[cat]
        keycols = keys.get(cat)
        ignore = set() if args.include_physical else PHYSICAL.get(cat, set())
        prow = primary.rows(cat, columns)
        s, p = keyed(srows, columns, keycols), keyed(prow, columns, keycols)
        only_s, only_p, diffs, ndiff = compare(columns, s, p, ignore)
        label = "boot" if boot else "full"
        bad = len(only_s) + len(only_p) + ndiff
        total_bad += bad if boot else 0
        line = "%-24s store %5d  %s %5d  missing %4d  extra %4d  differing %4d" % (
            cat, len(s), label, len(p), len(only_p), len(only_s), ndiff)
        post = ""
        if boot and full:
            frow = full.rows(cat, columns)
            f = keyed(frow, columns, keycols)
            add, gone, fdiffs, fnd = compare(columns, f, p, ignore)
            if add or gone or fnd:
                post = "  | post-bootstrap: +%d -%d changed %d (%s)" % (
                    len(add), len(gone), fnd, ",".join("%s:%d" % (c, len(v)) for c, v in sorted(fdiffs.items())))
        summary.append(line + post)
        if bad:
            print("== %s (key %s)" % (cat, ",".join(keycols) if keycols else "whole row"))
            for k in only_p[:args.samples]:
                print("  missing in store: " + fmtkey(keycols, k))
            if len(only_p) > args.samples:
                print("  ... %d more missing" % (len(only_p) - args.samples))
            for k in only_s[:args.samples]:
                print("  extra in store:   " + fmtkey(keycols, k))
            if len(only_s) > args.samples:
                print("  ... %d more extra" % (len(only_s) - args.samples))
            for c, vs in sorted(diffs.items()):
                print("  column %s differs in %d rows" % (c, len(vs)))
                for k, a, b in vs[:args.samples]:
                    print("    %s: store %r, %s %r" % (fmtkey(keycols, k), a[:200], label, b[:200]))
    print()
    print("\n".join(summary))
    if boot:
        print("\nresult: %s (%d differences against the bootstrap-only cluster%s)" % (
            "MATCH" if total_bad == 0 else "DIFFERENT", total_bad,
            "" if args.include_physical else "; physical pg_class columns ignored"))
    return 0 if total_bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
