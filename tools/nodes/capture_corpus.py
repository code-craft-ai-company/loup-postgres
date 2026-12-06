#!/usr/bin/env python3
"""Capture node trees from a running reference server, for tests/unit/nodes/data/.

    python3 -I tools/nodes/capture_corpus.py --port 55070 --db postgres --db regr -o tests/unit/nodes/data/catalog_trees.txt
    python3 -I tools/nodes/capture_corpus.py --log '<datadir>/log/*.json' -o tests/unit/nodes/data/logged_trees.txt

With --db, every pg_node_tree column of pg_catalog (pg_rewrite.ev_action, pg_attrdef.adbin, pg_proc.prosqlbody,
...) of every database given is read as text and the values are deduplicated (first source wins).

With --log, the trees come instead from a jsonlog server log written with debug_print_parse /
debug_print_rewritten / debug_print_plan on and debug_pretty_print off: parse trees, rewritten queries and
PlannedStmt trees, which hold node types the catalogs never store. The server logs nodeToStringWithLocations
text wrapped by format_node_dump (print.c); the wrapping is undone (and checked by redoing it), so these
records keep their location values: read them back with stringToNodeWithLocations. Those logs are large, so only a covering
subset is kept: going from the smallest tree up, a tree is kept when it shows a node type, a field name, a
float shape or a bitmapset that no tree kept so far shows.

Output: one record per tree, `<source>` TAB `<node tree>`, records separated by an ASCII RS (0x1e) and a
newline (a node tree can hold newlines: outToken escapes one as backslash-newline). tools/nodes/README.md says
how the reference cluster is set up.
"""

import argparse
import glob
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RS = '\x1e'


def psql(bindir, port, db, sql):
    out = subprocess.run([os.path.join(bindir, 'psql'), '-h', '127.0.0.1', '-p', str(port), '-d', db, '-XAt',
                          '-F', '\t', '-R', RS, '-c', sql], capture_output=True, check=True)
    text = out.stdout.decode('utf-8')
    if text.endswith('\n'):
        text = text[:-1]   # psql ends its output with a newline after the last record
    return [r for r in text.split(RS) if r != '']


def from_catalogs(bindir, port, dbs):
    seen = {}
    order = []
    for db in dbs:
        cols = psql(bindir, port, db,
                    "SELECT c.relname, a.attname FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid "
                    "JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'pg_catalog' "
                    "AND c.relkind = 'r' AND a.atttypid = 'pg_node_tree'::regtype AND a.attnum > 0 ORDER BY 1, 2")
        for row in cols:
            rel, att = row.split('\t')
            for v in psql(bindir, port, db,
                          'SELECT %s::text FROM pg_catalog.%s WHERE %s IS NOT NULL ORDER BY 1' % (att, rel, att)):
                if v not in seen:
                    seen[v] = '%s:%s.%s' % (db, rel, att)
                    order.append(v)
    return [(seen[v], v) for v in order]


FEATURE_RES = [
    re.compile(r'\{([A-Z_]+)'),                  # node labels
    re.compile(r' (:[A-Za-z_]+)'),               # field names
    re.compile(r' (-?\d+(?:\.\d+)?e[-+]\d+)'),   # floats in exponent form (outDouble), by shape
    re.compile(r'(\(b(?: \d+)+\))'),             # bitmapsets
]


def features(tree):
    out = set()
    for i, rx in enumerate(FEATURE_RES):
        for m in rx.findall(tree):
            out.add((i, re.sub(r'\d', '9', m) if i == 2 else m))
    return out


LINELEN = 78


def format_node_dump(dump):
    """print.c format_node_dump on bytes: the wrapping debug_print_* applies when debug_pretty_print is off."""
    out = []
    i = 0
    n = len(dump)
    line = b''
    while True:
        line = dump[i:i + LINELEN]
        j = len(line)
        i += j
        if i >= n:
            break
        if dump[i:i + 1] == b' ':
            i += 1
        else:
            k = line.rfind(b' ', 1)
            if k > 0:
                i -= (j - k - 1)
                line = line[:k]
        out.append(line + b'\n')
    if line:
        out.append(line + b'\n')
    return b''.join(out)


def unformat_node_dump(text):
    """The nodeToStringWithLocations text that format_node_dump turned into `text`, or None."""
    data = text.encode('utf-8')
    lines = (data[:-1] if data.endswith(b'\n') else data).split(b'\n')
    parts = [lines[0]]
    for prev, line in zip(lines, lines[1:]):
        # a break replaces one space, except a hard break inside a 78-byte run with no space
        hard = len(prev) == LINELEN and b' ' not in prev[1:]
        parts.append((b'' if hard else b' ') + line)
    s = b''.join(parts)
    if format_node_dump(s) != data:
        return None
    try:
        return s.decode('utf-8')
    except UnicodeDecodeError:
        return None


def from_logs(patterns):
    trees = {}
    skipped = 0
    for pat in patterns:
        for f in sorted(glob.glob(pat)):
            with open(f, encoding='utf-8') as fh:
                for line in fh:
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    m = e.get('message', '')
                    if m in ('parse tree:', 'rewritten parse tree:', 'plan:') and 'detail' in e:
                        t = unformat_node_dump(e['detail'])
                        if t is None:
                            skipped += 1
                        else:
                            trees.setdefault(t, 'log:' + m.rstrip(':').replace(' ', '_'))
    seen = set()
    kept = []
    for t in sorted(trees, key=lambda t: (len(t), t)):
        fs = features(t)
        if fs - seen:
            seen |= fs
            kept.append(t)
    if skipped:
        print('%d logged trees not recovered from the line wrapping' % skipped)
    return [(trees[t], t) for t in kept], len(trees)


def write(path, entries):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        for label, v in entries:
            if RS in v or '\t' in label:
                sys.exit('unexpected separator in a value')
            f.write('%s\t%s%s\n' % (label, v, RS))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bindir', default=os.path.join(REPO, 'third_party', 'pg-ref', 'bin'))
    ap.add_argument('--port', type=int, default=55070)
    ap.add_argument('--db', action='append', default=[])
    ap.add_argument('--log', action='append', default=[], help='jsonlog file pattern (instead of --db)')
    ap.add_argument('-o', '--output', required=True)
    args = ap.parse_args()
    if args.log:
        entries, total = from_logs(args.log)
        write(args.output, entries)
        print('%d of %d distinct logged trees kept, %d bytes -> %s'
              % (len(entries), total, os.path.getsize(args.output), args.output))
        return
    entries = from_catalogs(args.bindir, args.port, args.db or ['postgres'])
    write(args.output, entries)
    print('%d distinct node trees, %d bytes -> %s' % (len(entries), os.path.getsize(args.output), args.output))


if __name__ == '__main__':
    main()
