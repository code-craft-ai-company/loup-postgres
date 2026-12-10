#!/usr/bin/env python3
"""Session-level native leak check: the server's resident set growth per statement.

Starts build/postgres (tests/harness/loup_server.sh, so LOUP_POSTGRES_BIN picks another binary) on PORT, runs
each workload ("mode") over one connection: a warm-up, then SEGMENTS segments of ROUNDS rounds, sampling VmRSS
from /proc/<pid>/status (the pid from the server's pid file) after the warm-up and after every segment. Prints
the growth per round in bytes. Each mode gets a fresh server unless --one-server is given.

Run it from a shell that sourced tools/env.sh (it needs LOUP_PG_SCRATCH, and `loup` for --build-probe):

    python3 -I tools/leakcheck/session.py --port 55100
    python3 -I tools/leakcheck/session.py --port 55100 --rounds 1000 select1 ext-unnamed
    python3 -I tools/leakcheck/session.py --list
    python3 -I tools/leakcheck/session.py --build-probe          # once per change of source/
    python3 -I tools/leakcheck/session.py --probe --warmup 50 --rounds 100 --segments 1 select1

Plain runs measure RSS only. --probe needs the probe binary: --build-probe copies source/ to
$LOUP_PG_SCRATCH/leakcheck-probe/src, applies tools/leakcheck/census.patch there (the runtime's live object and
value-block counts, which `loup check` does not accept, so they never go into source/) and builds it into
$LOUP_PG_SCRATCH/leakcheck-probe/postgres (`loup build` waits for a native-build slot).

A round is one protocol exchange (up to ReadyForQuery); some modes send several statements per round (see
--list). The modes are cut so that the layer that leaks shows: an empty query and a Sync reach only the message
loop, a syntax error the parser and error path, SELECT 1 the analyzer/planner/executor without tables, and so on.
"""
import argparse
import os
import shutil
import socket
import struct
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Conn:
    """A minimal frontend: startup, simple query, extended-protocol messages, reading up to ReadyForQuery."""

    def __init__(self, port, user):
        self.s = socket.create_connection(('127.0.0.1', port))
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        body = struct.pack('!i', 196608) + b'user\0' + user.encode() + b'\0database\0postgres\0\0'
        self.s.sendall(struct.pack('!i', len(body) + 4) + body)
        self.buf = b''
        self.out = []
        self.errors = 0
        self.until_z()
        if self.errors:
            raise SystemExit('startup failed: %s' % self.last_error)

    def read(self):
        while len(self.buf) < 5:
            chunk = self.s.recv(65536)
            if not chunk:
                raise SystemExit('server closed the connection')
            self.buf += chunk
        k = chr(self.buf[0])
        n = struct.unpack('!i', self.buf[1:5])[0]
        while len(self.buf) < 1 + n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise SystemExit('server closed the connection')
            self.buf += chunk
        b = self.buf[5:1 + n]
        self.buf = self.buf[1 + n:]
        return k, b

    def msg(self, k, body=b''):
        self.out.append(k.encode() + struct.pack('!i', len(body) + 4) + body)

    def flush(self):
        self.s.sendall(b''.join(self.out))
        self.out = []

    def until_z(self):
        self.flush()
        while True:
            k, b = self.read()
            if k == 'E':
                self.errors += 1
                self.last_error = b.split(b'\0M', 1)[-1].split(b'\0', 1)[0].decode(errors='replace')
            if k == 'Z':
                return

    def q(self, sql):
        self.msg('Q', sql.encode() + b'\0')
        self.until_z()

    def close(self):
        self.msg('X')
        self.flush()
        self.s.close()


def P(name, sql, types=()):
    return name.encode() + b'\0' + sql.encode() + b'\0' + struct.pack('!h', len(types)) + \
        b''.join(struct.pack('!i', t) for t in types)


def B(portal, stmt, values, rformats=()):
    b = portal.encode() + b'\0' + stmt.encode() + b'\0' + struct.pack('!h', 0) + struct.pack('!h', len(values))
    for v in values:
        v = v.encode()
        b += struct.pack('!i', len(v)) + v
    return b + struct.pack('!h', len(rformats)) + b''.join(struct.pack('!h', f) for f in rformats)


def D(kind, name):
    return kind.encode() + name.encode() + b'\0'


def E(portal, n=0):
    return portal.encode() + b'\0' + struct.pack('!i', n)


# --- the modes: (statements per round, description, setup(conn), round(conn, i)) ---

def simple(sql):
    return lambda c, i: c.q(sql)


def ext_unnamed(c, i):
    c.msg('P', P('', 'SELECT $1::int + 1 AS a, $2::text AS b', [0, 0]))
    c.msg('B', B('', '', [str(i), 'x']))
    c.msg('D', D('P', ''))
    c.msg('E', E(''))
    c.msg('S')
    c.until_z()


def ext_parse_only(c, i):
    c.msg('P', P('', 'SELECT 1', []))
    c.msg('S')
    c.until_z()


def ext_named_setup(c):
    c.msg('P', P('leak_s', 'SELECT $1::int + 1 AS a', [23]))
    c.msg('S')
    c.until_z()


def ext_named(c, i):
    c.msg('B', B('', 'leak_s', [str(i)]))
    c.msg('E', E(''))
    c.msg('S')
    c.until_z()


def ext_named_portal(c, i):
    c.msg('B', B('leak_p', 'leak_s', [str(i)], [1]))
    c.msg('E', E('leak_p', 1))
    c.msg('C', D('P', 'leak_p'))
    c.msg('S')
    c.until_z()


def ext_sync(c, i):
    c.msg('S')
    c.until_z()


def ext_parse_error(c, i):
    c.msg('P', P('', 'SELEC 1', []))
    c.msg('B', B('', '', []))
    c.msg('E', E(''))
    c.msg('S')
    c.until_z()


def table_setup(c):
    c.q('DROP TABLE IF EXISTS leak_t')
    c.q('CREATE TABLE leak_t (a int, b text)')
    c.q("INSERT INTO leak_t SELECT g, 'v' || g FROM generate_series(1, 20) g")


def index_setup(c):
    c.q('DROP TABLE IF EXISTS leak_i')
    c.q('CREATE TABLE leak_i (a int PRIMARY KEY, b text)')
    c.q("INSERT INTO leak_i SELECT g, 'v' || g FROM generate_series(1, 20) g")


def update_setup(c):
    table_setup(c)


def connect_round(port, user):
    def run(c, i):
        Conn(port, user).close()
    return run


def modes(port, user):
    m = {}

    def add(name, per, desc, fn, setup=None):
        m[name] = (per, desc, setup, fn)

    add('empty', 1, "simple Query '' (EmptyQueryResponse): message loop, pqcomm, ReadyForQuery", simple(''))
    add('sync', 1, 'extended Sync alone: message loop, ReadyForQuery', ext_sync)
    add('syntax-error', 1, "'SELEC 1': parser and the error path (ErrorResponse, abort)", simple('SELEC 1'))
    add('error', 1, "'SELECT 1/0': analyzer, planner, executor error (division_by_zero), abort", simple('SELECT 1/0'))
    add('undefined', 1, "'SELECT nosuchcol': analyzer error", simple('SELECT nosuchcol'))
    add('select1', 1, "'SELECT 1': analyzer, planner, executor, RowDescription/DataRow", simple('SELECT 1'))
    add('select-expr', 1, "'SELECT 7 + 1 AS a, ''x''::text AS b': operators, casts, text output",
        simple("SELECT 7 + 1 AS a, 'x'::text AS b"))
    add('select-func', 1, "'SELECT lower(''ABC''), now() IS NOT NULL': fmgr calls",
        simple("SELECT lower('ABC'), now() IS NOT NULL"))
    add('select-catalog', 1, "'SELECT relname FROM pg_class WHERE oid = 1259': catalog seq scan",
        simple('SELECT relname FROM pg_class WHERE oid = 1259'))
    add('select-table', 1, "'SELECT b FROM leak_t WHERE a = 5' (20 rows, no index): heap seq scan, snapshot",
        simple('SELECT b FROM leak_t WHERE a = 5'), table_setup)
    add('select-index', 1, "'SELECT b FROM leak_i WHERE a = 5' (primary key): index scan",
        simple('SELECT b FROM leak_i WHERE a = 5'), index_setup)
    add('select-join', 1, "a hash join and an aggregate over leak_t",
        simple('SELECT count(*), max(x.b) FROM leak_t x JOIN leak_t y ON x.a = y.a'), table_setup)
    add('insert', 1, "'INSERT INTO leak_t VALUES (1, ''x'')': a new heap tuple each (~40 bytes of page are expected)",
        simple("INSERT INTO leak_t VALUES (1, 'x')"), table_setup)
    add('insert-rollback', 3, "BEGIN; INSERT; ROLLBACK as three Query messages (aborted tuples stay in the page)",
        lambda c, i: (c.q('BEGIN'), c.q("INSERT INTO leak_t VALUES (1, 'x')"), c.q('ROLLBACK')), table_setup)
    add('update', 1, "'UPDATE leak_t SET b = ''y'' WHERE a = 1': a new tuple version each",
        simple("UPDATE leak_t SET b = 'y' WHERE a = 1"), table_setup)
    add('set', 1, "'SET work_mem = ''4MB''': utility, GUC", simple("SET work_mem = '4MB'"))
    add('show', 1, "'SHOW work_mem': utility with a result", simple('SHOW work_mem'))
    add('begin-commit', 2, "BEGIN and COMMIT as two Query messages: transaction blocks",
        lambda c, i: (c.q('BEGIN'), c.q('COMMIT')))
    add('multi', 2, "'SELECT 1; SELECT 2' in one Query message", simple('SELECT 1; SELECT 2'))
    add('savepoint', 4, "BEGIN; SAVEPOINT s; RELEASE s; COMMIT in one Query message",
        simple('BEGIN; SAVEPOINT s; RELEASE s; COMMIT'))
    add('ext-unnamed', 1, 'Parse/Bind/Describe/Execute/Sync of an unnamed statement with two parameters', ext_unnamed)
    add('ext-parse', 1, 'Parse of an unnamed SELECT 1, Sync', ext_parse_only)
    add('ext-named', 1, 'Bind/Execute/Sync of a named statement prepared once', ext_named, ext_named_setup)
    add('ext-portal', 1, 'Bind a named portal (binary results), Execute 1 row, Close it, Sync', ext_named_portal,
        ext_named_setup)
    add('ext-error', 1, 'Parse of a syntax error, Bind and Execute skipped, Sync', ext_parse_error)
    add('sql-execute', 1, "'EXECUTE leak_p(1)' of a statement PREPAREd once", simple('EXECUTE leak_p(1)'),
        lambda c: c.q('PREPARE leak_p(int) AS SELECT $1 + 1'))
    add('prepare-deallocate', 2, "'PREPARE p AS SELECT 1; DEALLOCATE p'", simple('PREPARE p AS SELECT 1; DEALLOCATE p'))
    add('connect', 1, 'a new connection (startup, then Terminate) each round', connect_round(port, user))
    return m


DEFAULT = ['empty', 'sync', 'syntax-error', 'error', 'select1', 'select-expr', 'select-catalog', 'select-table',
           'select-index', 'insert', 'set', 'begin-commit', 'ext-unnamed', 'ext-named', 'sql-execute', 'connect']


def rss_kb(pid):
    with open('/proc/%d/status' % pid) as f:
        for line in f:
            if line.startswith('VmRSS'):
                return int(line.split()[1])
    raise SystemExit('no VmRSS for pid %d' % pid)


def server(cmd, port):
    pid = 0
    if cmd == 'stop' and os.path.exists(os.path.join(ROOT, 'tests/harness/tmp_check/loup-%d.pid' % port)):
        pid = server_pid(port)
    r = subprocess.run([os.path.join(ROOT, 'tests/harness/loup_server.sh'), cmd, str(port)],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0:
        raise SystemExit('loup_server.sh %s %d failed:\n%s' % (cmd, port, r.stdout))
    # wait for the stopped server to go, so that the next one can listen on the port
    for _ in range(100):
        if not pid or not os.path.exists('/proc/%d' % pid):
            break
        time.sleep(0.05)


def server_pid(port):
    with open(os.path.join(ROOT, 'tests/harness/tmp_check/loup-%d.pid' % port)) as f:
        return int(f.read().strip())


def log_path(port):
    return os.path.join(ROOT, 'tests/harness/tmp_check/loup-%d.log' % port)


def probe_report(port, start, rounds):
    """Sum the server's [leakprobe] lines written since offset `start` per probe point, per round."""
    order = []
    sums = {}
    with open(log_path(port), 'rb') as f:
        f.seek(start)
        for line in f.read().decode(errors='replace').splitlines():
            if not line.startswith('[leakprobe] '):
                continue
            parts = line.split()
            if len(parts) != 4:
                continue
            label, objs, vobj = parts[1], int(parts[2]), int(parts[3])
            if label not in sums:
                order.append(label)
                sums[label] = [0, 0, 0]
            sums[label][0] += objs
            sums[label][1] += vobj
            sums[label][2] += 1
    tot_o = sum(v[0] for v in sums.values())
    tot_v = sum(v[1] for v in sums.values())
    print('    live objects / value blocks left per round, by the probe point that saw them appear '
          '(total %.2f / %.2f):' % (tot_o / rounds, tot_v / rounds))
    for label in order:
        o, v, n = sums[label]
        if o or v:
            print('      %-22s %9.2f %9.2f   (%d hits)' % (label, o / rounds, v / rounds, n))


def probe_dir():
    scratch = os.environ.get('LOUP_PG_SCRATCH')
    if not scratch:
        raise SystemExit('LOUP_PG_SCRATCH is not set (source tools/env.sh first)')
    return os.path.join(scratch, 'leakcheck-probe')


def build_probe():
    """Build the census-patched server into probe_dir()/postgres from a copy of this tree."""
    d = probe_dir()
    src = os.path.join(d, 'src')
    if os.path.exists(src):
        shutil.rmtree(src)
    os.makedirs(src)
    shutil.copytree(os.path.join(ROOT, 'source'), os.path.join(src, 'source'))
    shutil.copy(os.path.join(ROOT, 'loup-postgresql.lppkg'), src)
    with open(os.path.join(ROOT, 'tools/leakcheck/census.patch'), 'rb') as f:
        subprocess.run(['patch', '-p1', '--quiet'], cwd=src, stdin=f, check=True)
    env = dict(os.environ)
    env['LOUPPATH'] = os.path.join(src, 'source')
    out = os.path.join(d, 'postgres')
    print('building %s (log %s)' % (out, os.path.join(d, 'build.log')), flush=True)
    with open(os.path.join(d, 'build.log'), 'w') as log:
        r = subprocess.run(['loup', 'build', '--runtime', 'libos', '-o', out], cwd=src, env=env,
                           stdout=log, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        raise SystemExit('probe build failed (log %s)' % os.path.join(d, 'build.log'))
    # the initdb catalog cache belongs to the previous binary (tools/build.sh)
    cache = out + '.initdb-cache'
    if os.path.exists(cache):
        os.remove(cache)


def run_mode(name, spec, port, user, warmup, rounds, segments, probe=False):
    per, desc, setup, fn = spec
    pid = server_pid(port)
    c = Conn(port, user)
    if setup:
        setup(c)
    errors0 = c.errors
    t0 = time.time()
    for i in range(warmup):
        fn(c, i)
    base = rss_kb(pid)
    log_start = os.path.getsize(log_path(port)) if probe else 0
    samples = []
    for s in range(segments):
        for i in range(rounds):
            fn(c, warmup + s * rounds + i)
        samples.append(rss_kb(pid))
    secs = time.time() - t0
    c.close()
    total = rounds * segments
    grow = samples[-1] - base
    per_round = grow * 1024.0 / total
    seg = ' '.join('%+d' % (samples[k] - (samples[k - 1] if k else base)) for k in range(segments))
    print('%-18s %9.0f B/round %8.0f B/stmt   RSS %6d KB after warm-up, +%d KB (segments of %d: %s KB)  %.1f s%s'
          % (name, per_round, per_round / per, base, grow, rounds, seg, secs,
             '' if c.errors == errors0 or name.endswith('error') or name == 'undefined'
             else '  [%d unexpected errors: %s]' % (c.errors - errors0, c.last_error)), flush=True)
    if probe:
        time.sleep(0.2)
        probe_report(port, log_start, total)
    return per_round


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('modes', nargs='*', help='modes to run (default: %s; "all" for every mode)' % ' '.join(DEFAULT))
    ap.add_argument('--port', type=int, default=55100)
    ap.add_argument('--user', default=os.environ.get('USER', 'postgres'))
    ap.add_argument('--warmup', type=int, default=300, help='rounds before the first sample (default 300)')
    ap.add_argument('--rounds', type=int, default=500, help='rounds per segment (default 500)')
    ap.add_argument('--segments', type=int, default=3, help='segments sampled after the warm-up (default 3)')
    ap.add_argument('--one-server', action='store_true', help='run every mode against one server')
    ap.add_argument('--no-start', action='store_true',
                    help='use a server already running on PORT (started by loup_server.sh); do not stop it')
    ap.add_argument('--list', action='store_true', help='list the modes')
    ap.add_argument('--repeat', default='',
                    help='comma-separated phases of the simple-query path to repeat (LOUP_PG_LEAK_REPEAT): parse, '
                         'copyraw, analyze, env, globals, plannerenv, copyquery, rewrite, plan, execstart, execrun, '
                         'printtup (the last six on SELECTs only). Each mode runs once as it is, then once per phase '
                         'with the phase run --repeat-count extra times per statement; the difference is reported '
                         'per run of the phase')
    ap.add_argument('--repeat-count', type=int, default=10)
    ap.add_argument('--probe', action='store_true',
                    help='run the probe binary (--build-probe; LOUP_POSTGRES_BIN overrides it) with '
                         'LOUP_PG_LEAK_PROBE=1 and report, per probe point of the statement path '
                         '(backend/utils/misc/leakprobe.loup), the live objects and value blocks each round leaves '
                         'behind (use fewer rounds: every probe point writes a log line)')
    ap.add_argument('--build-probe', action='store_true',
                    help='build the census-patched probe binary (tools/leakcheck/census.patch) into '
                         '$LOUP_PG_SCRATCH/leakcheck-probe/postgres, then run the modes given, if any')
    a = ap.parse_args()
    table = modes(a.port, a.user)
    if a.list:
        for k, (per, desc, _, _) in table.items():
            print('%-18s %d stmt/round  %s' % (k, per, desc))
        return
    if a.build_probe:
        build_probe()
        if not a.modes:
            return
    if a.probe:
        os.environ['LOUP_PG_LEAK_PROBE'] = '1'
        if 'LOUP_POSTGRES_BIN' not in os.environ:
            binary = os.path.join(probe_dir(), 'postgres')
            if not os.path.exists(binary):
                raise SystemExit('no probe binary %s: run --build-probe first' % binary)
            os.environ['LOUP_POSTGRES_BIN'] = binary
    names = a.modes or DEFAULT
    if names == ['all']:
        names = list(table)
    for n in names:
        if n not in table:
            raise SystemExit('unknown mode %s (--list)' % n)
    print('binary %s, port %d, warm-up %d, %d x %d rounds' % (
        os.environ.get('LOUP_POSTGRES_BIN', 'build/postgres'), a.port, a.warmup, a.segments, a.rounds), flush=True)
    started = False
    phases = [p for p in a.repeat.split(',') if p]
    try:
        for n in names:
            variants = [''] + ['%s=%d' % (p, a.repeat_count) for p in phases]
            base = None
            for v in variants:
                if v:
                    os.environ['LOUP_PG_LEAK_REPEAT'] = v
                else:
                    os.environ.pop('LOUP_PG_LEAK_REPEAT', None)
                if not a.no_start and (not started or not a.one_server or phases):
                    if started:
                        server('stop', a.port)
                    server('start', a.port)
                    started = True
                if v:
                    print('  with LOUP_PG_LEAK_REPEAT=%s:' % v, flush=True)
                per = run_mode(n, table[n], a.port, a.user, a.warmup, a.rounds, a.segments, a.probe)
                if not v:
                    base = per
                else:
                    print('  => %s: %.0f bytes per run' % (v.split('=')[0], (per - base) / a.repeat_count), flush=True)
    finally:
        if started:
            server('stop', a.port)


if __name__ == '__main__':
    main()
