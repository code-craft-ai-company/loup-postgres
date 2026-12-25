#!/usr/bin/env python3
"""Compare the node trees two servers make of the same SQL.

    python3 -I tests/harness/tools/diff_trees.py REFPORT LOUPPORT parse|raw|rewritten|plan OUTDIR FILE.sql...

Runs every file in a new database of each server (on 127.0.0.1, as postgres) with the debug_print_* parameter on, after
test_setup.sql when PG_ABS_SRCDIR is set and the file is not test_setup itself. OIDs from 16384 on are renumbered in
the order they appear in a report. Prints one line per file: the reports compared and those that differ; the first
differences go to OUTDIR/NAME.diff.
RESTART: a command that starts the second server anew before each file.
"""
import difflib
import os
import re
import subprocess
import sys

OPTION = {"raw": "debug_print_raw_parse", "parse": "debug_print_parse", "rewritten": "debug_print_rewritten",
          "plan": "debug_print_plan"}
PSQL = os.environ.get("PSQL", "psql")


def psql(port, args, options="", timeout=600):
    env = dict(os.environ, PGOPTIONS=options, PGTZ="UTC")
    p = subprocess.run([PSQL, "-X", "-h", "127.0.0.1", "-p", str(port), "-U", "postgres"] + args, env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    return p.stdout.decode("utf-8", "replace")


def run(port, path, option):
    db = "trees%d" % os.getpid()
    psql(port, ["-d", "postgres", "-c", 'drop database if exists %s' % db])
    psql(port, ["-d", "postgres", "-c", 'create database %s template template0' % db])
    try:
        src = os.environ.get("PG_ABS_SRCDIR")
        if src and os.path.basename(path) != "test_setup.sql":
            psql(port, ["-d", db, "-f", os.path.join(src, "sql/test_setup.sql")])
        return psql(port, ["-d", db, "-a", "-f", path], "-c client_min_messages=log -c %s=on" % option)
    finally:
        psql(port, ["-d", "postgres", "-c", 'drop database if exists %s with (force)' % db])


def reports(text):
    """[(the last echoed lines before it, the normalised tree)]"""
    out, seen, tree, before = [], None, None, []
    for line in text.split("\n"):
        if re.search(r"(LOG|ERROR|NOTICE|WARNING):  ", line):
            if tree is not None:
                out.append((before[-4:], tree))
                tree = None
            if re.search(r"LOG:  (raw parse tree|parse tree|rewritten parse tree|plan):$", line):
                tree, seen = [], {}
            continue
        if tree is None:
            before.append(line)
            continue
        if not re.match(r"DETAIL:  |[ (){}:<]", line):
            if line == "" and tree and tree[-1] != "":
                out.append((before[-4:], tree))
                tree = None
                continue
        tree.append(re.sub(r"(?<![\d.])\d{5,}(?![\d.])", lambda m: number(m.group(0), seen), line.rstrip()))
    if tree is not None:
        out.append((before[-4:], tree))
    return out


def number(s, seen):
    if int(s) < 16384 or int(s) > 4294967295:
        return s
    return "@%d" % seen.setdefault(s, len(seen) + 1)


def main():
    ref, loup, what, outdir = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
    os.makedirs(outdir, exist_ok=True)
    for path in sys.argv[5:]:
        name = os.path.basename(path).replace(".sql", "")
        if os.environ.get("RESTART"):
            subprocess.run(os.environ["RESTART"], shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        a = reports(run(ref, path, OPTION[what]))
        b = reports(run(loup, path, OPTION[what]))
        n, diffs = 0, []
        sm = difflib.SequenceMatcher(None, ["\n".join(t[0]) for t in a], ["\n".join(t[0]) for t in b], False)
        for i, j, size in sm.get_matching_blocks():
            for k in range(size):
                n += 1
                x, y = a[i + k][1], b[j + k][1]
                if x != y:
                    diffs.append("\n".join(a[i + k][0]) + "\n" + "\n".join(
                        list(difflib.unified_diff(x, y, "reference", "loup", lineterm="", n=3))[2:60]) + "\n")
        with open(os.path.join(outdir, name + ".diff"), "w") as f:
            f.write("\n========\n".join(diffs))
        print("%-28s %5d compared %5d differ   (%d / %d reports)" % (name, n, len(diffs), len(a), len(b)), flush=True)


main()
