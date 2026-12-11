#!/usr/bin/env python3
"""The catalogs' sizes and statistics as upstream's initdb leaves them, and a check of a Loup server against them.

Upstream's initdb ends with vacuum_db (`ANALYZE; VACUUM FREEZE;` in template1), so a fresh cluster's catalogs carry
pg_class relpages / reltuples / relallvisible / relallfrozen and pg_statistic rows for every catalog column, and
template0, postgres and every database created later (regression) inherit them. Their physical sizes (block
counts, free space per page, btree levels) are what the planner reads through RelationGetNumberOfBlocks.

The catalog store keeps catalog rows in memory (specs/catalog-store.md), so none of this comes out of it. This
tool reads it from a fresh PostgreSQL 19.0 cluster (`initdb --no-locale -E UTF8`) and writes it as Loup data:

    source/backend/catalog/initdb_stats_rows.loup
        initdbRelStatsRows(): one row per catalog relation, catalog index and catalog TOAST table / index (the
            relations with OIDs below FirstUnpinnedObjectId, 12000: their OIDs are fixed by the catalog headers):
            oid, relkind, relpages, reltuples, relallvisible, relallfrozen, nblocks, btree root level
            (_bt_getrootheight: the metapage's btm_fastlevel), btree leaf pages, free bytes on the leaf pages,
            free bytes on the rightmost leaf, and for heaps the free space of each page as VACUUM records it in
            the free space map (PageGetHeapFreeSpace), comma-separated.
        initdbAttStatsRows(): the pg_statistic rows of those relations, in (starelid, staattnum, stainherit)
            order: starelid, staattnum, stainherit, stanullfrac, stawidth, stadistinct, then per slot stakind,
            staop, stacoll, stanumbers (float4[] text, "" for NULL), the element type of stavalues and stavalues
            (array text, "" for NULL). Fields escape backslash, tab and newline as \\\\, \\t, \\n. Values of the
            reg* types are written as OIDs (upstream keeps them binary; their text is a name that need not
            read back: regprocout qualifies an overloaded name, and regprocin rejects it).

The relations created by initdb's SQL scripts (information_schema's tables) get OIDs from the order of those
scripts and are left out.

    python3 -I tools/catalog/gen_catalog_stats.py                 # make a reference cluster, regenerate
    python3 -I tools/catalog/gen_catalog_stats.py --check         # exit 1 if the committed data is stale
    python3 -I tools/catalog/gen_catalog_stats.py --compare PORT  # compare a running Loup server's template1
                                                                  # (or --db) pg_class figures and pg_statistic
                                                                  # rows of the catalogs with the reference

The reference cluster is made under tests/harness/tmp_check/catstats-ref (initdb, started on --ref-port with
autovacuum off, stopped and removed when done). The comparison runs against a fresh Loup server: catalog DDL
changes what it reports, as it changes upstream's physical sizes.
"""

import argparse
import os
import shutil
import struct
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAIN_REPO = REPO.split('/.claude/worktrees/')[0]
OUT = os.path.join(REPO, 'source', 'backend', 'catalog', 'initdb_stats_rows.loup')
FIRST_UNPINNED_OBJECT_ID = 12000
BLCKSZ = 8192
# MaxHeapTuplesPerPage for 8 kB pages
MAX_HEAP_TUPLES_PER_PAGE = 291
# the reg* types: their values are OIDs
REG_TYPES = {24, 2202, 2203, 2204, 2205, 2206, 3734, 3769, 4089, 4096, 4191}
# the bootstrap superuser's name in the reference cluster: a token the server replaces with its own superuser's
# name (as initdb replaces POSTGRES in postgres.bki); it shows in aclitem values and in pg_authid.rolname's
# statistics
SUPERUSER = 'POSTGRES'

REL_SQL = r"""
select c.oid, c.relkind, c.relam, c.relpages, c.reltuples, c.relallvisible, c.relallfrozen,
       pg_relation_size(c.oid) / 8192, pg_relation_filepath(c.oid)
from pg_class c where c.oid < %d and c.relkind in ('r', 'i', 't') order by c.oid
""" % FIRST_UNPINNED_OBJECT_ID

REGLIST = ', '.join(str(t) for t in sorted(REG_TYPES))
# stavalues' element type: the column's type, its element type for MCELEM (kind 4) slots; reg* values are read
# binary (anyarray_send: aclitem has no send function, so only for those)
STAT_SQL = r"""
select s.starelid, s.staattnum, s.stainherit, s.stanullfrac, s.stawidth, s.stadistinct
""" + ''.join(r""", s.stakind%d, s.staop%d, s.stacoll%d, coalesce(s.stanumbers%d::text, ''),
 case when s.stavalues%d is null then 0 when s.stakind%d = 4 then t.typelem else a.atttypid end,
 case when a.atttypid in (%s) then coalesce(encode(anyarray_send(s.stavalues%d), 'hex'), '') else '' end,
 coalesce(encode(convert_to(s.stavalues%d::text, 'UTF8'), 'hex'), '')
""" % (k, k, k, k, k, k, REGLIST, k, k) for k in range(1, 6)) + r"""
from pg_statistic s join pg_attribute a on a.attrelid = s.starelid and a.attnum = s.staattnum
  join pg_type t on t.oid = a.atttypid
where s.starelid < %d order by 1, 2, 3
""" % FIRST_UNPINNED_OBJECT_ID

# A Loup server's figures (no pg_relation_size / anyarray_send needed)
LOUP_REL_SQL = r"""
select c.oid, c.relkind, c.relpages, c.reltuples, c.relallvisible, c.relallfrozen
from pg_class c where c.oid < %d and c.relkind in ('r', 'i', 't') order by c.oid
""" % FIRST_UNPINNED_OBJECT_ID

LOUP_STAT_SQL = r"""
select s.starelid, s.staattnum, s.stainherit, s.stanullfrac, s.stawidth, s.stadistinct
""" + ''.join(r""", s.stakind%d, s.staop%d, s.stacoll%d, coalesce(s.stanumbers%d::text, ''),
 coalesce(replace(replace(replace(s.stavalues%d::text, E'\\', E'\\\\'), E'\n', E'\\n'), E'\t', E'\\t'), '')
""" % (k, k, k, k, k) for k in range(1, 6)) + r"""
from pg_statistic s where s.starelid < %d order by 1, 2, 3
""" % FIRST_UNPINNED_OBJECT_ID


def bindir():
    for root in (REPO, MAIN_REPO):
        d = os.path.join(root, 'third_party', 'pg-ref', 'bin')
        if os.path.isdir(d):
            return d
    sys.exit('gen_catalog_stats: no third_party/pg-ref/bin (tools/build-reference.sh)')


def psql(port, db, sql, user=None):
    r = subprocess.run([os.path.join(bindir(), 'psql'), '-X', '-h', '127.0.0.1', '-p', str(port), '-d', db]
                       + (['-U', user] if user else []) + [
                        '-At', '-F', '\t', '-v', 'ON_ERROR_STOP=1', '-c', 'set extra_float_digits = 3',
                        '-c', sql], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('gen_catalog_stats: psql on port %s failed: %s' % (port, r.stderr.strip()))
    return [line for line in r.stdout.split('\n') if line and line != 'SET']


class RefCluster:
    """A fresh reference cluster: initdb --no-locale -E UTF8, autovacuum off."""

    def __init__(self, port):
        self.port = port
        self.dir = os.path.join(REPO, 'tests', 'harness', 'tmp_check', 'catstats-ref')
        self.log = self.dir + '.log'

    def __enter__(self):
        if os.path.exists(self.dir):
            shutil.rmtree(self.dir)
        os.makedirs(os.path.dirname(self.dir), exist_ok=True)
        subprocess.run([os.path.join(bindir(), 'initdb'), '-D', self.dir, '--no-locale', '-E', 'UTF8', '-A',
                        'trust', '-U', SUPERUSER], check=True, stdout=subprocess.DEVNULL)
        with open(os.path.join(self.dir, 'postgresql.conf'), 'a') as f:
            f.write("listen_addresses = '127.0.0.1'\nport = %d\nunix_socket_directories = ''\n"
                    "autovacuum = off\n" % self.port)
        subprocess.run([os.path.join(bindir(), 'pg_ctl'), '-D', self.dir, '-w', '-l', self.log, 'start'],
                       check=True, stdout=subprocess.DEVNULL)
        return self

    def __exit__(self, *exc):
        subprocess.run([os.path.join(bindir(), 'pg_ctl'), '-D', self.dir, '-w', 'stop'], stdout=subprocess.DEVNULL)
        shutil.rmtree(self.dir, ignore_errors=True)


def u16(b, off):
    return struct.unpack_from('<H', b, off)[0]


def u32(b, off):
    return struct.unpack_from('<I', b, off)[0]


def heap_free(page):
    """PageGetHeapFreeSpace of one heap page (what VACUUM records in the free space map)."""
    lower, upper = u16(page, 12), u16(page, 14)
    space = upper - lower
    if space < 4:
        return 0
    space -= 4
    nline = (lower - 24) // 4
    if nline >= MAX_HEAP_TUPLES_PER_PAGE:
        unused = any((u32(page, 24 + 4 * i) >> 15) & 3 == 0 for i in range(nline))
        if not unused:
            return 0
    return space


def btree_shape(data):
    """(root level, leaf pages, free bytes on the leaf pages, free bytes on the rightmost leaf) of a btree."""
    level = u32(data, 24 + 20)  # BTMetaPageData.btm_fastlevel after the page header
    leaves = 0
    free = 0
    rightmost = 0
    for blk in range(1, len(data) // BLCKSZ):
        page = data[blk * BLCKSZ:(blk + 1) * BLCKSZ]
        special = u16(page, 16)
        nxt = u32(page, special + 4)
        lvl = u32(page, special + 8)
        flags = u16(page, special + 12)
        if lvl != 0 or flags & (1 << 2):  # internal or deleted (BTP_DELETED)
            continue
        f = u16(page, 14) - u16(page, 12)
        leaves += 1
        free += f
        if nxt == 0:
            rightmost = f
    return level, leaves, free, rightmost


def read_file(port, path):
    rows = psql(port, 'template1', "select encode(pg_read_binary_file('%s'), 'hex')" % path, SUPERUSER)
    return bytes.fromhex(rows[0]) if rows else b''


def parse_array_send(hexdata):
    """(element type, element payloads) of array_send output."""
    b = bytes.fromhex(hexdata)
    ndim, _flags, elemtype = struct.unpack_from('>iiI', b, 0)
    off = 12
    n = 1
    for _ in range(ndim):
        dim, _lb = struct.unpack_from('>ii', b, off)
        off += 8
        n *= dim
    elems = []
    for _ in range(n if ndim else 0):
        ln = struct.unpack_from('>i', b, off)[0]
        off += 4
        if ln < 0:
            elems.append(None)
        else:
            elems.append(b[off:off + ln])
            off += ln
    return elemtype, elems


def esc(s):
    return s.replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n')


def reference_rows(port, reg_as_oids=True):
    subprocess.run([os.path.join(bindir(), 'psql'), '-X', '-h', '127.0.0.1', '-p', str(port), '-d', 'template1',
                    '-U', SUPERUSER, '-q', '-c', 'checkpoint'], check=True)
    rels = []
    for line in psql(port, 'template1', REL_SQL, SUPERUSER):
        oid, kind, am, pages, tuples, allvis, allfrozen, nblocks, path = line.split('\t')
        level, leaves, leaffree, rightfree, pagefree = 0, 0, 0, 0, []
        if int(nblocks) > 0:
            data = read_file(port, path)
            if len(data) != int(nblocks) * BLCKSZ:
                sys.exit('gen_catalog_stats: %s: read %d bytes, expected %d blocks' % (path, len(data), int(nblocks)))
            if kind == 'i' and am == '403':
                level, leaves, leaffree, rightfree = btree_shape(data)
            elif kind in ('r', 't'):
                pagefree = [heap_free(data[i * BLCKSZ:(i + 1) * BLCKSZ]) for i in range(int(nblocks))]
        rels.append('\t'.join([oid, kind, pages, tuples, allvis, allfrozen, nblocks, str(level), str(leaves),
                               str(leaffree), str(rightfree), ','.join(str(x) for x in pagefree)]))
    atts = []
    for line in psql(port, 'template1', STAT_SQL, SUPERUSER):
        f = line.split('\t')
        out = f[0:6]
        out[2] = 't' if f[2] == 't' else 'f'
        for k in range(5):
            kind, op, coll, nums, elemtype, sendhex, text = f[6 + 7 * k:13 + 7 * k]
            text = bytes.fromhex(text).decode('utf-8')
            if sendhex and reg_as_oids:
                _et, elems = parse_array_send(sendhex)
                text = '{' + ','.join('NULL' if e is None else str(struct.unpack('>I', e)[0])
                                      for e in elems) + '}'
            out += [kind, op, coll, esc(nums), elemtype, esc(text)]
        atts.append('\t'.join(out))
    return rels, atts


def loup_str(s):
    out = ['"']
    for ch in s:
        if ch == '\\':
            out.append('\\\\')
        elif ch == '"':
            out.append('\\"')
        elif ch == '\t':
            out.append('\\t')
        elif ch == '\n':
            out.append('\\n')
        elif ch == '\r':
            out.append('\\r')
        elif ord(ch) < 0x20 or ord(ch) == 0x7f:
            out.append('\\u%04x' % ord(ch))
        else:
            out.append(ch)
    out.append('"')
    return ''.join(out)


def emit(rels, atts):
    out = ['@mode(host.dual)\n\n',
           '# GENERATED by tools/catalog/gen_catalog_stats.py from a fresh PostgreSQL 19.0 cluster (initdb --no-locale\n',
           '# -E UTF8: template1 after initdb\'s vacuum_db). DO NOT EDIT.\n',
           '# Regenerate: python3 -I tools/catalog/gen_catalog_stats.py   (stale check: --check)\n',
           '# Row formats: see the tool\'s docstring; read by backend/catalog/catphys.loup.\n\n',
           '## The %d catalog relations with storage: pg_class figures, block count, btree shape, heap page free space.\n'
           % len(rels),
           'pub func initdbRelStatsRows(): list[string] {\n    return [\n']
    for r in rels:
        out.append('        %s,\n' % loup_str(r))
    out.append('    ];\n}\n\n')
    out.append('## The %d pg_statistic rows of the catalogs.\n' % len(atts))
    out.append('pub func initdbAttStatsRows(): list[string] {\n    return [\n')
    for a in atts:
        out.append('        %s,\n' % loup_str(a))
    out.append('    ];\n}\n')
    return ''.join(out)


def compare(ref_port, port, db):
    """Diff a Loup server's catalog pg_class figures and pg_statistic rows against the reference's."""
    with RefCluster(ref_port):
        # reg* values as the reference prints them, as the Loup server is read (text)
        rels, atts = reference_rows(ref_port, reg_as_oids=False)
    want_rel = {}
    for r in rels:
        f = r.split('\t')
        want_rel[f[0]] = '\t'.join(f[0:6])
    want_att = {}
    for a in atts:
        f = a.split('\t')
        key = '\t'.join(f[0:3])
        vals = f[0:6]
        for k in range(5):
            kind, op, coll, nums, _et, text = f[6 + 6 * k:12 + 6 * k]
            vals += [kind, op, coll, nums, text]
        want_att[key] = '\t'.join(vals)
    superuser = psql(port, db, 'select rolname from pg_authid where oid = 10')[0]
    for k in want_att:
        want_att[k] = want_att[k].replace(SUPERUSER, superuser)
    got_rel = {}
    for line in psql(port, db, LOUP_REL_SQL):
        got_rel[line.split('\t')[0]] = line
    got_att = {}
    for line in psql(port, db, LOUP_STAT_SQL):
        f = line.split('\t')
        f[2] = 't' if f[2] == 't' else 'f'
        got_att['\t'.join(f[0:3])] = '\t'.join(f)
    bad = 0
    for name, want, got in (('pg_class', want_rel, got_rel), ('pg_statistic', want_att, got_att)):
        for k in sorted(set(want) | set(got), key=lambda s: [int(x) if x.isdigit() else x for x in s.split('\t')]):
            if want.get(k) != got.get(k):
                bad += 1
                print('%s %s\n  reference: %s\n  loup:      %s' % (name, k.replace('\t', ' '), want.get(k),
                                                                   got.get(k)))
        print('%s: %d rows, %d differ' % (name, len(want), sum(1 for k in set(want) | set(got)
                                                               if want.get(k) != got.get(k))))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ref-port', type=int, default=55690, help='port of the temporary reference cluster')
    ap.add_argument('--check', action='store_true', help='exit 1 if the committed data is stale')
    ap.add_argument('--compare', type=int, metavar='PORT', help='compare the Loup server on PORT')
    ap.add_argument('--db', default='template1', help='database of the Loup server to compare')
    a = ap.parse_args()
    if a.compare:
        sys.exit(compare(a.ref_port, a.compare, a.db))
    with RefCluster(a.ref_port):
        rels, atts = reference_rows(a.ref_port)
    text = emit(rels, atts)
    if a.check:
        old = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
        if old != text:
            print('stale: %s' % os.path.relpath(OUT, REPO))
            sys.exit(1)
        return
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(text)
    print('wrote %s: %d relations, %d pg_statistic rows' % (os.path.relpath(OUT, REPO), len(rels), len(atts)))


if __name__ == '__main__':
    t0 = time.time()
    main()
