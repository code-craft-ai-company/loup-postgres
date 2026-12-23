#!/usr/bin/env python3
"""Planner comparison against the PostgreSQL 19.0 reference (E08.1 / E08.3 / E08.9).

The reference logs, for every statement, the rewritten Query (debug_print_rewritten) and the PlannedStmt the
planner made of it (debug_print_plan), as nodeToStringWithLocations text (debug_pretty_print = off, so
print.c's format_node_dump wraps it at 78 bytes; tools/nodes/capture_corpus.py undoes the wrapping). This tool
pairs them into a corpus, and runs the Loup planner over the Query side to compare its PlannedStmt text byte
for byte (costs included). The parse analysis is not needed: the Loup side starts from stringToNode(Query).

    capture   run SQL files on a reference server with the debug_print_* settings, read its jsonlog, write a
              corpus of (label, class, statement, rewritten Query, reference plan or planning error)
    compare   run the plan runner (tests/harness/tools/plan_runner/) over a corpus and report identical /
              different counts and the gap categories. --runner is an executable taking the input file (and the
              optional stats file): the libOS native build of the runner, or a script that does
              `loup run main.loup "$@"` in that folder. Prefer the native build (~2.4 s for the regress corpus
              vs ~160 s interpreted); it gives identical output since the optimizer binds forced unwraps with
              explicit types (status/loup-asks/libos-path-over-release.md).

Classes: `tablefree` (no relation in any range table, at any level), `catalog` (only relations with OIDs
below FirstNormalObjectId), `user` (anything else: skipped). Statements whose trees mention any object
created after initdb (OID >= 16384) are classed `user` too.

Reference cluster (private, stopped when done):
    initdb -D tests/harness/tmp_check/planref --no-locale -E UTF8 -A trust
    postgresql.conf: listen_addresses='127.0.0.1', port=55150, unix_socket_directories='', autovacuum=off,
                     logging_collector=on, log_destination='jsonlog', debug_pretty_print=off
    pg_ctl -D tests/harness/tmp_check/planref -w start ... pg_ctl -D tests/harness/tmp_check/planref -w stop

Catalog scans: upstream estimates a relation's size from pg_class (relpages, reltuples, relallvisible, set by
initdb's VACUUM / ANALYZE) and its current number of blocks; column widths come from pg_statistic. The catalog
store has neither yet, so `capture --stats` also writes those figures for the database the corpus ran in, and
the runner hands them to the planner (PlannerEnv's relation-statistics hook). The tests change the catalogs'
sizes as they run, so the figures are taken at plan time: capture compiles tests/harness/tools/plan_stats/
(a planner_hook that logs the pg_class figures, block counts and btree heights of the catalogs a statement
reads, as they are when it is planned) and loads it by path into the test sessions; each record gets a stats
section of its own (`<label>/<test>#<k>`) with the figures logged since the previous record, and every test
ends with a section of the figures read after it (pg_statistic included). `catalog-unstable` still marks the
records of catalogs whose figures changed during their test (informational: they now plan with the figures
of their own time).
"""

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools', 'nodes'))
from capture_corpus import unformat_node_dump  # noqa: E402

RS = '\x1e'
US = '\x1f'
FIRST_NORMAL_OBJECT_ID = 16384

# OID-valued fields of the parse / plan nodes (a value >= 16384 there means a user object)
OID_KEYS = re.compile(
    r':(relid|funcid|opno|opfuncid|consttype|constcollid|vartype|varcollid|aggfnoid|aggtype|aggcollid|'
    r'inputcollid|resulttype|resultcollid|funcresulttype|funccollid|opresulttype|opcollid|typeId|collOid|'
    r'paramtype|paramcollid|winfnoid|wintype|wincollid|eqop|sortop|row_typeid|array_typeid|element_typeid|'
    r'minmaxtype|minmaxcollid|coalescetype|coalescecollid|casetype|casecollid|resultcollid|hashfuncid|'
    r'negfuncid|ctecolcollations|ctecoltypes) (\d+)')


# third_party/ is not committed: a worktree under .claude/worktrees/ uses the main checkout's
MAIN_REPO = REPO.split('/.claude/worktrees/')[0]


def default_bindir():
    return os.path.join(MAIN_REPO, 'third_party', 'pg-ref', 'bin')


def classify(query_text):
    """'tablefree', 'catalog' or 'user' for a rewritten Query list text."""
    rels = [int(m.group(1)) for m in re.finditer(r':rtekind 0 :relid (\d+)', query_text)]
    for m in OID_KEYS.finditer(query_text):
        if int(m.group(2)) >= FIRST_NORMAL_OBJECT_ID:
            return 'user'
    for m in re.finditer(r':(ctecoltypes|ctecolcollations|coltypes|colcollations|funccoltypes) \(o([ \d]*)\)',
                         query_text):
        if any(int(x) >= FIRST_NORMAL_OBJECT_ID for x in m.group(2).split()):
            return 'user'
    if not rels:
        return 'tablefree'
    if all(r < FIRST_NORMAL_OBJECT_ID for r in rels):
        return 'catalog'
    return 'user'


def split_queries(list_text):
    """The top-level `{QUERY ...}` elements of a `({QUERY ...} ...)` list text."""
    out = []
    depth = 0
    start = None
    i = 0
    n = len(list_text)
    while i < n:
        c = list_text[i]
        if c == '\\':
            i += 2
            continue
        if c == '"':
            # strings are not quoted in node text except inside tokens; nothing to do
            pass
        if c == '{':
            if depth == 0:
                start = i
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0 and start is not None:
                out.append(list_text[start:i + 1])
                start = None
        i += 1
    return out


def log_positions(logdir):
    """{jsonlog file: number of lines} now, so a capture reads only what its own statements log."""
    out = {}
    for f in glob.glob(os.path.join(logdir, '*.json')):
        with open(f, encoding='utf-8') as fh:
            out[f] = sum(1 for _ in fh)
    return out


STATS_LOG = 'diff_plan stats: '


def pair_entries(entries, label_prefix):
    """(statement, query_text, expected, stats lines) records: expected is 'PLAN\t<text>' or
    'ERROR\t<state>\t<msg>'; the stats lines are the plan_stats module's `rel` lines logged since the
    previous record (the figures the planner read)."""
    out = []
    pending = {}   # pid -> list of [statement, [query texts], index of the next query to plan]
    counters = {}
    statlines = {}  # pid -> plan_stats lines not yet attached to a record
    skipped = 0
    for e in entries:
        pid = e.get('pid')
        msg = e.get('message', '')
        if msg.startswith(STATS_LOG):
            statlines.setdefault(pid, []).append(msg[len(STATS_LOG):])
            continue
        if msg == 'rewritten parse tree:' and 'detail' in e:
            t = unformat_node_dump(e['detail'])
            if t is None:
                skipped += 1
                pending.pop(pid, None)
                continue
            qs = []
            for q in split_queries(t[1:-1] if t.startswith('(') else t):
                if q.startswith('{QUERY :commandType 6 '):
                    # CMD_UTILITY: EXPLAIN, CREATE TABLE AS and DECLARE CURSOR plan their inner Query (the
                    # runner unwraps them); any other utility statement plans nothing of its own (the plans
                    # logged while it runs are of internal queries, or of a prepared statement)
                    if (':utilityStmt {EXPLAINSTMT ' in q or ':utilityStmt {CREATETABLEASSTMT ' in q or
                            ':utilityStmt {DECLARECURSORSTMT ' in q):
                        qs.append(q)
                    continue
                qs.append(q)
            pending[pid] = [e.get('statement', ''), qs, 0]
        elif msg == 'plan:' and 'detail' in e:
            p = pending.get(pid)
            t = unformat_node_dump(e['detail'])
            if p is None or p[2] >= len(p[1]):
                continue
            q = p[1][p[2]]
            p[2] += 1
            if t is None:
                skipped += 1
                continue
            counters[pid] = counters.get(pid, 0) + 1
            out.append((p[0], q, 'PLAN\t' + t, statlines.pop(pid, [])))
        elif e.get('error_severity') == 'ERROR':
            p = pending.get(pid)
            if p is not None and p[2] < len(p[1]):
                q = p[1][p[2]]
                out.append((p[0], q, 'ERROR\t%s\t%s' % (e.get('state_code', ''), e.get('message', '')),
                            statlines.pop(pid, [])))
            pending.pop(pid, None)
    # lines logged after the last record still describe the catalogs from then on
    rest = [l for ls in statlines.values() for l in ls]
    if rest:
        out.append((None, None, None, rest))
    return out, skipped


def extract_node(s, i):
    """The `{...}` node text starting at s[i]."""
    if i >= len(s) or s[i] != '{':
        return None
    depth = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == '\\':
            j += 2
            continue
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return s[i:j + 1]
        j += 1
    return None


def psql(bindir, port, db, args, env=None, cwd=None, inp=None):
    return subprocess.run([os.path.join(bindir, 'psql'), '-X', '-h', '127.0.0.1', '-p', str(port), '-d', db,
                           '-v', 'ON_ERROR_STOP=0', '-q'] + args, env=env, cwd=cwd, input=inp,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)


def capture(a):
    bindir = a.bindir or default_bindir()
    logdir = os.path.join(a.datadir, 'log')
    regress = os.path.join(REPO, 'tests', 'upstream', 'src', 'test', 'regress')
    libdir = os.path.join(MAIN_REPO, 'third_party', 'pg-ref-build', 'src', 'test', 'regress')
    before = log_positions(logdir)
    db = a.db
    if a.createdb:
        subprocess.run([os.path.join(bindir, 'dropdb'), '-h', '127.0.0.1', '-p', str(a.port), '--if-exists', db],
                       check=True)
        subprocess.run([os.path.join(bindir, 'createdb'), '-h', '127.0.0.1', '-p', str(a.port), db], check=True)
    for setup in a.setup:
        psql(bindir, a.port, db, ['-f', os.path.join(regress, 'sql', setup + '.sql'), '-v', 'abs_srcdir=' + regress,
                                  '-v', 'abs_builddir=' + regress, '-v', 'libdir=' + os.path.abspath(libdir)],
             cwd=regress)
    env = dict(os.environ)
    env['PGOPTIONS'] = ('-c debug_print_rewritten=on -c debug_print_plan=on -c debug_pretty_print=off '
                        '-c log_min_error_statement=log')
    if a.stats:
        # the catalog figures each statement was planned with (tests/harness/tools/plan_stats/)
        env['PGOPTIONS'] += ' -c session_preload_libraries=' + build_plan_stats(bindir, a.workdir)
    # Catalog statistics after each test: the runner plans a test's records with the figures at its end
    # (`set` sections of the stats file, named by the record labels). A catalog record that reads a catalog
    # whose figures changed during its test saw other figures: it is classed `catalog-unstable`.
    stats_sets = []
    changed = {}
    prev = read_stats(bindir, a.port, db) if a.stats else None
    start = prev
    for t in a.tests:
        path = t if t.endswith('.sql') else os.path.join(regress, 'sql', t + '.sql')
        name = os.path.basename(path)[:-4]
        psql(bindir, a.port, db, ['-f', path, '-v', 'abs_srcdir=' + regress, '-v', 'abs_builddir=' + regress,
                                  '-v', 'libdir=' + os.path.abspath(libdir)], env=env, cwd=regress)
        run_marker(bindir, a.port, db, name)
        if a.stats:
            cur = read_stats(bindir, a.port, db)
            changed[name] = {int(x.split('\t')[1]) for x in set(cur) ^ set(prev) if not x.startswith('end\t')}
            stats_sets.append((name, cur))
            prev = cur
    time.sleep(1.0)
    entries = []
    for f in sorted(glob.glob(os.path.join(logdir, '*.json'))):
        with open(f, encoding='utf-8') as fh:
            for k, line in enumerate(fh):
                if k < before.get(f, 0):
                    continue
                try:
                    entries.append(json.loads(line))
                except ValueError:
                    continue
    # the entries of each test end at its marker line
    groups = []
    cur_entries = []
    for e in entries:
        msg = e.get('message', '')
        if msg.startswith(MARKER):
            groups.append((msg[len(MARKER):], cur_entries))
            cur_entries = []
        else:
            cur_entries.append(e)
    recs = []
    skipped = 0
    mispaired = 0
    for name, es in groups:
        r, sk = pair_entries(es, '')
        skipped += sk
        for stmt, q, exp, lines in r:
            if q is None:
                recs.append((name, None, None, None, lines))
                continue
            if exp.startswith('PLAN\t') and not same_statement(q, exp[5:]):
                mispaired += 1
                recs.append((name, None, None, None, lines))
                continue
            recs.append((name, stmt, q, exp, lines))
    seen = set()
    n = {}
    out = []
    # plan-time figures: every kept record gets a stats section of its own, `<label>/<test>#<k>`, with the
    # lines logged since the previous kept record (those of dropped records included)
    plan_sections = {}
    carry = []
    kept_in_test = {}
    for name, stmt, q, exp, lines in recs:
        carry.extend(lines)
        if q is None:
            continue
        cls = classify(q)
        if cls != 'user' and exp.startswith('PLAN\t') and \
                q.count('{PARAM :paramkind 0 ') > exp.count('{PARAM :paramkind 0 '):
            # a custom plan made with the parameter values, which the log does not show
            cls = 'paramvalues'
        if cls == 'catalog' and a.stats:
            rels = {int(m.group(1)) for m in re.finditer(r':rtekind 0 :relid (\d+)', q)}
            if rels & changed.get(name, set()):
                cls = 'catalog-unstable'
        n[cls] = n.get(cls, 0) + 1
        if cls in ('user', 'paramvalues'):
            continue
        key = (q, exp)
        if key in seen:
            continue
        seen.add(key)
        k = kept_in_test.get(name, 0)
        kept_in_test[name] = k + 1
        rlabel = '%s#%d' % (name, k)
        plan_sections.setdefault(name, []).append((rlabel, carry))
        carry = []
        out.append((rlabel, cls, stmt, q, exp))
    mode = 'a' if a.append else 'w'
    with open(a.output, mode, encoding='utf-8', newline='') as f:
        for name, cls, stmt, q, exp in out:
            for v in (cls, stmt, q, exp):
                if RS in v or US in v:
                    sys.exit('unexpected separator')
            f.write(US.join([a.label + '/' + name, cls, stmt, q, exp]) + RS + '\n')
    print('paired %d (%s), %d unwrap failures, %d mispaired dropped; wrote %d distinct' %
          (sum(1 for r in recs if r[1] is not None), ', '.join('%s %d' % kv for kv in sorted(n.items())), skipped, mispaired, len(out)))
    if a.stats:
        # each section lists the lines that changed since the previous one (the first: all of them); the
        # runner applies the sections in order up to the one a record names
        with open(a.stats, 'a' if a.append else 'w', encoding='utf-8') as f:
            last = {}
            # what held before the first test: its statements were planned with these column statistics
            f.write('set\t%s/start\n' % a.label)
            for line in start:
                f.write(line + '\n')
                fs = line.split('\t')
                last[tuple(fs[:4]) if fs[0] == 'att' else tuple(fs[:2])] = line
            for name, st in stats_sets:
                for rlabel, lines in plan_sections.get(name, []):
                    f.write('set\t%s/%s\n' % (a.label, rlabel))
                    for line in lines:
                        f.write(line + '\n')
                        # the runner now holds this figure: the end-of-test delta is taken against it
                        last[tuple(line.split('\t')[:2])] = line
                f.write('set\t%s/%s\n' % (a.label, name))
                for line in st:
                    fs = line.split('\t')
                    key = tuple(fs[:4]) if fs[0] == 'att' else tuple(fs[:2])
                    if last.get(key) != line:
                        f.write(line + '\n')
                        last[key] = line


def build_plan_stats(bindir, workdir):
    """Compiles tests/harness/tools/plan_stats/plan_stats.c against the reference's server headers into
    workdir; returns the module's absolute path (loaded by path, nothing is installed)."""
    src = os.path.join(HERE, 'plan_stats', 'plan_stats.c')
    out = os.path.abspath(os.path.join(workdir, 'plan_stats.so'))
    inc = subprocess.run([os.path.join(bindir, 'pg_config'), '--includedir-server'], capture_output=True,
                         text=True, check=True).stdout.strip()
    os.makedirs(workdir, exist_ok=True)
    subprocess.run(['cc', '-O2', '-fPIC', '-shared', '-I' + inc, src, '-o', out], check=True)
    return out


MARKER = 'diff_plan: end of test '


def run_marker(bindir, port, db, name):
    """A LOG line in the server log after a test: the entries before it belong to that test."""
    subprocess.run([os.path.join(bindir, 'psql'), '-X', '-h', '127.0.0.1', '-p', str(port), '-d', db, '-q', '-c',
                    "do $m$ begin raise log '%s%s'; end $m$" % (MARKER, name.replace("'", ''))],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def stmt_bounds(text):
    """(stmt_location, stmt_len) of a Query / PlannedStmt text (its last fields)."""
    m = re.search(r':stmt_location (-?\d+) :stmt_len (\d+)\}$', text.rstrip())
    return m.groups() if m else None


def same_statement(q, plan):
    """False when the logged plan cannot be the plan of the rewritten Query: another statement's, logged in
    between (a SQL function run while planning, whose rewritten tree was logged before)."""
    if q.startswith('{QUERY :commandType 6 '):
        return True
    a = stmt_bounds(q)
    b = stmt_bounds(plan)
    if a is not None and b is not None and a != b:
        return False
    qc = re.match(r'\{QUERY :commandType (\d+)', q)
    pc = re.match(r'\{PLANNEDSTMT :commandType (\d+)', plan)
    return not (qc and pc and qc.group(1) != pc.group(1))


STATS_SQL = r"""
select c.oid, c.relpages, c.reltuples, c.relallvisible, c.relallfrozen,
       pg_relation_size(c.oid) / current_setting('block_size')::int as nblocks,
       case when c.relam = 403 and pg_relation_size(c.oid) > 0 then
         (select get_byte(b, 44) + get_byte(b, 45) * 256 from pg_read_binary_file(pg_relation_filepath(c.oid), 0, 64) b)
       else 0 end as btree_fastlevel
from pg_class c where c.oid < 16384 and c.relkind in ('r', 'i', 't', 'm') order by c.oid;
"""

# one att line: starelid, staattnum, stainherit, stawidth, stanullfrac, stadistinct, then the five slots
# (stakind, staop, stacoll, stanumbers as float4[] text, stavalues as array text with backslash, newline and
# tab escaped as \\, \n, \t)
WIDTH_SQL = r"""
select s.starelid, s.staattnum, s.stainherit, s.stawidth, s.stanullfrac, s.stadistinct
""" + ''.join(r""", s.stakind%d, s.staop%d, s.stacoll%d, coalesce(s.stanumbers%d::text, ''),
 coalesce(replace(replace(replace(s.stavalues%d::text, E'\\', E'\\\\'), E'\n', E'\\n'), E'\t', E'\\t'), '')
""" % (k, k, k, k, k) for k in range(1, 6)) + r"""
from pg_statistic s where s.starelid < 16384 order by 1, 2, 3;
"""


# one end line per btree index get_actual_variable_range could read (no predicate, a plain first column): the
# index, the column's type and its least and greatest values as an array's text (escaped as stavalues are; a regproc as
# its number, for its name can be ambiguous). The first query writes the statement that gathers them.
ENDS_SQL = r"""
select string_agg(format('select %1$s, %2$s, replace(replace(replace((select array[(select %3$I%5$s from only %4$s
 where %3$I is not null order by %3$I limit 1), (select %3$I%5$s from only %4$s where %3$I is not null
 order by %3$I desc limit 1)]::text), E''\\'', E''\\\\''), E''\n'', E''\\n''), E''\t'', E''\\t'')',
 i.indexrelid::int8, t.oid::int8, a.attname, i.indrelid::regclass, case when t.oid = 24 then '::oid' else '' end),
 ' union all ' order by i.indexrelid)
from pg_index i join pg_class c on c.oid = i.indexrelid join pg_attribute a on a.attrelid = i.indrelid and
 a.attnum = i.indkey[0] join pg_type t on t.oid = a.atttypid
where c.relam = 403 and i.indpred is null and i.indrelid < 16384 and t.typarray <> 0 and t.typcategory <> 'A';
"""


def read_stats(bindir, port, db):
    """The stats-file lines (`rel\t...`, `att\t...`, `end\t...`) of the catalogs of db."""
    def q(sql):
        r = subprocess.run([os.path.join(bindir, 'psql'), '-X', '-h', '127.0.0.1', '-p', str(port), '-d', db,
                            '-At', '-F', '\t', '-c', 'checkpoint; set extra_float_digits = 3; ' + sql],
                           capture_output=True, text=True, check=True)
        return [l for l in r.stdout.splitlines() if l and l not in ('SET', 'CHECKPOINT')]
    ends = [l for l in q(q(ENDS_SQL.replace('\n', ' '))[0]) if '\t{' in l and 'NULL' not in l]
    return (['rel\t' + l for l in q(STATS_SQL)] + ['att\t' + l for l in q(WIDTH_SQL)] +
            ['end\t' + l for l in ends])


def write_stats(bindir, port, db, path):
    """Relation sizes and pg_statistic summaries of the catalogs, one line each (the runner's stats file)."""
    with open(path, 'w', encoding='utf-8') as f:
        for l in read_stats(bindir, port, db):
            f.write(l + '\n')


def read_corpus(path):
    with open(path, encoding='utf-8') as f:
        data = f.read()
    out = []
    for rec in data.split(RS + '\n'):
        if not rec:
            continue
        label, cls, stmt, q, exp = rec.split(US)
        out.append((label, cls, stmt, q, exp))
    return out


def gap_category(got, exp):
    if got.startswith('ERROR\t'):
        parts = got.split('\t')
        msg = parts[2] if len(parts) > 2 else ''
        m = re.match(r'(planner: \w+[^:]*|internal function "[^"]*" is not implemented yet)', msg)
        if m:
            c = m.group(1)
            if c.startswith('internal function'):
                return 'fmgr: function not implemented'
            return c
        if exp.startswith('ERROR\t'):
            return 'error text differs'
        return 'error: ' + msg[:60]
    if exp.startswith('ERROR\t'):
        return 'reference errors, Loup planned'
    # first differing field label
    i = 0
    while i < len(got) and i < len(exp) and got[i] == exp[i]:
        i += 1
    j = exp.rfind(' :', 0, i + 1)
    k = exp.find(' ', j + 2)
    field = exp[j + 2:k] if j >= 0 else '?'
    node = exp.rfind('{', 0, i)
    nk = exp.find(' ', node)
    return 'differs at %s.%s' % (exp[node + 1:nk], field)


# ---- session settings: the SET / RESET statements of a test's SQL file in force at each of its statements

def split_sql(text):
    """The statements of a psql script (semicolon-terminated; quotes, dollar quotes and comments respected;
    backslash meta-command lines are statements of their own)."""
    out = []
    cur = []
    i = 0
    n = len(text)
    at_line_start = True
    while i < n:
        c = text[i]
        if at_line_start and c == '\\' and not ''.join(cur).strip():
            j = text.find('\n', i)
            j = n if j < 0 else j
            out.append(text[i:j])
            cur = []
            i = j
            continue
        at_line_start = c == '\n'
        if c == '-' and text.startswith('--', i):
            j = text.find('\n', i)
            j = n if j < 0 else j
            cur.append(' ')
            i = j
            continue
        if c == '/' and text.startswith('/*', i):
            depth = 0
            j = i
            while j < n:
                if text.startswith('/*', j):
                    depth += 1
                    j += 2
                elif text.startswith('*/', j):
                    depth -= 1
                    j += 2
                    if depth == 0:
                        break
                else:
                    j += 1
            cur.append(' ')
            i = j
            continue
        if c == "'":
            j = i + 1
            while j < n:
                if text[j] == "'" and text.startswith("''", j):
                    j += 2
                elif text[j] == "'":
                    break
                else:
                    j += 1
            cur.append(text[i:j + 1])
            i = j + 1
            continue
        if c == '$':
            m = re.match(r'\$([A-Za-z_][A-Za-z_0-9]*)?\$', text[i:])
            if m and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == '_')):
                tag = m.group(0)
                j = text.find(tag, i + len(tag))
                j = n if j < 0 else j + len(tag)
                cur.append(text[i:j])
                i = j
                continue
        if c == ';':
            st = ''.join(cur).strip()
            if st:
                out.append(st)
            cur = []
            i += 1
            continue
        cur.append(c)
        i += 1
    st = ''.join(cur).strip()
    if st:
        out.append(st)
    return out


def norm_stmt(t):
    t = re.sub(r'--[^\n]*', ' ', t)
    return ' '.join(t.replace(';', ' ').split())


SET_RE = re.compile(r'^SET\s+(?:(SESSION|LOCAL)\s+)?([A-Za-z_][A-Za-z_0-9.]*)\s*(?:=|\s+TO\s+)(.*)$', re.I | re.S)
RESET_RE = re.compile(r'^RESET\s+([A-Za-z_][A-Za-z_0-9.]*)\s*$', re.I)
END_RE = re.compile(r'^(COMMIT|ROLLBACK|END|ABORT)\b', re.I)
BEGIN_RE = re.compile(r'^(BEGIN|START\s+TRANSACTION)\b', re.I)
ABORT_RE = re.compile(r'^(ROLLBACK|ABORT)\s*(?:WORK|TRANSACTION)?\s*;?\s*$', re.I)


def settings_track(stmts):
    """[(normalized statement, settings string)]: the non-default settings in force when each statement ran."""
    session = {}
    local = {}
    # the session settings at BEGIN: a ROLLBACK undoes the SETs made in the transaction
    snap = None
    out = []
    for st in stmts:
        cur = dict(session)
        cur.update(local)
        out.append((norm_stmt(st), '\t'.join('%s=%s' % kv for kv in sorted(cur.items()))))
        m = SET_RE.match(st)
        if m:
            name = m.group(2).lower()
            val = m.group(3).strip().strip("'").strip('"')
            if val.lower() == 'default':
                (local if m.group(1) and m.group(1).upper() == 'LOCAL' else session).pop(name, None)
            elif m.group(1) and m.group(1).upper() == 'LOCAL':
                local[name] = val
            else:
                session[name] = val
            continue
        m = RESET_RE.match(st)
        if m:
            if m.group(1).lower() == 'all':
                session.clear()
            else:
                session.pop(m.group(1).lower(), None)
            continue
        if BEGIN_RE.match(st):
            snap = dict(session)
            continue
        if ABORT_RE.match(st.strip()):
            if snap is not None:
                session = snap
            snap = None
            local.clear()
            continue
        if END_RE.match(st) and not re.match(r'^ROLLBACK\s+(TO|PREPARED)\b', st, re.I):
            snap = None
            local.clear()
    return out


def record_settings(recs, sqldir=None):
    """The settings string of each record, from its test's SQL file (tests/upstream/.../sql/<test>.sql, or in `sqldir`)."""
    regress = sqldir or os.path.join(REPO, 'tests', 'upstream', 'src', 'test', 'regress', 'sql')
    tracks = {}
    pos = {}
    out = []
    for label, cls, stmt, q, exp in recs:
        test = label.split('/', 1)[-1].split('#', 1)[0]
        if test not in tracks:
            path = os.path.join(regress, test + '.sql')
            try:
                with open(path, encoding='utf-8', errors='surrogateescape') as fh:
                    tracks[test] = settings_track(split_sql(fh.read()))
            except OSError:
                tracks[test] = []
            pos[test] = 0
        tr = tracks[test]
        key = norm_stmt(stmt)
        found = -1
        for j in list(range(pos[test], len(tr))) + list(range(0, pos[test])):
            if tr[j][0] == key:
                found = j
                break
        if found >= 0:
            pos[test] = found
            out.append(tr[found][1])
        elif tr:
            out.append(tr[min(pos[test], len(tr) - 1)][1])
        else:
            out.append('')
    return out


def compare(a):
    recs = read_corpus(a.corpus)
    if a.cls:
        recs = [r for r in recs if r[1] in a.cls]
    inp = os.path.join(a.workdir, 'compare_input.txt')
    os.makedirs(a.workdir, exist_ok=True)
    with open(inp, 'w', encoding='utf-8', newline='') as f:
        sets = record_settings(recs, a.sqldir)
        for (label, cls, stmt, q, exp), st in zip(recs, sets):
            # the stats section the runner plans the record with (that of its test)
            if a.stats:
                f.write('@stats ' + label + '\n')
            # the planner settings its test had SET when it ran
            if st:
                f.write('@set ' + st + '\n')
            f.write(q + RS + '\n')
    cmd = [a.runner, os.path.abspath(inp)]
    if a.stats:
        cmd.append(os.path.abspath(a.stats))
    t0 = time.time()
    # invalid UTF-8 in the output (a wrong datum image, say) must still compare, so keep the raw bytes
    r = subprocess.run(cmd, capture_output=True, encoding='utf-8', errors='surrogateescape')
    dt = time.time() - t0
    outs = r.stdout.split(RS + '\n')
    if len(outs) < len(recs):
        print('runner produced %d results for %d records (exit %d)\n%s' % (len(outs), len(recs), r.returncode,
                                                                          r.stderr[-3000:]))
    same = 0
    cats = {}
    examples = {}
    bycls = {}
    for idx, (label, cls, stmt, q, exp) in enumerate(recs):
        got = outs[idx] if idx < len(outs) else 'ERROR\tXX000\tplanner: runner died'
        expected = exp[5:] if exp.startswith('PLAN\t') else exp
        ok = got == expected
        b = bycls.setdefault(cls, [0, 0])
        b[1] += 1
        if ok:
            same += 1
            b[0] += 1
            continue
        c = gap_category(got, expected)
        cats[c] = cats.get(c, 0) + 1
        examples.setdefault(c, []).append((stmt, got, expected))
    print('%d records: %d identical, %d different (runner %.1f s)' % (len(recs), same, len(recs) - same, dt))
    for cls, (s, n) in sorted(bycls.items()):
        print('  %-10s %d / %d identical' % (cls, s, n))
    for c, k in sorted(cats.items(), key=lambda x: -x[1]):
        print('  %5d  %s' % (k, c))
    if a.show:
        for c, k in sorted(cats.items(), key=lambda x: -x[1]):
            for stmt, got, exp in examples[c][:a.show]:
                print('\n== %s\n-- %s' % (c, stmt.strip()[:300]))
                i = 0
                while i < len(got) and i < len(exp) and got[i] == exp[i]:
                    i += 1
                lo = max(0, i - 200)
                print('   want: ...' + exp[lo:i + 200])
                print('   got:  ...' + got[lo:i + 200])
    if a.failures:
        with open(a.failures, 'w', encoding='utf-8', errors='surrogateescape') as f:
            for c, k in sorted(cats.items(), key=lambda x: -x[1]):
                for stmt, got, exp in examples[c]:
                    f.write('== %s\n-- %s\nwant: %s\ngot:  %s\n\n' % (c, stmt.strip(), exp, got))
    return 0 if same == len(recs) else 1


def main():
    sys.stdout.reconfigure(errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('capture')
    c.add_argument('--bindir')
    c.add_argument('--port', type=int, default=55150)
    c.add_argument('--datadir', default=os.path.join(REPO, 'tests', 'harness', 'tmp_check', 'planref'))
    c.add_argument('--db', default='regression')
    c.add_argument('--createdb', action='store_true', help='drop and create --db first')
    c.add_argument('--setup', action='append', default=[], help='regress test run first without logging')
    c.add_argument('--label', default='regress')
    c.add_argument('--append', action='store_true')
    c.add_argument('--stats', help='also write the catalog statistics file (per statement, at plan time)')
    c.add_argument('--workdir', default=os.environ.get('TMPDIR', '.'), help='where plan_stats.so is built')
    c.add_argument('-o', '--output', required=True)
    c.add_argument('tests', nargs='*')
    p = sub.add_parser('compare')
    p.add_argument('--corpus', required=True)
    p.add_argument('--runner', required=True)
    p.add_argument('--stats')
    p.add_argument('--sqldir', help='where the captured SQL files are, if not the regress suite')
    p.add_argument('--class', dest='cls', action='append')
    p.add_argument('--workdir', default=os.environ.get('TMPDIR', '.'))
    p.add_argument('--show', type=int, default=0)
    p.add_argument('--failures')
    s = sub.add_parser('stats')
    s.add_argument('--bindir')
    s.add_argument('--port', type=int, default=55150)
    s.add_argument('--db', default='postgres')
    s.add_argument('-o', '--output', required=True)
    a = ap.parse_args()
    if a.cmd == 'capture':
        capture(a)
    elif a.cmd == 'compare':
        sys.exit(compare(a))
    else:
        write_stats(a.bindir or default_bindir(), a.port, a.db, a.output)


if __name__ == '__main__':
    main()
