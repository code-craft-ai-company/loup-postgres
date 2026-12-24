#!/usr/bin/env python3
"""
What a client can send, damaged at random, to two servers; the answers are compared.

  input     text for every type's input function: '<text>'::type
  recv      binary values for every type's receive function (Bind with binary format)
  messages  sequences of protocol messages with wrong lengths, missing parts, unknown types; the server must answer
            like the reference and go on serving

  python3 -I tests/harness/tools/fuzz_protocol.py MODE SEED COUNT --ref HOST:PORT --loup HOST:PORT [--only TYPE_REGEX]

HOST that starts with / is a directory of Unix sockets. Both servers must trust the user postgres.
"""
import argparse, random, re, socket, struct, subprocess, sys

# a few good texts of each type; damage does the rest
TEXTS = {
    'bool': ['true', 'off', ' yes '], 'int2': ['12', '-32768', '0x7fff', '1_000'], 'int4': ['2147483647', '0b101', '-1'],
    'int8': ['9223372036854775807', '0o777', '-5'], 'float4': ['1.5', '1e38', 'NaN', '-inf'],
    'float8': ['1.7976931348623157e308', '5e-324', 'infinity', '0x1p3'], 'numeric': ['123.456', '-1e10', 'NaN', '0xff', '1_2.3_4'],
    'numeric(5,2)': ['999.99', '1e2'], 'oid': ['4294967295', '-1'], 'xid': ['17'], 'xid8': ['18446744073709551615'],
    'tid': ['(0,1)', '(4294967295,65535)'], 'pg_lsn': ['16/B374D848'], 'pg_snapshot': ['10:20:10,14,15'],
    'money': ['$1,234.56', '(12.3)'], 'uuid': ['a0ee-bc99-9c0b-4ef8-bb6d-6bb9-bd38-0a11', '{a0eebc99-9c0b4ef8-bb6d6bb9-bd380a11}'],
    'inet': ['192.168.1.5/24', '::ffff:1.2.3.4/96', '10.1'], 'cidr': ['10.0.0.0/8', '2001:db8::/32'],
    'macaddr': ['08:00:2b:01:02:03', '0800.2b01.0203'], 'macaddr8': ['08:00:2b:01:02:03:04:05', '08002b-0102030405'],
    'date': ['2024-02-29', 'Jan 8, 99 BC', 'infinity', '20240230', '1999.008', 'J2451187'],
    'time': ['04:05:06.789', '040506', '4:05 PM', '24:00:00'], 'timetz': ['04:05:06-08:00', '04:05 America/New_York'],
    'timestamp': ['1999-01-08 04:05:06', '19990108T040506', 'epoch', 'Wed Feb 12 17:32:01 1997'],
    'timestamptz': ['1999-01-08 04:05:06 -8:00', '2024-03-10 02:30 America/New_York', '1997-02-10 17:32:01+0130 BC'],
    'interval': ['1 year 2 mons 3 days 04:05:06', 'P1Y2M3DT4H5M6S', '-1-2 3 -4:05:06', '1.5 weeks ago', '@ 5 min'],
    'interval hour to second': ['1 2:3:4.5'], 'bit(4)': ['1010', 'xF'], 'varbit': ['b101', 'x1F'],
    'bytea': ['\\xDEADbeef', 'a\\\\b\\001'], 'name': ['abc'], 'varchar(3)': ['abc', 'ab   '], 'char(3)': ['ab '],
    '"char"': ['a', '\\101'], 'point': ['(1,2)', '1e3 , -4'], 'lseg': ['[(1,2),(3,4)]'], 'box': ['(1,2),(3,4)'],
    'path': ['[(1,2),(3,4)]', '((0,0),(1,1),(2,0))'], 'polygon': ['((0,0),(1,1),(2,0))'], 'circle': ['<(1,2),3>', '1,2,3'],
    'line': ['{1,-1,0}', '[(0,0),(1,1)]'], 'json': ['{"a": [1, 2.5e3, "x\\u0041\\n", null, true]}', '[]', '"\\ud83d\\ude00"'],
    'jsonb': ['{"b": 1, "a": {"c": [1, 1.0]}, "b": 2}', '"\\u0000"', '-0.0'],
    'jsonpath': ['$.a[*] ? (@.b > 1 && @.c == "x").size()', 'strict $[0 to last].**{2 to 4}.type()', '$.x.datetime("HH24:MI")',
                 'lax $ ? (@ like_regex "^a.*" flag "iq")'],
    'int4[]': ['{1,2,NULL}', '[2:3][0:1]={{1,2},{3,4}}'], 'text[]': ['{a,"b,\\"c", NULL, "NULL"}', '{{"x"},{" y "}}'],
    'int4range': ['[1,10)', 'empty', '(,5]'], 'numrange': ['[1.5,2.5]', '(,)'], 'tsrange': ['[2020-01-01 00:00,"2020-01-02 01:00")'],
    'int4multirange': ['{[1,3),[5,8)}', '{}'], 'int2vector': ['1 2 3'], 'oidvector': ['1 2 4294967295'],
    'tsvector': ["'fat':1A,3B 'cat''s':2 rat", 'a:1 a:2 b'], 'tsquery': ["fat & (rat | !cat:*A) <2> 'x y'", '!!a <-> b'],
    'regclass': ['pg_class', '"pg_type"', '1259', '-'], 'regtype': ['int4', 'character varying(5)', 'timestamp with time zone[]'],
    'regproc': ['now', 'pg_catalog.now'], 'regprocedure': ['abs(int4)', 'pg_catalog.length ( text )'],
    'regoper': ['||/', 'pg_catalog.@@@'], 'regoperator': ['+(int4,int4)', '-(NONE,int8)'], 'regrole': ['postgres'],
    'regnamespace': ['pg_catalog'], 'regcollation': ['"C"'], 'aclitem': ['postgres=arwd*/postgres', '=r/postgres'],
    'refcursor': ['x'], 'pg_type': ['(1,a)'],
}
# characters that mean something to one of the grammars
NOISE = list('0123456789') + list(' \t\n,.:;-+*/\\\'"()[]{}<>=!&|@#$%^~_eExXbBnNaATZzpPmMdDyY') + ['00', '99', '""', '\\\\',
    'NaN', 'inf', 'BC', 'null', 'é', '€', '😀', ' ago', '1e400', '4294967296', '\\u12', '\\x', '::', '..', '-0']


def damage_text(r, s):
    for _ in range(r.choice([0, 1, 1, 1, 2, 2, 3, 5])):
        k = r.random(); i = r.randint(0, len(s)); j = min(len(s), i + r.choice([1, 1, 2, 4]))
        if k < .4: s = s[:i] + r.choice(NOISE) + s[i:]
        elif k < .6: s = s[:i] + s[j:]
        elif k < .75: s = s[:i] + r.choice(NOISE) + s[j:]
        elif k < .85: s = s[:i] + s[i:j] * 2 + s[j:]
        elif k < .92: s = s[:i]
        else: s = s[i:] + s[:i]
    return s[:200]


def damage_bytes(r, b):
    b = bytearray(b)
    for _ in range(r.choice([0, 1, 1, 1, 2, 3])):
        k = r.random(); i = r.randint(0, max(0, len(b) - 1))
        if k < .35 and b: b[i] = r.choice([0, 1, 2, 3, 0x7f, 0x80, 0xff, r.randint(0, 255)])
        elif k < .5 and b: b[i] ^= 1 << r.randint(0, 7)
        elif k < .65: del b[i:i + r.choice([1, 1, 2, 4])]
        elif k < .8: b[i:i] = bytes(r.choice([0, 0xff, r.randint(0, 255)]) for _ in range(r.choice([1, 1, 4])))
        elif k < .9 and len(b) >= 4:
            j = r.randint(0, len(b) - 4); b[j:j + 4] = struct.pack('>i', r.choice([-1, 0, 1, 2, 7, 23, 25, 2**31 - 1, -2**31]))
        else: del b[i:]
    return bytes(b)


class Conn:
    def __init__(self, where, timeout=20):
        host, port = where.rsplit(':', 1)
        if host.startswith('/'):
            self.s = socket.socket(socket.AF_UNIX); self.s.settimeout(timeout); self.s.connect('%s/.s.PGSQL.%s' % (host, port))
        else:
            self.s = socket.create_connection((host, int(port)), timeout)
        self.buf = b''
        p = b'user\0postgres\0database\0postgres\0client_encoding\0UTF8\0TimeZone\0America/New_York\0\0'
        self.s.sendall(struct.pack('>ii', len(p) + 8, 196608) + p)
        self.until_ready()

    def close(self):
        try: self.s.close()
        except OSError: pass

    def read(self, n):
        while len(self.buf) < n:
            x = self.s.recv(65536)
            if not x: raise EOFError
            self.buf += x
        x, self.buf = self.buf[:n], self.buf[n:]
        return x

    def message(self):
        t = self.read(1); n, = struct.unpack('>i', self.read(4))
        return t, self.read(n - 4)

    def until_ready(self):
        out = []
        while True:
            t, b = self.message()
            out.append((t, b))
            if t == b'Z': return out

    def send(self, t, b): self.s.sendall(t + struct.pack('>i', len(b) + 4) + b)

    def query(self, sql):
        self.send(b'Q', sql.encode() + b'\0')
        return self.until_ready()

    def value(self, sql):
        for t, b in self.query(sql):
            if t == b'D' and b[:2] == b'\0\1': return b[6:].decode()
        return None


def show(msgs):
    """Messages as text; an error's position in the source and its text count, its order of fields too."""
    out = []
    for t, b in msgs:
        if t in b'EN': out.append(t.decode() + ' ' + b.replace(b'\0', b'|').decode('utf8', 'replace'))
        elif t in b'SK': continue
        else: out.append(t.decode('latin1') + ' ' + repr(b)[2:-1])
    return '\n'.join(out)


def quote(s): return "'" + s.replace("'", "''") + "'"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['input', 'recv', 'messages'])
    ap.add_argument('seed', type=int); ap.add_argument('count', type=int)
    ap.add_argument('--ref', required=True); ap.add_argument('--loup', required=True); ap.add_argument('--only')
    ap.add_argument('--restart', help='shell command that starts the server again after a crash')
    a = ap.parse_args()
    r = random.Random(a.seed)
    ref = Conn(a.ref); loup = Conn(a.loup)
    types = [t for t in TEXTS if not a.only or re.search(a.only, t)]
    bad = 0

    def again():
        nonlocal loup
        loup.close()
        try: loup = Conn(a.loup)
        except OSError:
            print('!!! the server is gone', flush=True)
            if not a.restart: sys.exit(1)
            subprocess.run(a.restart, shell=True); loup = Conn(a.loup)

    def differ(what, w, l):
        nonlocal bad
        bad += 1
        print('=== %s\n--- reference\n%s\n--- loup\n%s\n' % (what, w[:1500], l[:1500]), flush=True)

    def both(what, f):
        """f(conn) on both; the text of what came back."""
        w = f(ref)
        try: l = f(loup)
        except (EOFError, OSError) as e: l = 'connection lost: %r' % e
        if w != l: differ(what, w, l)
        if l.startswith('connection lost'): again()

    if a.mode == 'input':
        for _ in range(a.count):
            t = r.choice(types); x = damage_text(r, r.choice(TEXTS[t]))
            q = 'select (%s::%s)::text' % (quote(x), t)
            both(q, lambda c: show(c.query(q)))
    elif a.mode == 'recv':
        good = {}
        for t in types:
            oid = ref.value('select %s::regtype::oid' % quote(re.sub(r'\(.*\)', '', t)))
            for x in TEXTS[t]:
                ref.send(b'P', b'\0' + ('select %s::%s' % (quote(x), t)).encode() + b'\0\0\0')
                ref.send(b'B', b'\0\0\0\0\0\0\0\1\0\1'); ref.send(b'E', b'\0\0\0\0\0'); ref.send(b'S', b'')
                for k, b in ref.until_ready():
                    if k == b'D' and b[2:6] != b'\xff\xff\xff\xff': good.setdefault((t, int(oid)), []).append(b[6:])
        keys = sorted(good)
        for _ in range(a.count):
            t, oid = r.choice(keys); x = damage_bytes(r, r.choice(good[t, oid]))
            if r.random() < .03: t, oid = r.choice(keys)
            back = r.choice([0, 0, 1])

            def f(c):
                c.send(b'P', b'\0select $1\0' + struct.pack('>hI', 1, oid))
                c.send(b'B', b'\0\0' + struct.pack('>hhhi', 1, 1, 1, len(x)) + x + struct.pack('>hh', 1, back))
                c.send(b'E', b'\0\0\0\0\0'); c.send(b'S', b'')
                return show(c.until_ready())
            both('%s (%d) %s -> %d' % (t, oid, x.hex(), back), f)
    else:
        def cstr(s): return s.encode() + b'\0'
        sqls = ['select 1', 'select $1::int + 1', 'begin', 'commit', 'select 1/0', 'values (1),(2),(3)', '', 'selec', 'set x.y = 1',
                'show server_version_num', 'create temp table fp (a int)', 'copy (select 1) to stdout', "select 'é', $2::text",
                'fetch 1 from c', 'declare c cursor for select generate_series(1,5)', 'copy fp from stdin']
        names = ['', '', 's1', 'c', 'é']

        def msg():
            k = r.random()
            if k < .15: return b'Q', cstr(r.choice(sqls))
            if k < .35:
                n = r.choice([0, 0, 1, 2])
                return b'P', cstr(r.choice(names)) + cstr(r.choice(sqls)) + struct.pack('>h', n) + b''.join(
                    struct.pack('>I', r.choice([0, 23, 25, 705, 99999])) for _ in range(n))
            if k < .55:
                n = r.choice([0, 0, 1, 2]); fm = r.choice([[], [], [0], [1], [0, 1], [7]])
                return b'B', cstr(r.choice(names)) + cstr(r.choice(names)) + struct.pack('>h', len(fm)) + b''.join(
                    struct.pack('>h', f) for f in fm) + struct.pack('>h', n) + b''.join(r.choice([b'\xff\xff\xff\xff',
                    b'\0\0\0\1' + b'5', b'\0\0\0\4' + b'\0\0\0\7', b'\0\0\0\0', b'\0\0\0\2\xc3\x28']) for _ in range(n)) + r.choice(
                    [b'\0\0', b'\0\0', b'\0\1\0\0', b'\0\1\0\1', b'\0\1\0\5'])
            if k < .65: return b'D', r.choice([b'S', b'P', b'P', b'X']) + cstr(r.choice(names))
            if k < .8: return b'E', cstr(r.choice(names)) + struct.pack('>i', r.choice([0, 0, 1, 2, -1]))
            if k < .87: return b'C', r.choice([b'S', b'P', b'x']) + cstr(r.choice(names))
            if k < .9: return b'H', b''
            if k < .93: return r.choice([(b'd', b'1\n'), (b'c', b''), (b'f', cstr('no'))])
            if k < .95: return b'F', struct.pack('>Ihhihh', r.choice([1299, 2100, 1]), 0, 0, 0, 0, 0)[:r.choice([4, 8, 16])]
            if k < .955: return bytes([r.randint(33, 126)]), b'junk'
            return b'S', b''

        for _ in range(a.count):
            ms = [msg() for _ in range(r.randint(1, 8))]
            if r.random() < .3:
                i = r.randrange(len(ms)); ms[i] = (ms[i][0], damage_bytes(r, ms[i][1]))
            raw = b''.join(t + struct.pack('>i', len(b) + 4) + b for t, b in ms)
            if r.random() < .03: raw += b'Q' + struct.pack('>i', r.choice([3, 0, -1, 2**31 - 1, 2**30]))
            else: raw += b'c' + struct.pack('>i', 4) + b'S' + struct.pack('>i', 4) + b'Q' + struct.pack('>i', 21) + b"select 'the end'\0"

            def f(where):
                c = Conn(where); c.s.sendall(raw); out = []
                try:
                    c.s.settimeout(5)
                    while True:
                        m = c.message(); out.append(m)
                        if m[0] == b'D' and b'the end' in m[1]: break
                except EOFError: out.append((b'!', b'closed'))
                except socket.timeout: out.append((b'!', b'nothing more'))
                except ConnectionError: out.append((b'!', b'closed'))
                c.close()
                return show(out)
            what = ' '.join('%s:%s' % (t.decode(), repr(b)[2:-1]) for t, b in ms)
            w = f(a.ref)
            try: l = f(a.loup)
            except OSError as e: l = 'no connection: %r' % e; again()
            if w != l: differ(what, w, l)
    print('%d %s, %d differ' % (a.count, a.mode, bad))


if __name__ == '__main__': main()
