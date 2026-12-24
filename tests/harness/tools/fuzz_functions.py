#!/usr/bin/env python3
"""Differential fuzzing of functions, operators, aggregates and casts: random calls from the catalog of the reference
server run on both servers, and the answers (errors with SQLSTATE and LOCATION) are compared.

  fuzz_functions.py SEED COUNT --ref "psql -h ... " --loup "psql -h ..." [--only REGEX] [--out DIR]

Each psql command must be ready to read SQL from stdin. A difference is printed as the statement with both answers."""
import argparse, os, random, re, shlex, subprocess, sys

POOL = {
 'bool': ["true", "false"],
 'int2': ["0", "1", "-1", "7", "32767", "-32768"],
 'int4': ["0", "1", "-1", "2", "3", "5", "10", "-7", "100", "2147483647", "-2147483648"],
 'int8': ["0", "1", "-1", "42", "1000000007", "9223372036854775807", "-9223372036854775808"],
 'float4': ["0", "1", "-1.5", "3.4e38", "1e-45", "NaN", "Infinity", "-Infinity", "0.1"],
 'float8': ["0", "-0", "1", "-1", "0.5", "2.718281828", "1e308", "5e-324", "NaN", "Infinity", "-Infinity", "0.1", "45"],
 'numeric': ["0", "1", "-1", "0.5", "123.456", "-99999.99999", "1e30", "1e-20", "NaN", "Infinity", "-Infinity", "2.50"],
 'money': ["0", "1.23", "-92233720368547758.08", "$1,000.50"],
 'text': ["", "a", "abc", "Hello World", "éß漢", "a,b,c", "  x  ", "%d_%s", "\\\\", "123", "2024-02-29", "foo''bar", "AbC", "%1$s %I %L"],
 'bpchar': ["", "a", "abc  ", "é  "],
 'varchar': ["", "a", "abc", "xyzzy"],
 'name': ["abc", "", "pg_class", "A b"],
 '"char"': ["a", "", "\\\\101", "z"],
 'bytea': ["\\\\x", "\\\\x00", "\\\\xdeadbeef", "abc", "\\\\x0102030405060708"],
 'date': ["2024-02-29", "1999-12-31", "0001-01-01 BC", "5874897-12-31", "infinity", "-infinity", "2000-01-01"],
 'time': ["00:00", "12:34:56.789", "24:00", "23:59:59.999999"],
 'timetz': ["00:00+00", "12:34:56.789-08", "24:00+15:59", "01:02:03+05:30"],
 'timestamp': ["2024-02-29 12:34:56.789", "1999-12-31 23:59:59.999999", "0001-01-01 BC", "infinity", "-infinity", "294276-12-31", "2000-01-01"],
 'timestamptz': ["2024-02-29 12:34:56.789+05", "1999-12-31 23:59:59.999999Z", "infinity", "-infinity", "2024-03-10 02:30 America/New_York"],
 'interval': ["0", "1 day", "-1 mon 3 days 04:05:06.7", "1 year 2 mons", "infinity", "-infinity", "100000 hours", "1.5 weeks", "15 minutes"],
 'uuid': ["00000000-0000-0000-0000-000000000000", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "019535d9-3df7-79fb-b466-fa907fa17f9e"],
 'inet': ["192.168.1.5/24", "10.0.0.1", "::1", "2001:db8::/32", "0.0.0.0/0", "255.255.255.255"],
 'cidr': ["192.168.1.0/24", "10.0.0.0/8", "::/0", "2001:db8::/32"],
 'macaddr': ["08:00:2b:01:02:03", "ff:ff:ff:ff:ff:ff", "00:00:00:00:00:00"],
 'macaddr8': ["08:00:2b:01:02:03:04:05", "ff:ff:ff:ff:ff:ff:ff:ff"],
 'bit': ["0", "1", "1010", "11111111111"],
 'varbit': ["", "1", "1010", "000111000111"],
 'point': ["(0,0)", "(1,2)", "(-3.5,1e10)", "(NaN,1)", "(Infinity,0)"],
 'lseg': ["[(0,0),(1,1)]", "[(1,2),(1,2)]", "[(-5,3),(4,3)]"],
 'line': ["{1,-1,0}", "{0,1,5}", "{1,0,-2}"],
 'box': ["(1,1),(0,0)", "(3,4),(-1,-2)", "(2,2),(2,2)"],
 'path': ["((0,0),(1,1),(2,0))", "[(0,0),(3,4)]", "((1,1))"],
 'polygon': ["((0,0),(1,1),(2,0))", "((0,0),(0,4),(4,4),(4,0))", "((1,1))"],
 'circle': ["<(0,0),1>", "<(1,2),0>", "<(3,3),1e5>"],
 'json': ["null", "1", "\"a\"", "[1,2,[3,null]]", "{\"a\":1,\"b\":{\"c\":[true,\"x\"]},\"a\":2}", "{}", "[]", "[{\"a\":1,\"b\":\"q\"},{\"a\":null}]"],
 'jsonb': ["null", "1", "\"a\"", "[1,2,[3,null]]", "{\"a\":1,\"b\":{\"c\":[true,\"x\"]}}", "{}", "[]", "-1.50e3", "[{\"a\":1,\"b\":\"q\"},{\"a\":null}]"],
 'jsonpath': ["$", "$.a", "$[*]", "strict $.b.c[0]", "$.* ? (@ > 1)", "$.a.type()", "lax $[last]"],
 'tsvector': ["", "a:1 b:2,3A cat:4B", "'the quick':1 fox", "fat:2 rat:3C"],
 'tsquery': ["", "a & b", "a | !b", "cat <-> fat", "fat:AB & rat:*"],
 'xml': ["<a/>", "x", "<a b=\"1\">t<c/></a>"],
 'tid': ["(0,1)", "(4294967295,65535)", "(1,2)"],
 'pg_lsn': ["0/0", "16/B374D848", "FFFFFFFF/FFFFFFFF"],
 'oid': ["0", "1", "16", "23", "25", "4294967295", "1259"],
 'xid8': ["0", "3", "18446744073709551615"],
 'xid': ["0", "3", "4294967295"],
 'cid': ["0", "3"],
 'pg_snapshot': ["10:20:10,14,15", "1:1:"],
 'txid_snapshot': ["10:20:10,14,15", "1:1:"],
 'int4range': ["empty", "[1,5)", "(,3]", "(,)", "[2147483646,2147483647)"],
 'int8range': ["empty", "[1,5)", "[5,)"],
 'numrange': ["empty", "[1.1,2.2]", "(,0)", "[5,5]"],
 'daterange': ["empty", "[2024-01-01,2024-02-01)", "(,infinity]"],
 'tsrange': ["empty", "[2024-01-01,2024-02-01 12:00)", "[infinity,)"],
 'tstzrange': ["empty", "[2024-01-01 00:00Z,2024-02-01 12:00Z)"],
 'int4multirange': ["{}", "{[1,5),[7,9)}", "{(,)}"],
 'int8multirange': ["{}", "{[1,5),[7,9)}"],
 'nummultirange': ["{}", "{[1.1,2.2],(3,4)}"],
 'datemultirange': ["{}", "{[2024-01-01,2024-02-01)}"],
 'tsmultirange': ["{}", "{[2024-01-01,2024-02-01)}"],
 'tstzmultirange': ["{}", "{[2024-01-01 00:00Z,2024-02-01 00:00Z)}"],
 'regtype': ["int4", "text", "0", "text[]"],
 'regclass': ["pg_class", "0"],
 'regconfig': ["english", "simple"],
 'regdictionary': ["simple", "english_stem"],
 'aclitem': ["postgres=r/postgres", "=r*w/postgres"],
 'oidvector': ["", "1 2 3"], 'int2vector': ["", "1 2 3"],
 'record': ["ROW(1,'a')", "ROW(2,'b')", "ROW(1,NULL)", "ROW()"],
}
ARRAYS = {
 'int4': ["{}", "{1,2,3}", "{{1,2},{3,4}}", "{NULL,1}", "[2:3]={5,6}", "{3,1,2,1}"], 'int2': ["{}", "{1,2}"],
 'int8': ["{}", "{1,2,3}"], 'text': ["{}", "{a,b,c}", "{NULL,\"x y\",\"\"}", "{{a,b},{c,d}}"],
 'float8': ["{}", "{0.1,0.5,1}", "{NaN,0}"], 'float4': ["{1.5,2}"], 'numeric': ["{}", "{1.5,2,NULL}"],
 'bool': ["{t,f}"], 'date': ["{2024-01-01,infinity}"], 'jsonb': ["{\"{}\",1}"], 'point': ["{\"(1,2)\",\"(3,4)\"}"],
 'timestamp': ["{2024-01-01}"], 'uuid': ["{}"], 'name': ["{a,b}"], 'varchar': ["{a,b}"], 'oid': ["{1,2}"],
 'interval': ["{1 day}"], 'bytea': ["{abc}"], '"char"': ["{a,b}"], 'regtype': ["{int4,text}"], 'inet': ["{1.2.3.4}"],
}
ELEMENTS = ['int4', 'int8', 'text', 'float8', 'numeric', 'date', 'jsonb', 'bool', 'varchar', 'uuid', 'timestamp']
RANGES = ['int4', 'int8', 'num', 'date', 'ts', 'tstz']
SUBTYPE = {'int4': 'int4', 'int8': 'int8', 'num': 'numeric', 'date': 'date', 'ts': 'timestamp', 'tstz': 'timestamptz'}
# results that depend on the server, its files, OIDs, time or statistics
SKIP = re.compile(r'''^(pg_(?!lsn|snapshot|typeof|size|column|char_to|input|get_keywords|options|describe|identify|get_object|
  current_logfile$|collation_for|encoding|client|basetype|xact_status|rotate|get_expr|index).*|.*_(in|out|recv|send|support|transfn|serialfn|
  deserialfn|combine|finalfn|sortsupport)$|(bt|gin|gist|gbt|spg|brin|hash|shell|range|multirange|array|network|like|ilike|
  regex.*|text|bytea|ts|jsonb)_?.*(sel|joinsel|ops|handler|consistent|compress|penalty|picksplit|union|same|decompress|
  fetch|distance|options|extract.*|triconsistent|inner|leaf|choose|config|opcinfo|addvalue|typanalyze|sortsupport|validate)$|
  .*sel$|has_.*|row_security.*|current_.*|session_user|user|getdatabase.*|inet_(client|server).*|version|now|
  .*timestamp$|timeofday|txid_(?!snapshot|visible).*|.*(database|schema|query|table|cursor|sequence|cluster|privilege).*|
  random.*|setseed|lo_.*|lo.*(read|write)|be_lo.*|binary_upgrade.*|icu_.*|unicode_.*|.*_to_xml.*|ts_stat|obj_description|
  col_description|shobj_description|to_reg.*|format_type|currtid.*|gen_random.*|uuidv.*|mxid_age|age|loread|lowrite|
  brin_.*|gin_.*|amvalidate|set_config|setval|nextval|.*clock.*|.*trigger.*|suppress.*|enum_.*|hashenum.*|.*advisory.*|
  satisfies_hash_partition|acldefault|makeaclitem|aclinsert|aclremove|pg_rotate_logfile.*|pg_index.*|pg_describe_object|
  pg_identify.*|pg_get_object.*|pg_get_expr|pg_client_encoding|pg_encoding_max.*|regexp_.*_support|.*icu.*|
  system_user|fmgr_.*|plpgsql.*|dblink.*)$''', re.X)
SMALL = re.compile(r'^(repeat|lpad|rpad|generate_series.*|array_fill|factorial|power|pow|numeric_power|exp|numeric_exp|'
                   r'dexp|dpow|trim_scale|round|trunc|to_char|bitshift.*|make_.*|lcm|scale|format|overlay|set_bit|set_byte|'
                   r'left|right|dround|substr.*|range|\^|<<|>>|numeric)$')

def psql(cmd, sql, timeout=600):
    p = subprocess.run(shlex.split(cmd) + ['-X', '-q'], input=sql.encode(), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=timeout)
    return p.stdout.decode('utf8', 'replace')

class Gen:
    def __init__(self, seed, ref, only):
        self.r = random.Random(seed)
        rows = psql(ref + ' -At -F"\t"', r"""
          select 'f', p.proname, array_to_string(array(select format_type(t, null) from unnest(p.proargtypes) t), ';'),
                 format_type(p.prorettype, null), p.proretset, p.prokind, p.provolatile, p.provariadic<>0
          from pg_proc p where p.pronamespace='pg_catalog'::regnamespace and p.oid<16384
          union all
          select 'o', o.oprname, concat_ws(';', case when o.oprleft<>0 then format_type(o.oprleft,null) end,
                 format_type(o.oprright,null)), format_type(o.oprresult,null), false, 'f', p.provolatile, false
          from pg_operator o join pg_proc p on p.oid=o.oprcode where o.oprnamespace='pg_catalog'::regnamespace and o.oid<16384
          union all
          select 'c', '', format_type(c.castsource,null), format_type(c.casttarget,null), false, 'f', 'i', false
          from pg_cast c where c.oid<16384 order by 1,2,3,4;""")
        self.items = []
        self.by = {}
        for l in rows.splitlines():
            kind, name, args, ret, retset, prokind, vol, variadic = l.split('\t')
            args = [norm(a) for a in args.split(';') if a]
            if vol == 'v' or kind == 'f' and SKIP.match(name): continue
            if prokind == 'w' and name not in ('lag', 'lead', 'ntile', 'nth_value', 'first_value', 'last_value', 'rank',
                                               'dense_rank', 'percent_rank', 'cume_dist', 'row_number'): continue
            if prokind == 'p' or not all(self.known(a) for a in args): continue
            it = (kind, name, args, norm(ret), retset == 't', prokind, variadic == 't')
            if only and not re.search(only, name or 'cast'): continue
            if prokind == 'a' and re.search('^(percentile|mode|rank|dense_rank|percent_rank|cume_dist)', name): continue
            self.items.append(it)
            if prokind == 'f' and retset == 'f': self.by.setdefault(it[3], []).append(it)

    def known(self, t):
        if t.endswith('[]'): return t[:-2] in ARRAYS
        return t in POOL or t.startswith('any')

    def bind(self, args):
        """Concrete types for the polymorphic arguments."""
        if any('range' in a and a.startswith('any') for a in args):
            r = self.r.choice(RANGES)
            m = {'anyrange': r + 'range', 'anymultirange': r + 'multirange', 'anyelement': SUBTYPE[r],
                 'anycompatiblerange': r + 'range', 'anycompatiblemultirange': r + 'multirange',
                 'anycompatible': SUBTYPE[r], 'anyarray': SUBTYPE[r] + '[]'}
        else:
            e = self.r.choice(ELEMENTS)
            m = {'anyelement': e, 'anyarray': e + '[]', 'anynonarray': e, 'anycompatible': e, 'anycompatiblearray': e + '[]',
                 'anycompatiblenonarray': e, 'any': e, 'anyenum': e}
        return [m.get(a, a) for a in args]

    def literal(self, t, small):
        r = self.r
        if r.random() < 0.05: return 'NULL::' + t
        if t.endswith('[]'):
            pool = ARRAYS.get(t[:-2]) or ['{}']
        else:
            pool = POOL.get(t)
        if pool is None: return 'NULL::' + t
        v = r.choice(pool)
        if t == 'record': return v
        if small and t in ('int4', 'int8', 'numeric', 'float8', 'int2'): v = r.choice(['0', '1', '2', '3', '5', '-1', '-2', '12'])
        esc = '\\\\' in v
        q = v if "''" in v else v.replace("'", "''")
        s = ('E' if esc else '') + "'" + q + "'"
        return "%s::%s" % (s, 'varbit' if t == 'bit' and r.random() < .3 else t)

    def value(self, t, depth, small):
        cand = self.by.get(t)
        if depth > 0 and cand and not small and self.r.random() < 0.5:
            it = self.r.choice(cand)
            return self.call(it, depth - 1)
        return self.literal(t, small)

    def call(self, it, depth):
        kind, name, args, ret, retset, prokind, variadic = it
        small = bool(SMALL.match(name))
        types = self.bind(args)
        vals = [self.value(t, depth, small) for t in types]
        if kind == 'c':
            return '(%s)::%s' % (vals[0], types and ret)
        if kind == 'o':
            if len(vals) == 1: return '(%s %s)' % (name, vals[0])
            return '(%s %s %s)' % (vals[0], name, vals[1])
        if variadic: vals[-1] = 'variadic ' + vals[-1]
        return '%s(%s)' % (name if re.match('^[a-z_0-9]+$', name) and name not in KEYWORDS else '"%s"' % name, ', '.join(vals))

    def statement(self):
        it = self.r.choice(self.items)
        kind, name, args, ret, retset, prokind, variadic = it
        if prokind in 'aw' and prokind != 'f':
            types = self.bind(args)
            rows = ['(%s)' % ', '.join([str(i)] + [self.literal(t, True if name.startswith('n') else False) for t in types])
                    for i in range(self.r.randint(1, 5))]
            cols = ['c%d' % i for i in range(len(types))]
            f = '"%s"(%s%s)' % (name, 'distinct ' if prokind == 'a' and len(types) == 1 and self.r.random() < .15 else '',
                                ', '.join(cols) or ('*' if name == 'count' else ''))
            if variadic: return None
            over = ''
            if prokind == 'w' or self.r.random() < .4:
                if 'distinct' in f: return None
                over = ' over (order by i%s)' % self.r.choice(['', ' rows between 1 preceding and current row',
                    ' rows between current row and unbounded following', ' desc',
                    ' rows between 1 preceding and 1 following exclude current row'])
            elif self.r.random() < .3:
                f += ' filter (where i > 1)'
            return 'select %s%s from (values %s) v(%s)' % (f, over, ', '.join(rows), ', '.join(['i'] + cols))
        if retset: return 'select * from %s limit 12' % self.call(it, 1)
        return 'select %s' % self.call(it, self.r.choice([0, 0, 1, 1, 2]))

KEYWORDS = {'overlay', 'position', 'substring', 'trim', 'normalize', 'left', 'right', 'char', 'bit', 'numeric', 'interval',
            'time', 'timestamp', 'varchar', 'bpchar', 'int4', 'xmlexists', 'overlaps', 'extract', 'json_scalar', 'json'}
NORM = {'integer': 'int4', 'bigint': 'int8', 'smallint': 'int2', 'boolean': 'bool', 'real': 'float4',
        'double precision': 'float8', 'character varying': 'varchar', 'character': 'bpchar', 'bit varying': 'varbit',
        'time without time zone': 'time', 'time with time zone': 'timetz', 'timestamp without time zone': 'timestamp',
        'timestamp with time zone': 'timestamptz'}
def norm(t):
    if t.startswith('"any"'): return 'any'
    if t.endswith('[]'): return norm(t[:-2]) + '[]'
    return NORM.get(t, t)

def split(out):
    parts = {}
    cur = None
    for l in out.split('\n'):
        m = re.match(r'^#(\d+)$', l)
        if m:
            cur = int(m.group(1))
            parts[cur] = []
        elif cur is not None:
            parts[cur].append(l)
    return {k: '\n'.join(v).rstrip() for k, v in parts.items()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('seed', type=int); ap.add_argument('count', type=int)
    ap.add_argument('--ref', required=True); ap.add_argument('--loup', required=True)
    ap.add_argument('--only'); ap.add_argument('--batch', type=int, default=200)
    ap.add_argument('--restart', help='shell command that starts the server again after a crash')
    ap.add_argument('--log', help='file for the statements of the batch that is running')
    a = ap.parse_args()
    g = Gen(a.seed, a.ref, a.only)
    print('%d callable items' % len(g.items), file=sys.stderr)
    head = "\\set VERBOSITY verbose\nset statement_timeout='10s'; set timezone='America/New_York'; set bytea_output=hex;\n"
    bad = total = 0
    for start in range(0, a.count, a.batch):
        stmts = []
        while len(stmts) < a.batch:
            s = g.statement()
            if s and not ('generate_series' in s and 'infinity' in s.lower()): stmts.append(s)
        sql = head + ''.join('\\echo #%d\n%s;\n' % (i, s) for i, s in enumerate(stmts))
        if a.log: open(a.log, 'w').write(sql)
        want, got = split(psql(a.ref, sql)), split(psql(a.loup, sql))
        for i, s in enumerate(stmts):
            total += 1
            w, l = want.get(i), got.get(i)
            if w == l: continue
            # a reference without libxml, and OIDs that initdb assigns
            if 'unsupported XML feature' in (w or '') or re.search('regconfig|ts_config|regdictionary|regcollation', s): continue
            bad += 1
            print('=== %s;\n--- reference\n%s\n--- loup\n%s' % (s, w, l), flush=True)
            if l is None or 'server closed the connection' in l or 'connection to server was lost' in l:
                print('!!! connection lost', flush=True)
                if a.restart: subprocess.run(a.restart, shell=True)
                break
    print('%d statements, %d differ' % (total, bad))

if __name__ == '__main__': main()
