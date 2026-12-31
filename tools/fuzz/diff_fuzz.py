#!/usr/bin/env python3
"""Differential fuzzing (roadmap E17.7): random typed queries, run on a reference server and on ours, compared.

    diff_fuzz.py REFHOST REFPORT HOST PORT [--seed N] [--queries N] [--batch N] [--db NAME] [--kind KIND,...] [--out FILE]
                 [--print]

The functions, operators, casts, aggregates and window functions come from the reference server's catalog, so an
expression is type correct by construction; its leaves are interesting literals and columns of the fuzz tables, which
the program creates on both servers. The two psql outputs (rows, column headings, errors with SQLSTATE and LOCATION)
have to be equal. A query is reported by its number and seed: the same arguments make the same queries.

Left out because the difference is known: xml (the reference server is built without libxml), cube roots and polygons of
circles (glibc's last digit, source/port/libm.loup), "char" to bpchar (a byte that is not UTF-8), integers to bit (80 MB
answers), network_cmp (the size of glibc's memcmp answers depends on the processor).

Kinds: expr (functions, operators, casts on literals), query (joins, grouping, windows, set operations, subqueries on
the tables), input (type input functions on damaged literals), dml (INSERT, UPDATE, DELETE, MERGE with RETURNING, each
rolled back), srf (set-returning functions, ROWS FROM, ordinality), json (SQL/JSON functions and JSON_TABLE), poly
(functions of polymorphic arguments, arrays, rows, ordered-set aggregates), ddl (a table with random columns, defaults,
constraints and indexes, changed by ALTER TABLE, with \\d of the result), pl (PL/pgSQL blocks), fn (SQL functions and
prepared statements), trig (triggers, updatable views, row security), part (partitioned tables), sess (cursors,
savepoints, sequences, prepared statements, settings), nest (derived tables with column aliases, their plans and views),
qid (query identifiers of the other kinds' queries),
type (enums, domains, composite and range types).
"""
import argparse
import os
import random
import re
import subprocess
import sys
import tempfile

PSQL = os.environ.get("PSQL", "psql")

LITERALS = {
    "bool": ["true", "false", "NULL"],
    "int2": ["0", "1", "-1", "7", "32767", "-32768", "NULL"],
    "int4": ["0", "1", "-1", "2", "3", "7", "10", "100", "2147483647", "-2147483648", "65", "NULL"],
    "int8": ["0", "1", "-1", "5", "4294967296", "9223372036854775807", "-9223372036854775808", "NULL"],
    "float4": ["0", "1.5", "-2.25", "1e10", "1e-10", "NaN", "Infinity", "-Infinity", "3.4e38", "NULL"],
    "float8": ["0", "-0", "1.5", "-2.25", "0.1", "1e100", "1e-100", "NaN", "Infinity", "-Infinity", "NULL"],
    "numeric": ["0", "1.50", "-2.25", "0.001", "12345678901234567890.123456789", "1e-20", "NaN", "Infinity",
                "-Infinity", "99999", "NULL"],
    "text": ["", "a", "abc", "ABC def", " x ", "héllo", "日本語", "a,b,c", "100%", "x_y", "back\\slash", "2020-02-30",
             "42", "{1,2}", "a.b.c", "NULL"],
    "varchar": ["", "varchar", "Zz", "NULL"],
    "bpchar": ["ab  ", "x", "NULL"],
    "name": ["name", "pg_class", ""],
    "char": ["a", "", "\\377"],
    "bytea": ["\\x", "\\x00ff10", "\\x616263", "abc", "NULL"],
    "date": ["2000-01-01", "2024-02-29", "1999-12-31", "0044-03-15 BC", "infinity", "-infinity", "5874897-12-31",
             "NULL"],
    "time": ["00:00:00", "23:59:59.999999", "24:00:00", "12:34:56.789", "NULL"],
    "timetz": ["00:00:00+00", "23:59:59-08", "12:34:56.789+05:30", "NULL"],
    "timestamp": ["2000-01-01 00:00:00", "2024-02-29 12:34:56.789", "1969-12-31 23:59:59.999999", "infinity",
                  "4713-01-01 00:00:00 BC", "294276-12-31 23:59:59", "NULL"],
    "timestamptz": ["2000-01-01 00:00:00+00", "2024-03-10 02:30:00 America/Los_Angeles", "-infinity",
                    "2024-11-03 01:30:00-07", "NULL"],
    "interval": ["0", "1 day", "-1 month 3 days", "1 year 2 mons 3 days 04:05:06.789", "infinity", "36:00:00",
                 "178000000 years", "NULL"],
    "uuid": ["00000000-0000-0000-0000-000000000000", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
             "019535d9-3df7-79fb-b466-fa907fa17f9e", "NULL"],
    "inet": ["192.168.1.5/24", "10.0.0.1", "::1", "2001:db8::/32", "NULL"],
    "cidr": ["192.168.1.0/24", "10.0.0.0/8", "::/0", "NULL"],
    "macaddr": ["08:00:2b:01:02:03", "ff:ff:ff:ff:ff:ff"],
    "macaddr8": ["08:00:2b:01:02:03:04:05", "08:00:2b:ff:fe:01:02:03"],
    "json": ["{}", "[]", "null", "1", "\"a\"", "{\"a\":1,\"b\":[1,2,{\"c\":null}]}", "[1, 2.50, \"x\", true]", "NULL"],
    "jsonb": ["{}", "[]", "null", "1.50", "\"a\"", "{\"a\":1,\"b\":[1,2,{\"c\":null}]}", "[1,2.50,\"x\",true]",
              "{\"b\":2,\"a\":{\"x\":\"y\"}}", "NULL"],
    "jsonpath": ["$", "$.a", "$.b[*]", "strict $.a.x", "$[*] ? (@ > 1)", "$.**", "$.b.size()"],
    "point": ["(0,0)", "(1.5,-2)", "(NaN,1)", "(1e300,1)", "(Infinity,0)"],
    "lseg": ["[(0,0),(1,1)]", "[(1,2),(1,2)]", "[(-1,5),(3,0)]"],
    "line": ["{1,-1,0}", "{0,1,3}", "{1,0,-2}"],
    "box": ["(1,1),(0,0)", "(5,3),(-2,-1)", "(0,0),(0,0)"],
    "path": ["[(0,0),(1,1),(2,0)]", "((0,0),(4,0),(4,3))", "[(1,1)]"],
    "polygon": ["((0,0),(4,0),(4,3))", "((0,0),(0,2),(2,2),(2,0))", "((1,1))"],
    "circle": ["<(0,0),1>", "<(1.5,2),0>", "<(3,3),2.5>"],
    "bit": ["1010", "0", "11111111"],
    "varbit": ["", "101", "0000111100001111", "NULL"],
    "money": ["0", "12.34", "-1000.50", "92233720368547758.07"],
    "oid": ["0", "1", "25", "4294967295"],
    "pg_lsn": ["0/0", "16/B374D848", "FFFFFFFF/FFFFFFFF"],
    "xid8": ["0", "3", "18446744073709551615"],
    "tsvector": ["", "'a':1 'b':2", "'cat':3A,5 'dog':1B", "'x' 'y' 'z'"],
    "tsquery": ["", "'a'", "'a' & 'b'", "'cat' <-> 'dog'", "!'x' | 'y':*A"],
    "int4range": ["empty", "[1,5)", "(,3]", "[7,)", "(,)", "NULL"],
    "int8range": ["empty", "[1,5)", "(,3]"],
    "numrange": ["empty", "[1.5,5.25]", "(,3.0)", "(1,1.5)"],
    "daterange": ["empty", "[2020-01-01,2020-02-01)", "(,2000-01-01]"],
    "tsrange": ["empty", "[2020-01-01 00:00,2020-02-01 12:00)", "(,)"],
    "tstzrange": ["empty", "[2020-01-01 00:00+00,2020-02-01 12:00+00)"],
    "int4multirange": ["{}", "{[1,5),[7,9)}", "{(,3)}"],
    "nummultirange": ["{}", "{[1.5,2.5],[3,4)}"],
    "datemultirange": ["{}", "{[2020-01-01,2020-02-01)}"],
    "_int4": ["{}", "{1,2,3}", "{NULL,5}", "{{1,2},{3,4}}", "[0:2]={7,8,9}", "NULL"],
    "_int8": ["{}", "{1,9223372036854775807}"],
    "_float8": ["{}", "{1.5,NaN,-0}"],
    "_numeric": ["{}", "{1.50,NaN,-3}"],
    "_text": ["{}", "{a,b,NULL}", "{\"x y\",\"\",\"a,b\"}", "{{a,b},{c,d}}", "NULL"],
    "_bool": ["{t,f,NULL}"],
    "_date": ["{2020-01-01,infinity}"],
}

SKIP_FUNC = re.compile(
    r"^(pg_|has_|row_security|current_|session_|inet_(client|server)|version$|txid_|lo_|lowrite|loread|set_config|"
    r"query_to|table_to|schema_to|database_to|cursor_to|binary_upgrade|gin_|gist_|brin|spg_|bt|hash.*_extended$|ts_stat|"
    r"nextval|currval|setval|lastval|random|gen_random|uuidv|now$|clock_|statement_|timeofday|transaction_|"
    r"get_|col_description|obj_desc|shobj|to_reg|.*_support$|.*selfuncs|.*sel$|.*sel_|.*joinsel|.*recv$|"
    r"amvalidate|array_unnest_support|convert|dsimple|enum_|fmgr_|heap_tableam|jsonb_populate|json_populate|"
    r"makeaclitem|acl|plpgsql|ri_|suppress_|trigger|tsvector_update|unique_key|xmlvalidate|unicode_|icu_|"
    r"array_sample|array_shuffle|getpgusername|getdatabase|mxid|age$|xmin|.*_transfn|.*_accum|.*_combine|.*_finalfn|"
    r".*_serialize|.*_deserialize|repeat$|lpad|rpad|generate_series|error_on_null|shift_jis|.*_to_(utf8|win|iso|koi8|mic|"
    r"alt|sjis|euc|big5|gb).*|utf8_to|mic_to|.*_typanalyze|.*_sortsupport|.*_skipsupport|system_user|is_normalized|"
    r"d?cbrt$|asinh$|network_cmp$|erfc?$|l?gamma$|xml|aggregate_dummy|window_|.*_inv$|.*_stype_)")


class Run:
    def __init__(self, host, port, db):
        self.args = [PSQL, "-X", "-h", host, "-p", str(port), "-U", "postgres", "-d", db]

    def out(self, text, timeout=300):
        with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False) as f:
            f.write(text)
        try:
            r = subprocess.run(self.args + ["-f", f.name], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=timeout)
            return r.stdout.decode("utf-8", "replace").replace(f.name, "FILE")
        except subprocess.TimeoutExpired as e:
            return (e.stdout or b"").decode("utf-8", "replace") + "\nTIMEOUT\n"
        finally:
            os.unlink(f.name)

    def rows(self, query):
        r = subprocess.run(self.args + ["-At", "-F", "\t", "-c", query], capture_output=True, text=True, check=True)
        return [l.split("\t") for l in r.stdout.splitlines()]


def quote(s):
    return "'" + s.replace("'", "''") + "'"


class Catalog:
    """What the reference server knows about the types of LITERALS."""

    def __init__(self, ref):
        self.types = {}
        names = ",".join(quote(t) for t in LITERALS)
        for oid, name in ref.rows("select oid, typname from pg_type where typname in (%s) and typnamespace = 11" % names):
            self.types[oid] = name
        self.sqlname = {t: ("pg_catalog.\"" + t + "\"" if t in ("char", "name", "bit") else t) for t in LITERALS}
        self.sqlname.update({t: t[1:] + "[]" for t in LITERALS if t[0] == "_"})
        self.funcs, self.aggs, self.wins = {}, {}, {}
        q = """select p.oid, p.proname, p.prokind, p.prorettype, array_to_string(p.proargtypes, ' '), p.proretset
               from pg_proc p where p.pronamespace = 11 and p.prokind in ('f','a','w') and p.provariadic = 0
               and (p.prokind <> 'f' or p.provolatile <> 'v') order by p.proname, p.oid"""
        ordered = {r[0] for r in ref.rows("select aggfnoid::oid from pg_aggregate where aggkind <> 'n'")}
        for oid, name, kind, ret, args, retset in ref.rows(q):
            al = args.split()
            if ret not in self.types or any(a not in self.types for a in al) or SKIP_FUNC.match(name):
                continue
            if name in ("bpchar", "polygon", "bit") and self.types[al[0]] in ("char", "int4", "int8"):
                continue
            if oid in ordered or retset == "t" or not re.match(r"^[a-z_][a-z0-9_]*$", name):
                continue
            to = {"f": self.funcs, "a": self.aggs, "w": self.wins}[kind]
            to.setdefault(self.types[ret], []).append((name, [self.types[a] for a in al]))
        self.ops = {}
        q = """select o.oprname, o.oprleft, o.oprright, o.oprresult from pg_operator o join pg_proc p on p.oid = o.oprcode
               where o.oprnamespace = 11 and p.provolatile <> 'v' order by o.oprname, o.oid"""
        for name, l, r, res in ref.rows(q):
            if name == "||/":
                continue
            if res in self.types and r in self.types and (l == "0" or l in self.types):
                self.ops.setdefault(self.types[res], []).append((name, self.types.get(l), self.types[r]))
        self.casts = {}
        for s, t in ref.rows("select castsource, casttarget from pg_cast where castmethod <> 'b' order by oid"):
            if s in self.types and t in self.types and (self.types[s], self.types[t]) != ("char", "bpchar"):
                self.casts.setdefault(self.types[t], []).append(self.types[s])


# the columns of the fuzz tables; the rows are made from the literals, with a fixed seed
TABLES = {
    "fz_a": ["id int4", "i int4", "b int8", "n numeric", "t text", "d date", "f float8", "k bool"],
    "fz_b": ["id int4", "i int4", "t text", "ts timestamp", "j jsonb", "a _int4", "iv interval"],
    "fz_c": ["id int4", "i int4", "r int4range", "u uuid", "v varchar", "ta _text", "n numeric"],
}


def table_script():
    rnd = random.Random(7)
    out = ["set client_min_messages = error;"]
    for t, cols in TABLES.items():
        out.append("drop table if exists %s;" % t)
        defs = []
        for c in cols:
            n, ty = c.split()
            defs.append("%s %s" % (n, ty[1:] + "[]" if ty[0] == "_" else ty))
        out.append("create table %s (%s) with (autovacuum_enabled = off);" % (t, ", ".join(defs)))
        for i in range(60):
            vals = [str(i)]
            for c in cols[1:]:
                ty = c.split()[1]
                v = str(rnd.randrange(0, 12)) if ty == "int4" and rnd.random() < 0.9 else rnd.choice(LITERALS[ty])
                vals.append("NULL" if v == "NULL" else quote(v))
            out.append("insert into %s values (%s);" % (t, ", ".join(vals)))
        out.append("create index on %s (i);" % t)
        out.append("create unique index on %s (id);" % t)
        out.append("analyze %s;" % t)
    return "\n".join(out) + "\n"


class Gen:
    def __init__(self, cat, rnd, ordered=True):
        self.c, self.r, self.ordered = cat, rnd, ordered

    def literal(self, ty):
        v = self.r.choice(LITERALS[ty])
        if v == "NULL":
            return "NULL::" + self.c.sqlname[ty]
        return quote(v) + "::" + self.c.sqlname[ty]

    def expr(self, ty, depth, cols=()):
        """An expression of type `ty`; `cols` are (name, type) pairs it can use."""
        r = self.r
        mine = [n for n, t in cols if t == ty]
        if depth <= 0 or r.random() < 0.15:
            if mine and r.random() < 0.8:
                return r.choice(mine)
            return self.literal(ty)
        x = r.random()
        if ty == "bool" and x < 0.25:
            k = r.randrange(7)
            if k == 0:
                return "(%s and %s)" % (self.expr("bool", depth - 1, cols), self.expr("bool", depth - 1, cols))
            if k == 1:
                return "(%s or %s)" % (self.expr("bool", depth - 1, cols), self.expr("bool", depth - 1, cols))
            if k == 2:
                return "(not %s)" % self.expr("bool", depth - 1, cols)
            t = r.choice(list(LITERALS))
            if k == 3:
                return "(%s is %snull)" % (self.expr(t, depth - 1, cols), r.choice(["", "not "]))
            t = r.choice(["int4", "text", "numeric", "date", "float8", "uuid", "interval"])
            if k == 4:
                return "(%s is %sdistinct from %s)" % (self.expr(t, depth - 1, cols), r.choice(["", "not "]),
                                                       self.expr(t, depth - 1, cols))
            if k == 5:
                return "(%s in (%s))" % (self.expr(t, depth - 1, cols),
                                         ", ".join(self.expr(t, 0, cols) for _ in range(r.randrange(1, 4))))
            return "(%s between %s and %s)" % tuple(self.expr(t, depth - 1, cols) for _ in range(3))
        if x < 0.32:
            k = r.randrange(4)
            if k == 0:
                return "(case when %s then %s else %s end)" % (self.expr("bool", depth - 1, cols),
                                                               self.expr(ty, depth - 1, cols),
                                                               self.expr(ty, depth - 1, cols))
            if k == 1:
                return "coalesce(%s, %s)" % (self.expr(ty, depth - 1, cols), self.expr(ty, depth - 1, cols))
            if k == 2 and ty in ("int4", "text", "numeric", "date", "timestamp", "float8", "interval", "uuid"):
                return "%s(%s, %s)" % (r.choice(["greatest", "least", "nullif"]), self.expr(ty, depth - 1, cols),
                                       self.expr(ty, depth - 1, cols))
        ways = []
        if ty in self.c.funcs:
            ways += ["f", "f", "f"]
        if ty in self.c.ops:
            ways += ["o", "o"]
        if ty in self.c.casts:
            ways.append("c")
        if ty == "text":
            ways.append("t")
        if not ways:
            return self.literal(ty)
        w = r.choice(ways)
        if w == "f":
            name, args = r.choice(self.c.funcs[ty])
            return "%s(%s)" % (self.call(name), ", ".join(self.expr(a, depth - 1, cols) for a in args))
        if w == "o":
            name, l, rt = r.choice(self.c.ops[ty])
            if l is None:
                return "(%s %s)" % (name, self.expr(rt, depth - 1, cols))
            return "(%s %s %s)" % (self.expr(l, depth - 1, cols), name, self.expr(rt, depth - 1, cols))
        if w == "c":
            return "%s::%s" % (self.expr(r.choice(self.c.casts[ty]), depth - 1, cols), self.c.sqlname[ty])
        t = r.choice([t for t in LITERALS if t != "text"])
        return "%s::text" % self.expr(t, depth - 1, cols)

    def call(self, name):
        return "pg_catalog.\"%s\"" % name

    def expr_query(self):
        n = self.r.randrange(1, 4)
        return "select " + ", ".join(self.expr(self.r.choice(list(LITERALS)), self.r.randrange(1, 4)) for _ in range(n))

    def input_query(self):
        ty = self.r.choice(list(LITERALS))
        v = self.r.choice([x for x in LITERALS[ty] if x != "NULL"] + ["x"])
        s = list(v)
        for _ in range(self.r.randrange(1, 4)):
            k = self.r.randrange(4)
            at = self.r.randrange(len(s) + 1)
            if k == 0 and s:
                del s[min(at, len(s) - 1)]
            elif k == 1:
                s.insert(at, self.r.choice("0123456789abcxyz{}[]()<>,.:;-+/\\\"' eEnNtT%$&|!*?@#~é"))
            elif k == 2 and s:
                s[min(at, len(s) - 1)] = self.r.choice("019aZ{}[](),.:-+/\" e")
            elif s:
                a = self.r.randrange(len(s))
                s[at:at] = s[a:a + self.r.randrange(1, 6)]
        return "select %s::%s" % (quote("".join(s)), self.c.sqlname[ty])

    # ------------------------------------------------------------------ data changes
    def dml_query(self):
        r = self.r
        t = r.choice(list(TABLES))
        cols = [c.split() for c in TABLES[t]]
        mine = self.cols_of(t, "t")
        o = r.choice(list(TABLES))
        ret = r.choice(["", " returning *", " returning old.*, new.*", " returning t.id, %s" % self.expr("text", 1, mine),
                        " returning with (old as o, new as n) o.i, n.i, t.id"])
        k = r.randrange(5)
        if k == 0:
            pick = [cols[0]] + r.sample(cols[1:], r.randrange(1, len(cols)))
            src = self.cols_of(o, "s")
            q = "insert into %s as t (%s) select %s from %s s where s.id < %d order by s.id" % (
                t, ", ".join(c[0] for c in pick),
                ", ".join(["s.id + %d" % r.choice([0, 55, 100])] + [self.expr(c[1], 1, src) for c in pick[1:]]), o,
                r.randrange(1, 20))
            x = r.random()
            if x < 0.4:
                c = r.choice(pick[1:])
                q += " on conflict (id) do update set %s = %s%s" % (
                    c[0], self.expr(c[1], 1, mine + self.cols_of(t, "excluded")),
                    r.choice(["", " where t.i > 3"]))
            elif x < 0.6:
                q += " on conflict do nothing"
            elif x < 0.8:
                q += " on conflict (id) do select" + r.choice(["", " for update"])
                ret = ret or " returning *"
        elif k == 1:
            c = r.sample(cols[1:], r.randrange(1, 3))
            fr = self.cols_of(o, "s") if r.random() < 0.4 else []
            q = "update %s t set %s%s where %s%s" % (
                t, ", ".join("%s = %s" % (a[0], self.expr(a[1], 1, mine)) for a in c),
                " from %s s" % o if fr else "", "s.id = t.id and " if fr else "", self.expr("bool", 2, mine + fr))
        elif k == 2:
            us = r.random() < 0.3
            q = "delete from %s t%s where %s%s" % (t, " using %s s" % o if us else "", "s.id = t.i and " if us else "",
                                                   self.expr("bool", 2, mine))
        elif k == 3:
            both = mine + self.cols_of(o, "s")
            c, d = r.choice(cols[1:]), r.choice(cols[1:])
            sc = self.cols_of(o, "s")
            arms = [" when matched%s then update set %s = %s" % (
                        r.choice(["", " and " + self.expr("bool", 1, both)]), c[0], self.expr(c[1], 1, both)),
                    " when matched then " + r.choice(["delete", "do nothing"]),
                    " when not matched then insert (id, %s) values (s.id, %s)" % (d[0], self.expr(d[1], 1, sc)),
                    " when not matched by source%s then %s" % (
                        r.choice(["", " and t.id < 10"]), r.choice(["delete", "update set i = 0"]))]
            q = "merge into %s t using %s s on t.id = s.id + %d%s" % (
                t, o, r.choice([0, 50]), "".join(a for a in arms if r.random() < 0.6) or arms[0])
            if ret:
                ret = r.choice([" returning merge_action(), t.id", " returning merge_action(), old.id, new.id, s.id"])
        else:
            q = "with d as (delete from %s t where %s returning *) insert into %s select * from d where id < 30" % (
                t, self.expr("bool", 1, mine), t)
            ret = " returning id"
        q += ret
        # the rows afterwards tell whether the change was the same one
        return "begin;\n%s;\nselect count(*), md5(string_agg(x::text, ',' order by x.id, x::text)) from %s x;\nrollback" % (q, t)

    # ------------------------------------------------------------------ set-returning functions
    def srf_item(self):
        r = self.r
        e = lambda t: self.expr(t, r.randrange(0, 2))
        k = r.randrange(14)
        return ["generate_series(%d, %d, %d)" % (r.randrange(-3, 4), r.randrange(-3, 8), r.choice([1, 2, -1, 0, 3])),
                "generate_series('2024-01-30'::timestamp, '2024-04-01', %s)" % r.choice(["'1 month'", "'17 days'", "'0'"]),
                "generate_series(1.5, 3.0, %s)" % r.choice(["0.5", "-0.5", "'NaN'", "0"]),
                "unnest(%s)" % e(r.choice(["_int4", "_text", "_numeric", "_float8"])),
                "regexp_split_to_table(%s, %s)" % (e("text"), r.choice(["','", "''", "'\\s*'", "'[a-c]'"])),
                "string_to_table(%s, %s)" % (e("text"), r.choice(["','", "''", "NULL", "'b'"])),
                "jsonb_array_elements(%s)" % e("jsonb"), "json_array_elements_text(%s)" % e("json"),
                "jsonb_object_keys(%s)" % e("jsonb"), "jsonb_each(%s)" % e("jsonb"), "json_each_text(%s)" % e("json"),
                "generate_subscripts(%s, 1)" % e("_int4"), "regexp_matches(%s, '([a-c])(.)?', 'g')" % e("text"),
                "jsonb_path_query(%s, %s)" % (e("jsonb"), self.literal("jsonpath"))][k]

    def srf_query(self):
        r = self.r
        k = r.randrange(5)
        if k == 0:
            return "select " + ", ".join(self.srf_item() for _ in range(r.randrange(1, 4)))
        if k == 1:
            return "select * from %s with ordinality" % self.srf_item()
        if k == 2:
            return "select * from rows from (%s) %s" % (", ".join(self.srf_item() for _ in range(r.randrange(1, 4))),
                                                       r.choice(["", "with ordinality"]))
        if k == 3:
            return "select x.id, g.* from fz_b x, lateral %s g where x.id < 6 order by 1" % r.choice(
                ["unnest(x.a)", "jsonb_each(x.j)", "generate_series(1, x.i)", "string_to_table(x.t, ',')",
                 "jsonb_path_query(x.j, '$.**')"])
        return "select %s, count(*) from generate_series(1, 3) g group by 1 order by 1 limit 5" % r.choice(
            ["generate_series(1, g)", "unnest(array[g, g + 1])", "g + generate_series(0, 1)"])

    # ------------------------------------------------------------------ SQL/JSON
    def json_query(self):
        r = self.r
        doc = self.expr(r.choice(["jsonb", "jsonb", "json"]), r.randrange(0, 2))
        path = r.choice(LITERALS["jsonpath"] + ["lax $.b[1]", "$.b[last]", "$.b[0 to 1].type()", "$.keyvalue()",
                                               "$.b ? (@.size() > $x)", "$.a.double()", "$.*.string()", "$[1].number()",
                                               "strict $.nope", "$.b[*] ? (@ like_regex \"^x\")", "1 + $.a * 2", "-$.a"])
        ps = r.choice(["", " passing %s as x" % self.expr(r.choice(["int4", "text", "numeric", "date"]), 0)])
        ty = r.choice(["int4", "text", "numeric", "date", "jsonb", "bool", "varchar", "_int4", "float8", "bytea"])
        on = r.choice(["", " null on empty", " error on empty", " default %s on empty" % self.literal(ty)]) + \
            r.choice(["", " null on error", " error on error", " default %s on error" % self.literal(ty)])
        k = r.randrange(9)
        if k == 0:
            return "select json_value(%s, %s%s returning %s%s)" % (doc, quote(path), ps, self.c.sqlname[ty], on)
        if k == 1:
            return "select json_query(%s, %s%s returning %s%s%s)" % (
                doc, quote(path), ps, self.c.sqlname[ty],
                r.choice(["", " with wrapper", " with conditional wrapper", " omit quotes", " keep quotes",
                          " without wrapper"]),
                r.choice(["", " empty array on empty", " error on error", " empty object on error"]))
        if k == 2:
            return "select json_exists(%s, %s%s%s)" % (doc, quote(path), ps,
                                                      r.choice(["", " true on error", " error on error", " unknown on error"]))
        if k == 3:
            f = r.choice(["json", "jsonb"])
            return "select json_object(%s%s%s returning %s)" % (
                ", ".join("%s: %s" % (self.literal("text"), self.expr(r.choice(list(LITERALS)), 0))
                          for _ in range(r.randrange(1, 4))),
                r.choice(["", " null on null", " absent on null"]), r.choice(["", " with unique", " without unique keys"]), f)
        if k == 4:
            return "select json_array(%s%s returning %s)" % (
                ", ".join(self.expr(r.choice(list(LITERALS)), 0) for _ in range(r.randrange(1, 4))),
                r.choice(["", " null on null", " absent on null"]), r.choice(["json", "jsonb", "text"]))
        if k == 5:
            return "select %s is %sjson%s%s" % (self.expr(r.choice(["text", "jsonb", "json"]), 0), r.choice(["", "not "]),
                                               r.choice(["", " object", " array", " scalar", " value"]),
                                               r.choice(["", " with unique keys"]))
        if k == 6:
            return "select %s(%s%s) from fz_b x where x.id < 9" % (
                "json_objectagg", "x.id: x.%s" % r.choice(["i", "t", "j", "ts"]),
                r.choice(["", " absent on null", " null on null with unique keys"]))
        if k == 7:
            return "select %s(%s, %s)" % (r.choice(["jsonb_path_exists", "jsonb_path_match", "jsonb_path_query_array",
                                                    "jsonb_path_query_first"]), self.expr("jsonb", 0), quote(path) + "::jsonpath")
        return ("select * from json_table(%s, %s columns (n for ordinality, a %s path %s%s, e %s exists path '$.a', "
                "nested path '$.b[*]' columns (c text path '$', d jsonb path '$.c')))") % (
            doc, quote(r.choice(["$", "$[*]", "$.*", "strict $.b[*]"])), self.c.sqlname[ty], quote(path), on,
            r.choice(["bool", "int4", "text"]))

    # ------------------------------------------------------------------ polymorphic functions, arrays, rows
    def poly_query(self):
        r = self.r
        t = r.choice(["int4", "text", "numeric", "float8"])
        arr = lambda: self.expr("_" + t, r.randrange(0, 2))
        el = lambda: self.expr(t, r.randrange(0, 2))
        n = lambda: str(r.randrange(-1, 5))
        forms = [
            lambda: "array_append(%s, %s)" % (arr(), el()), lambda: "array_prepend(%s, %s)" % (el(), arr()),
            lambda: "array_cat(%s, %s)" % (arr(), arr()), lambda: "%s || %s" % (arr(), arr()),
            lambda: "array_position(%s, %s)" % (arr(), el()), lambda: "array_positions(%s, %s)" % (arr(), el()),
            lambda: "array_remove(%s, %s)" % (arr(), el()), lambda: "array_replace(%s, %s, %s)" % (arr(), el(), el()),
            lambda: "array_fill(%s, array[%s, %s], array[%s, 1])" % (el(), n(), n(), n()),
            lambda: "array_to_string(%s, ',', %s)" % (arr(), self.literal("text")),
            lambda: "trim_array(%s, %s)" % (arr(), n()), lambda: "array_dims(%s)" % arr(),
            lambda: "array_length(%s, %s)" % (arr(), n()), lambda: "array_sort(%s)" % arr(),
            lambda: "array_reverse(%s)" % arr(), lambda: "cardinality(%s)" % arr(),
            lambda: "(%s)[%s]" % (arr(), n()), lambda: "(%s)[%s:%s]" % (arr(), n(), n()), lambda: "(%s)[:%s]" % (arr(), n()),
            lambda: "%s %s %s(%s)" % (el(), r.choice(["=", "<", "<>", ">="]), r.choice(["any", "all"]), arr()),
            lambda: "%s %s %s" % (arr(), r.choice(["@>", "<@", "&&", "=", "<"]), arr()),
            lambda: "array[%s, %s] || %s" % (el(), el(), el()), lambda: "array[%s, %s]" % (arr(), arr()),
            lambda: "row(%s, %s) %s row(%s, %s)" % (el(), self.literal("date"), r.choice(["=", "<", "<=", "is distinct from",
                                                                                       "<>"]), el(), self.literal("date")),
            lambda: "row(%s, %s)" % (el(), arr()), lambda: "to_json(row(%s, %s))" % (el(), arr()),
            lambda: "width_bucket(%s, %s)" % (el(), arr()), lambda: "num_nulls(%s, %s, %s)" % (el(), arr(), self.literal("date")),
            lambda: "concat(%s, %s, %s)" % (el(), arr(), self.expr(r.choice(list(LITERALS)), 0)),
            lambda: "concat_ws(%s, %s, %s)" % (self.literal("text"), el(), self.expr(r.choice(list(LITERALS)), 0)),
            lambda: "format(%s, %s, %s)" % (r.choice(["'%s|%10s'", "'%I %L'", "'%2$s %1$s'", "'%-8s|%%|%*s'", "'%x'"]),
                                          self.literal("text"), self.literal("int4")),
            lambda: "jsonb_build_object(%s, %s)" % (el(), arr()), lambda: "jsonb_build_array(%s, %s)" % (el(), arr()),
            lambda: "lower(%s)" % self.expr(r.choice([x for x in LITERALS if x.endswith("range")]), 1),
            lambda: "multirange(%s)" % self.expr("int4range", 1), lambda: "unnest(%s)" % self.expr("int4multirange", 1),
            lambda: "hash_array(%s)" % arr(), lambda: "pg_typeof(%s)" % self.expr(r.choice(list(LITERALS)), 1),
            lambda: "to_char(%s, %s)" % (self.expr(r.choice(["numeric", "int4", "float8", "timestamp", "interval"]), 0),
                                       r.choice(["'999.99'", "'FM0999.9MI'", "'9.99EEEE'", "'RN'", "'S9,999PR'", "'L99D9'",
                                                 "'YYYY-MM-DD HH24:MI:SS.US'", "'Day, DDth Mon YYYY'", "'IYYY-IW-ID Q J'",
                                                 "'HH12 AM TZ OF'", "'FMDDD CC SSSS'", "'\"x\"YY'"])),
        ]
        if self.ordered and r.random() < 0.25:
            c = {"int4": "x.i", "text": "x.t", "numeric": "x.n", "float8": "x.f"}[t]
            fr = r.choice(["0.5", "0", "1", "array[0.1, 0.5, 0.9]", "NULL", "1.5"])
            return "select %s from fz_a x%s" % (r.choice([
                "percentile_cont(%s) within group (order by x.f)" % fr, "percentile_disc(%s) within group (order by %s)" % (fr, c),
                "mode() within group (order by %s)" % c, "rank(%s) within group (order by %s)" % (el(), c),
                "dense_rank(%s) within group (order by %s desc)" % (el(), c),
                "percent_rank(%s) within group (order by %s nulls first)" % (el(), c),
                "cume_dist(%s) within group (order by %s)" % (el(), c), "array_agg(%s order by %s, x.id)" % (c, c),
                "array_agg(distinct %s)" % c, "string_agg(distinct x.t, ',' order by x.t)", "any_value(1)"]),
                r.choice(["", " where x.i > 3", " group by x.i order by x.i"]))
        return "select " + ", ".join(r.choice(forms)() for _ in range(r.randrange(1, 4)))

    # ------------------------------------------------------------------ definitions
    DDL_TYPES = ["int4", "int8", "text", "varchar", "numeric", "date", "timestamp", "bool", "float8", "uuid", "jsonb",
                 "interval", "int4range", "_int4", "_text", "point", "bytea", "inet"]

    def coldef(self, name, ty, before):
        r = self.r
        d = "%s %s" % (name, self.c.sqlname[ty])
        if ty == "varchar" and r.random() < 0.5:
            d = "%s varchar(%d)" % (name, r.randrange(1, 9))
        if ty == "numeric" and r.random() < 0.5:
            d = "%s numeric(%d,%d)" % (name, r.randrange(1, 9), r.randrange(-1, 4))
        if ty == "text" and r.random() < 0.2:
            d += ' collate "C"'
        x = r.random()
        if x < 0.3:
            d += " default " + self.expr(ty, r.randrange(0, 3))
        elif x < 0.45 and before:
            d += " generated always as (%s)%s" % (self.expr(ty, 2, before), r.choice([" stored", " virtual", ""]))
        elif x < 0.5 and ty in ("int4", "int8"):
            d += " generated %s as identity" % r.choice(["always", "by default"])
        if r.random() < 0.2:
            d += " not null"
        if r.random() < 0.2:
            d += " check (%s)" % self.expr("bool", 1, before + [(name, ty)])
        if r.random() < 0.08:
            d += r.choice([" unique", " primary key"])
        return d

    def ddl_query(self):
        r = self.r
        cols, defs = [], []
        for k in range(r.randrange(2, 6)):
            ty = r.choice(self.DDL_TYPES)
            defs.append(self.coldef("c%d" % k, ty, list(cols)))
            cols.append(("c%d" % k, ty))
        if r.random() < 0.3:
            defs.append("constraint k%d check (%s)%s" % (r.randrange(3), self.expr("bool", 2, cols),
                                                        r.choice(["", " no inherit", " not enforced"])))
        out = ["begin", "create table fz_t (%s)" % ", ".join(defs)]
        rows = ["insert into fz_t (%s) values (%s)" % (c[0], self.expr(c[1], 1)) for c in r.sample(cols, min(2, len(cols)))]
        out += rows
        c = lambda: r.choice(cols)
        for _ in range(r.randrange(1, 5)):
            a, b = c(), c()
            nt = r.choice(self.DDL_TYPES)
            ex = lambda t: self.expr(t, 2, cols)
            out.append(r.choice([
                lambda: "alter table fz_t add column n%d %s" % (r.randrange(9), self.coldef("x", nt, cols)[2:]),
                lambda: "alter table fz_t drop column %s%s" % (a[0], r.choice(["", " cascade"])),
                lambda: "alter table fz_t alter column %s type %s using %s" % (a[0], self.c.sqlname[nt], ex(nt)),
                lambda: "alter table fz_t alter column %s type %s" % (a[0], self.c.sqlname[nt]),
                lambda: "alter table fz_t alter column %s set default %s" % (a[0], self.expr(a[1], 2)),
                lambda: "alter table fz_t alter column %s %s" % (a[0], r.choice(["drop default", "set not null",
                    "drop not null", "drop expression", "set statistics 50", "set storage external", "drop identity",
                    "add generated always as identity", "set compression pglz"])),
                lambda: "alter table fz_t alter column %s set expression as (%s)" % (a[0], ex(a[1])),
                lambda: "alter table fz_t add constraint z%d check (%s)%s" % (r.randrange(3), ex("bool"),
                                                                              r.choice(["", " not valid"])),
                lambda: "alter table fz_t rename column %s to r%d" % (a[0], r.randrange(3)),
                lambda: "create %sindex on fz_t %s(%s%s)%s" % (
                    r.choice(["", "unique "]), r.choice(["", "", "using hash ", "using gist ", "using gin ", "using brin "]),
                    r.choice([a[0], "(%s)" % ex(nt)]), r.choice(["", " desc", ", " + b[0], " nulls first"]),
                    r.choice(["", " where " + ex("bool"), " include (%s)" % b[0]])),
                lambda: "create view fz_v%d as select %s from fz_t where %s" % (
                    r.randrange(9), ", ".join("%s as v%d" % (ex(r.choice(self.DDL_TYPES)), k) for k in range(2)), ex("bool")),
                lambda: "create statistics fz_s%d on %s, (%s) from fz_t" % (r.randrange(9), a[0], ex(nt)),
                lambda: "comment on column fz_t.%s is 'x'" % a[0],
                lambda: rows[0],
            ])())
        # psql puts a savepoint before each statement, so that an error does not end the others
        text = "\\set ON_ERROR_ROLLBACK on\n" + ";\n".join(out)
        return (text + ";\n\\d+ fz_t\nselect viewname, definition from pg_views where viewname like 'fz_v%' order by 1;\n"
                "select conname, pg_get_constraintdef(oid) from pg_constraint where conrelid = to_regclass('fz_t') order by 1;\n"
                "select * from fz_t;\nrollback;\n\\unset ON_ERROR_ROLLBACK\nselect 1")

    # ------------------------------------------------------------------ PL/pgSQL
    def pl_query(self):
        r = self.r
        tys = [r.choice(["int4", "text", "numeric", "date", "bool", "_int4", "jsonb", "float8", "interval"]) for _ in range(3)]
        vs = [("v%d" % i, t) for i, t in enumerate(tys)]
        d = "".join("  %s %s%s := %s;\n" % (n, self.c.sqlname[t], r.choice(["", " not null", ""]),
                                           self.expr(t, 1)) for n, t in vs)

        def stmt(depth):
            v = r.choice(vs)
            k = r.randrange(13)
            if k < 4:
                return "%s := %s;" % (v[0], self.expr(v[1], 2, vs))
            if k == 4:
                return "raise notice '%% %%', %s, %s;" % (v[0], self.expr(r.choice(["text", "int4"]), 1, vs))
            if depth <= 0 or k == 5:
                return "raise notice '%%', %s;" % r.choice(vs)[0]
            if k == 6:
                return "if %s then\n%s\nelsif %s then\n%s\nelse\n%s\nend if;" % (
                    self.expr("bool", 2, vs), stmt(depth - 1), self.expr("bool", 1, vs), stmt(depth - 1), stmt(depth - 1))
            if k == 7:
                return "for i in %s%d..%d loop\n%s\n%s\nend loop;" % (
                    r.choice(["", "reverse "]), r.randrange(4), r.randrange(4), stmt(depth - 1),
                    r.choice(["", "exit when i > 1;", "continue;"]))
            if k == 8:
                return "for r in select x.i, x.t from fz_b x where %s order by x.id limit 3 loop\n raise notice '%%', r;\n%s\nend loop;" % (
                    self.expr("bool", 1, vs + [("x.i", "int4"), ("x.t", "text")]), stmt(depth - 1))
            if k == 9:
                return "begin\n%s\n%s\nexception when %s then\n raise notice 'caught %% %%', sqlstate, sqlerrm;\n%s\nend;" % (
                    stmt(depth - 1), stmt(depth - 1), r.choice(["others", "division_by_zero", "data_exception",
                                                               "numeric_value_out_of_range or null_value_not_allowed"]),
                    stmt(depth - 1))
            if k == 10:
                return "case %s\nwhen %s then %s\nwhen %s then %s\n%send case;" % (
                    self.expr("int4", 1, vs), self.expr("int4", 0), stmt(depth - 1), self.expr("int4", 0), stmt(depth - 1),
                    r.choice(["", "else null;\n", "else %s\n" % stmt(depth - 1)]))
            if k == 11:
                return "execute 'select $1' into %s%s using %s;" % (r.choice(["", "strict "]), v[0], self.expr(v[1], 1, vs))
            return "select %s into %s%s from fz_a x where x.id %s %d;" % (
                self.expr(v[1], 1, vs), r.choice(["", "strict "]), v[0], r.choice(["=", "<", ">"]), r.choice([1, 2, 59, 99]))
        body = "\n".join(stmt(2) for _ in range(r.randrange(1, 5)))
        return "do $pl$\ndeclare\n%s  r record;\nbegin\n%s\nraise notice '%% %% %%', v0, v1, v2;\nend $pl$" % (d, body)

    # ------------------------------------------------------------------ SQL functions and prepared statements
    SMALL = ["int4", "text", "numeric", "date", "bool", "int8", "float8", "interval", "jsonb", "_int4"]

    def fn_query(self):
        r = self.r
        nargs = r.randrange(0, 4)
        tys = [r.choice(self.SMALL) for _ in range(nargs)]
        args = [("a%d" % i, t) for i, t in enumerate(tys)]
        ret = r.choice(self.SMALL)
        if r.random() < 0.35:
            params = [("$%d" % (i + 1), t) for i, t in enumerate(tys)]
            cols = params + self.cols_of("fz_a", "x")
            body = r.choice([
                lambda: "select x.id, %s from fz_a x where %s order by x.id" % (self.expr(ret, 2, cols),
                                                                               self.expr("bool", 2, cols)),
                lambda: "select %s" % self.expr(ret, 2, params),
                lambda: "update fz_a x set t = %s where %s returning id, t" % (self.expr("text", 1, cols),
                                                                              self.expr("bool", 1, cols)),
            ])()
            call = "execute fz_p%s" % ("(%s)" % ", ".join("%s" % self.expr(t, 1) for t in tys) if tys else "")
            return "\n".join([
                "\\set ON_ERROR_ROLLBACK on", "begin;",
                "set local plan_cache_mode = %s;" % r.choice(["auto", "force_generic_plan", "force_custom_plan"]),
                "prepare fz_p%s as %s;" % ("(%s)" % ", ".join(self.c.sqlname[t] for t in tys) if tys else "", body),
                "%s;" % call, "%s;" % call, "explain (costs off) %s;" % call, "rollback;", "deallocate all;",
                "\\unset ON_ERROR_ROLLBACK", "select 1"])
        sig = ", ".join("%s %s%s" % (a, self.c.sqlname[t], " default " + self.expr(t, 1)
                                    if i >= nargs - 1 and r.random() < 0.4 else "") for i, (a, t) in enumerate(args))
        opts = " ".join(o for o in [r.choice(["", "immutable", "stable", "volatile"]), r.choice(["", "strict"]),
                                    r.choice(["", "", "security definer"]), r.choice(["", "", "set datestyle = 'SQL, DMY'"]),
                                    r.choice(["", "cost 10"])] if o)
        cols = args + self.cols_of("fz_b", "x")
        k = r.randrange(5)
        rt = self.c.sqlname[ret]
        if k == 0:
            body = "select %s" % self.expr(ret, 2, args)
        elif k == 1:
            rt, body = "setof " + rt, "select %s from fz_b x where %s order by x.id" % (
                self.expr(ret, 1, cols), self.expr("bool", 1, cols))
        elif k == 2:
            u = r.choice(self.SMALL)
            rt = "table (o1 %s, o2 %s)" % (rt, self.c.sqlname[u])
            body = "select %s, %s from fz_b x where %s order by x.id limit 5" % (
                self.expr(ret, 1, cols), self.expr(u, 1, cols), self.expr("bool", 1, cols))
        elif k == 3:
            body = "insert into fz_c (id, i, v) values (1000, 1, %s); select %s from fz_c x where x.id > 58 order by x.id" % (
                self.expr("varchar", 1, args), self.expr(ret, 1, args + self.cols_of("fz_c", "x")))
        else:
            body = "select %s from fz_b x" % self.agg_of(ret, cols)
        if r.random() < 0.3:
            text = "begin atomic %s; end" % body
        else:
            text = "as $fz$ %s $fz$" % body
        call = lambda extra: "fz_f(%s)" % ", ".join(self.expr(t, 1, extra) for t in tys)
        a = self.cols_of("fz_a", "y")
        return "\n".join([
            "\\set ON_ERROR_ROLLBACK on", "begin;",
            "create function fz_f(%s) returns %s language sql %s %s;" % (sig, rt, opts, text),
            "select %s;" % call(()), "select * from %s;" % call(()),
            "select y.id, %s from fz_a y where y.id < 12 order by y.id;" % call(a),
            "select y.id, z.* from fz_a y, %s z where y.id < 5 order by y.id;" % call(a),
            "select fz_f();", "explain (verbose, costs off) select %s;" % call(()),
            "rollback;", "\\unset ON_ERROR_ROLLBACK", "select 1"])

    def agg_of(self, ty, cols):
        fs = [f for f in self.c.aggs.get(ty, []) if f[0] not in ("array_agg", "string_agg", "json_agg", "jsonb_agg")]
        if not fs:
            return "(array_agg(%s order by x.id))[1]" % self.expr(ty, 1, cols)
        name, args = self.r.choice(fs)
        return "%s(%s order by x.id)" % (self.call(name), ", ".join(self.expr(t, 1, cols) for t in args)) if args else "count(*)"

    # ------------------------------------------------------------------ triggers, views, row security, partitions
    def change(self, t, cols):
        """One INSERT, UPDATE, DELETE or MERGE of table `t`, whose first column is the key."""
        r = self.r
        tc = [("%s.%s" % ("t", n), ty) for n, ty in cols]
        c, d = r.choice(cols), r.choice(cols)
        pre = lambda n: [(n + "." + x, ty) for x, ty in cols]
        ret = r.choice(["", " returning *", " returning old, new", " returning %s" % self.expr("text", 1, tc)])
        return r.choice([
            lambda: "insert into %s as t (%s) values (%s), (%s)%s" % (
                t, ", ".join(n for n, _ in cols), ", ".join(self.expr(ty, 1) for _, ty in cols),
                ", ".join(self.expr(ty, 0) for _, ty in cols), ret),
            lambda: "update %s t set %s = %s where %s%s" % (t, c[0], self.expr(c[1], 1, tc), self.expr("bool", 2, tc), ret),
            lambda: "update %s t set %s = %s, %s = %s%s" % (t, cols[0][0], self.expr(cols[0][1], 1, tc), cols[1][0],
                                                          self.expr(cols[1][1], 1, tc), ret),
            lambda: "delete from %s t where %s%s" % (t, self.expr("bool", 2, tc), ret),
            lambda: "merge into %s t using fz_a s on t.%s = s.%s when matched then update set %s = %s when not matched and"
                    " s.id < 4 then insert (%s) values (%s)%s" % (
                        t, cols[0][0], "i" if cols[0][1] == "int4" else "id", c[0], self.expr(c[1], 1, tc + self.cols_of("fz_a", "s")),
                        d[0], self.expr(d[1], 1, self.cols_of("fz_a", "s")),
                        r.choice(["", " returning merge_action(), t.*"])),
        ])()

    def rel_script(self, setup, t, cols, after):
        out = ["\\set ON_ERROR_ROLLBACK on", "begin"] + setup
        out += [self.change(t, cols) for _ in range(self.r.randrange(2, 5))] + after
        return ";\n".join(out[1:]).join([out[0] + "\n", ";\nrollback;\n\\unset ON_ERROR_ROLLBACK\nselect 1"])

    def trig_query(self):
        r = self.r
        cols = [("k", "int4")] + [("c%d" % i, r.choice(self.SMALL)) for i in range(r.randrange(1, 4))]
        defs = ", ".join("%s %s" % (n, self.c.sqlname[t]) for n, t in cols)
        setup = ["create table fz_g (%s)" % defs,
                 "insert into fz_g select %s from fz_a x where x.id < 6" % ", ".join(
                     ["x.id"] + [self.expr(t, 1, self.cols_of("fz_a", "x")) for _, t in cols[1:]])]
        old, new = [("old." + n, t) for n, t in cols], [("new." + n, t) for n, t in cols]
        for i in range(r.randrange(1, 4)):
            level, when = r.choice(["row", "row", "statement"]), r.choice(["before", "after"])
            ev = r.choice(["insert", "update", "delete", "insert or update", "insert or update or delete", "update of k"])
            c = r.choice(cols)
            seen = (old if "insert" not in ev else []) + (new if "delete" not in ev else [])
            act = ""
            if level == "row" and when == "before" and "delete" not in ev:
                act = "new.%s := %s;" % (c[0], self.expr(c[1], 1, seen))
            tail = "return %s;" % ("coalesce(new, old)" if level == "row" and "delete" in ev else
                                   "new" if level == "row" and r.random() < 0.9 else "null")
            trans, tn = "", ""
            if when == "after" and " or " not in ev and " of " not in ev:
                tn = "o" if ev == "delete" else "n"
                trans = "referencing %s table as tt" % ("old" if ev == "delete" else "new")
            say = "raise notice '% % % % %', tg_name, tg_op, tg_when, old, new;"
            if tn:
                say = "raise notice '% %', tg_name, (select string_agg(x::text, ';' order by x::text) from tt x);"
            setup.append("create function fz_t%d() returns trigger language plpgsql as $t$ begin %s %s %s end $t$" % (
                i, say, act, tail))
            cond = "when (%s)" % self.expr("bool", 1, seen) if level == "row" and seen and r.random() < 0.4 else ""
            setup.append("create trigger fz_t%d %s %s on fz_g %s for each %s %s execute function fz_t%d()" % (
                i, when, ev, trans, level, cond, i))
        t = "fz_g"
        x = r.random()
        if x < 0.3:
            v = [(n, t_) for n, t_ in cols]
            setup.append("create view fz_gv as select %s from fz_g where %s%s" % (
                ", ".join(n for n, _ in v), self.expr("bool", 1, cols), r.choice(["", " with check option"])))
            t = "fz_gv"
        elif x < 0.5:
            setup += ["alter table fz_g enable row level security, force row level security",
                      "create policy p1 on fz_g using (%s)%s" % (self.expr("bool", 1, cols), r.choice(
                          ["", " with check (%s)" % self.expr("bool", 1, cols)])),
                      "create policy p2 on fz_g as restrictive for %s using (%s)" % (
                          r.choice(["select", "update", "delete"]), self.expr("bool", 1, cols)),
                      "create role fz_role", "grant all on fz_g, fz_a to fz_role", "set local role fz_role"]
        return self.rel_script(setup, t, cols, ["select * from fz_g order by k, fz_g::text",
                                               "select pg_get_triggerdef(oid) from pg_trigger where tgrelid = 'fz_g'::regclass"
                                               " order by tgname", "\\d+ %s\nselect 2" % t])

    def part_query(self):
        r = self.r
        kt = r.choice(["int4", "text", "date", "numeric"])
        cols = [("k", kt)] + [("c%d" % i, r.choice(self.SMALL)) for i in range(r.randrange(1, 4))]
        defs = ", ".join("%s %s" % (n, self.c.sqlname[t]) for n, t in cols)
        how = r.choice(["range", "list", "hash"])
        key = r.choice(["k", "k", "(%s)" % self.expr(kt, 1, cols[:1])]) if how != "hash" else "k"
        bounds = {"int4": ["0", "3", "7", "100"], "text": ["a", "b", "x", "日"], "numeric": ["0", "1.5", "10", "99999"],
                  "date": ["1999-01-01", "2000-06-01", "2024-01-01", "2030-01-01"]}[kt]
        setup = ["create table fz_p (%s) partition by %s (%s)" % (defs, how, key)]
        for i in range(3):
            if how == "range":
                fv = "from (%s) to (%s)" % (quote(bounds[i]) if i or r.random() < 0.5 else "minvalue", quote(bounds[i + 1]))
            elif how == "list":
                fv = "in (%s%s)" % (quote(bounds[i]), ", null" if i == 1 else "")
            else:
                fv = "with (modulus 3, remainder %d)" % i
            setup.append("create table fz_p%d partition of fz_p for values %s" % (i, fv))
        if how != "hash" and r.random() < 0.6:
            setup.append("create table fz_pd partition of fz_p default")
        if r.random() < 0.4:
            setup.append("create index on fz_p (%s)" % r.choice(cols)[0])
        if key == "k" and r.random() < 0.3:
            setup.append("alter table fz_p add %s (k)" % r.choice(["unique", "primary key"]))
        pc = [("p." + n, t) for n, t in cols]
        after = ["select tableoid::regclass, * from fz_p p order by 1, p::text",
                 "select * from fz_p p where %s order by p::text" % self.expr("bool", 1, pc),
                 "explain (costs off) select * from fz_p where k %s %s" % (r.choice(["=", "<", ">=", "is distinct from"]),
                                                                          self.literal(kt)),
                 "explain (costs off) select * from fz_p where k in (%s, %s) or k is null" % (self.literal(kt), self.literal(kt)),
                 r.choice(["alter table fz_p detach partition fz_p1", "drop table fz_p1", "truncate fz_p0",
                           "alter table fz_p alter column k type text", "alter table fz_p add column z int default 5",
                           "alter table fz_p add check (%s)" % self.expr("bool", 1, cols)]),
                 "select tableoid::regclass, * from fz_p p order by 1, p::text",
                 "select c.relname, pg_get_expr(c.relpartbound, c.oid), regexp_replace(pg_get_partition_constraintdef(c.oid),"
                 " '''\\d+''::oid', 'OID') from pg_class c"
                 " where c.relname like 'fz\\_p%' order by 1", "\\d+ fz_p\nselect 2"]
        return self.rel_script(setup, "fz_p", cols, after)

    # ------------------------------------------------------------------ sessions, nested queries, types
    def sess_query(self):
        """Cursors, savepoints, sequences, prepared statements and settings, mixed in one transaction."""
        r = self.r
        t = r.choice(list(TABLES))
        x = self.cols_of(t, "x")
        out = ["\\set ON_ERROR_ROLLBACK %s\nbegin%s" % (r.choice(["on", "on", "on", "off"]), r.choice(
            ["", " isolation level serializable", " isolation level repeatable read", " read only", " read only deferrable"]))]
        cs, sps, ps = [], [], []
        for i in range(r.randrange(6, 16)):
            k = r.randrange(14)
            if k < 2 or not cs:
                c = "c%d" % r.randrange(3)
                cs.append(c)
                out.append("declare %s %s%scursor %sfor select %s from %s x%s%s%s" % (
                    c, r.choice(["", "", "binary ", "insensitive ", "asensitive "]), r.choice(["", "scroll ", "no scroll "]),
                    r.choice(["", "", "with hold ", "without hold "]), ", ".join(["x.id"] + [self.expr(r.choice(self.SMALL), 1, x)]),
                    t, r.choice(["", " where " + self.expr("bool", 1, x)]), r.choice(["", " order by x.id", " order by x.id desc"]),
                    r.choice(["", "", " for update", " for share of x", " limit 7"])))
            elif k < 6:
                out.append("%s %s from %s" % (r.choice(["fetch", "fetch", "fetch", "move"]), r.choice(
                    ["next", "prior", "first", "last", "absolute 3", "absolute -2", "absolute 0", "relative 2", "relative -1",
                     "relative 0", "5", "all", "forward", "forward 3", "forward all", "backward", "backward 2", "backward all",
                     "0", "-3"]), r.choice(cs)))
            elif k == 6:
                out.append("update %s set i = i + 100 where current of %s%s" % (t, r.choice(cs), r.choice(["", " returning id, i"])))
            elif k == 7:
                out.append(r.choice(["delete from %s where current of %s returning id" % (t, r.choice(cs)), "close %s" % r.choice(cs),
                                     "close all"]))
            elif k == 8:
                n = "s%d" % r.randrange(3)
                sps.append(n)
                out.append("savepoint " + n)
            elif k == 9 and sps:
                out.append(r.choice(["rollback to savepoint %s", "release savepoint %s", "rollback to %s", "release %s"]) % r.choice(sps))
            elif k == 10:
                out.append(r.choice([
                    "create temp sequence sq%d increment by %d minvalue -5 maxvalue 8 start %d%s" % (
                        r.randrange(2), r.choice([1, 2, -1, 3, 0]), r.choice([0, 1, 8, -5]), r.choice(["", " cycle", " cache 3"])),
                    "select nextval('sq%d'), nextval('sq%d')" % (r.randrange(2), r.randrange(2)),
                    "select setval('sq%d', %d%s)" % (r.randrange(2), r.randrange(-6, 10), r.choice(["", ", false", ", true"])),
                    "select currval('sq%d'), lastval()" % r.randrange(2),
                    "select * from sq%d" % r.randrange(2),
                    "alter sequence sq%d %s" % (r.randrange(2), r.choice(["restart", "restart with 3", "as smallint", "no cycle",
                                                                         "increment 4", "maxvalue 3", "no minvalue"]))]))
            elif k == 11:
                n = "p%d" % r.randrange(2)
                u = r.choice(self.SMALL)
                ps.append((n, u))
                out.append("prepare %s%s as select x.id, %s from %s x where %s order by x.id limit 3" % (
                    n, r.choice(["", "(%s)" % self.c.sqlname[u]]), self.expr(r.choice(self.SMALL), 1, x + [("$1", u)]), t,
                    self.expr("bool", 1, x + [("$1", u)])))
            elif k == 12 and ps:
                n, u = r.choice(ps)
                out.append(r.choice(["execute %s(%s)" % (n, self.expr(u, 1)), "execute %s(%s)" % (n, self.literal(u)),
                                     "explain (costs off) execute %s(%s)" % (n, self.literal(u)), "deallocate " + n,
                                     "create temp table %s_t on commit drop as execute %s(%s)" % (n, n, self.literal(u))]))
            else:
                g, vs = r.choice([("datestyle", ["iso, dmy", "german", "sql, mdy", "postgres", "bad"]),
                                  ("intervalstyle", ["iso_8601", "sql_standard", "postgres_verbose"]),
                                  ("extra_float_digits", ["0", "-5", "3", "4"]), ("bytea_output", ["escape", "hex"]),
                                  ("work_mem", ["64kB", "1MB", "7", "1.5MB", "x"]), ("search_path", ["pg_catalog", "\"$user\", public"]),
                                  ("timezone", ["UTC", "Europe/Paris", "-3", "+05:30", "Nowhere/Land"]),
                                  ("enable_seqscan", ["off", "on", "of", "2"]), ("transaction_read_only", ["on", "off"]),
                                  ("a.b", ["1", ""]), ("default_statistics_target", ["0", "10001", "50"])])
                out.append(r.choice(["set local %s = %s" % (g, quote(r.choice(vs))), "set %s to %s" % (g, quote(r.choice(vs))),
                                     "show %s" % g, "reset %s" % g, "select current_setting(%s, true)" % quote(g),
                                     "select set_config(%s, %s, true)" % (quote(g), quote(r.choice(vs))),
                                     "select name, setting, unit, source, boot_val, reset_val from pg_settings where name = %s" % quote(g)]))
        out.append("select name, statement, is_holdable, is_binary, is_scrollable from pg_cursors order by name")
        out.append("select name, statement, parameter_types, from_sql from pg_prepared_statements order by name")
        out.append("rollback%s" % r.choice(["", " and chain;\nrollback"]))
        out.append("\\unset ON_ERROR_ROLLBACK\ndeallocate all")
        out += ["close all", "discard temp", "reset all"]
        return ";\n".join(out) + ";\n" + HEAD.split("\n", 1)[1].rstrip(";\n")

    def nest(self, depth):
        """A query with named output columns, as (text, [(name, type)])."""
        r = self.r
        if depth <= 0 or r.random() < 0.2:
            t = r.choice(list(TABLES))
            src, cols = "%s x" % t, self.cols_of(t, "x")
        else:
            q, inner = self.nest(depth - 1)
            names = ["q%d" % i for i in range(len(inner))] if r.random() < 0.6 else [n for n, _ in inner]
            alias = "(%s)" % ", ".join(names) if names != [n for n, _ in inner] else ""
            src, cols = "(%s) x%s" % (q, alias), [("x." + n, ty) for n, (_, ty) in zip(names, inner)]
            if r.random() < 0.35:
                q2, in2 = self.nest(depth - 1)
                a, b = r.choice(cols), r.choice(in2)
                if a[1] == b[1] and a[1] not in ("point", "json", "xml"):
                    src += " %s (%s) y on %s = y.%s" % (r.choice(["join", "left join", "right join"]), q2, a[0], b[0])
                    cols = cols + [("y." + n, ty) for n, ty in in2]
        outs = [("a%d" % i, r.choice(self.SMALL[:-2])) for i in range(r.randrange(1, 4))]
        ex = []
        for n, ty in outs:
            same = [c for c, u in cols if u == ty]
            ex.append(r.choice(same) if same and r.random() < 0.6 else self.expr(ty, r.randrange(0, 2), cols))
        lst = ", ".join("%s as %s" % (e, n) for e, (n, _) in zip(ex, outs))
        where = " where " + self.expr("bool", r.randrange(0, 2), cols) if r.random() < 0.5 else ""
        k = r.random()
        by = " order by " + ", ".join(str(i + 1) + r.choice(["", " desc", " nulls first"]) for i in range(len(outs)))
        if k < 0.25:
            q = "select %s from %s%s%s limit %s%s" % (lst, src, where, by, r.choice(["3", "0", "10", "all", "null"]),
                                                    r.choice(["", " offset 1"]))
        elif k < 0.35:
            q = "select distinct on (1) %s from %s%s%s" % (lst, src, where, by)
        elif k < 0.45:
            q = "select distinct %s from %s%s" % (lst, src, where)
        elif k < 0.6:
            q = "select %s from %s%s %s select %s from %s%s" % (lst, src, where, r.choice(
                ["union", "union all", "except", "intersect", "intersect all"]), lst, src, " where " + self.expr("bool", 1, cols))
        elif k < 0.7:
            q = "select %s from %s%s offset 0" % (lst, src, where)
        elif k < 0.8:
            nm = r.choice(["w", "w2"])
            q = "with %s as %s(select %s from %s%s) select * from %s" % (nm, r.choice(["", "materialized ", "not materialized "]),
                                                                        lst, src, where, nm)
        else:
            q = "select %s from %s%s" % (lst, src, where)
        return q, outs

    def nest_query(self):
        """Nested derived tables with column aliases, plain, planned (EXPLAIN VERBOSE) and as a view."""
        r = self.r
        q, outs = self.nest(r.randrange(1, 4))
        names = ["o%d" % i for i in range(len(outs))]
        full = "select * from (%s) s(%s) order by %s" % (q, ", ".join(names), ", ".join(names))
        rows = "select count(*), md5(string_agg(s::text, ';' order by s::text)) from (%s) s" % q
        out = [r.choice([full, full, rows, "select %s from (%s) s(%s)" % (names[-1], q, ", ".join(names))])]
        if r.random() < 0.5:
            out.append("explain (costs off, verbose) " + full)
        if r.random() < 0.5:
            out += ["\\set ON_ERROR_ROLLBACK on\nbegin", "create view fz_n(%s) as %s" % (", ".join(names), q),
                    "select pg_get_viewdef('fz_n'), pg_get_viewdef('fz_n', true), pg_get_viewdef('fz_n', 40)",
                    "select attname, atttypid::regtype, atttypmod, attcollation from pg_attribute where attrelid = 'fz_n'::regclass"
                    " order by attnum", "select %s from fz_n where %s order by 1" % (names[0], self.expr(
                        "bool", 1, [(n, ty) for n, (_, ty) in zip(names, outs)])),
                    "rollback;\n\\unset ON_ERROR_ROLLBACK\nselect 1"]
        return ";\n".join(out)

    def type_query(self):
        """Enums, domains, composite and range types: made, altered, dropped, used."""
        r = self.r
        a, b, d = r.choice(self.SMALL), r.choice(self.SMALL), r.choice(self.SMALL)
        nm = self.c.sqlname
        out = ["\\set ON_ERROR_ROLLBACK on\nbegin", "create type fz_e as enum ('a', 'b', 'c d', '日')",
               "create domain fz_d as %s%s%s" % (nm[d], r.choice(["", " not null", " default " + self.expr(d, 1)]), r.choice(
                   ["", " check (%s)" % self.expr("bool", 1, [("value", d)]), " constraint k check (value is distinct from %s)" % self.literal(d)])),
               "create type fz_k as (x %s, y %s, e fz_e)" % (nm[a], nm[b]),
               "create table fz_u (id int, e fz_e, d fz_d, k fz_k, ks fz_k[], es fz_e[])",
               "insert into fz_u values (1, 'a', %s, row(%s, %s, 'b'), null, '{a,\"c d\"}')" % (self.expr(d, 1), self.expr(a, 1), self.expr(b, 1)),
               "insert into fz_u (id, k, ks) values (2, row(%s, null, null), array[row(%s, %s, 'c d')::fz_k, null])" % (
                   self.literal(a), self.literal(a), self.literal(b))]
        kc = [("(k).x", a), ("(k).y", b), ("d", d), ("id", "int4"), ("(ks[1]).x", a)]
        for _ in range(r.randrange(4, 10)):
            out.append(r.choice([
                lambda: "alter type fz_e add value %s%s" % (quote(r.choice(["a", "z", "b2"])), r.choice(["", " before 'b'", " after 'c d'", " after 'q'"])),
                lambda: "alter type fz_e rename value %s to %s" % (quote(r.choice(["a", "b", "nope"])), quote(r.choice(["b", "aa"]))),
                lambda: "alter type fz_k %s" % r.choice(["add attribute z int", "drop attribute y", "rename attribute x to xx",
                                                       "alter attribute x type text", "add attribute z int cascade", "rename to fz_k2"]),
                lambda: "alter domain fz_d %s" % r.choice(
                    ["set not null", "drop not null", "drop default", "set default " + self.expr(d, 1), "drop constraint k", "drop constraint if exists zz",
                     "add constraint k2 check (%s)" % self.expr("bool", 1, [("value", d)]),
                     "add constraint k3 check (%s) not valid" % self.expr("bool", 1, [("value", d)]), "validate constraint k3",
                     "rename constraint k to kk"]),
                lambda: "update fz_u set k.x = %s, e = %s where %s returning *" % (self.expr(a, 1, kc), quote(r.choice(["a", "b", "x", "日"])),
                                                                                self.expr("bool", 1, kc)),
                lambda: "update fz_u set ks[%s].y = %s returning id, ks" % (r.choice(["1", "2", "4", "0", "1:2"]), self.literal(b)),
                lambda: "update fz_u set d = %s returning d, pg_typeof(d)" % self.expr(d, 1, kc),
                lambda: "select %s, (k).*, k is null, k = ks[1], k < ks[1] from fz_u order by id" % self.expr(r.choice(self.SMALL), 1, kc),
                lambda: "select enum_range(null::fz_e), enum_first(e), enum_range(e, null), e < 'b', e::text from fz_u order by id",
                lambda: "select %s::fz_d, %s::text::fz_d" % (self.expr(d, 1), self.literal(d)),
                lambda: "select %s::fz_e, %s::fz_k" % (quote(r.choice(["a", "A", "", "c d"])), quote(r.choice(["(,,)", "(1,2)", "(1,2,b)", '("a b",,"c d")', "x"]))),
                lambda: "select to_jsonb(u), row_to_json(k), u::text from fz_u u order by id",
                lambda: "select * from jsonb_populate_record(null::fz_k, to_jsonb(row(1, 2, 'b'))), jsonb_populate_record((select k from fz_u where id = 1), '{\"x\": null}')",
                lambda: "drop %s fz_%s%s" % (r.choice(["type", "domain", "type if exists"]), r.choice("edk"), r.choice(["", " cascade", " restrict"])),
                lambda: "create type fz_r as range (subtype = %s%s)" % (nm[r.choice(["int4", "text", "float8", "date", "numeric", "bool"])],
                                                                       r.choice(["", ", multirange_type_name = fz_mr", ", collation = \"C\""])),
                lambda: "select fz_r(%s, %s, '[]'), fz_r(null, null) * fz_r(null, %s)" % ((self.literal(a),) * 3),
            ])())
        out += ["select * from fz_u order by id", "\\d fz_u", "select typname, typtype, typlen, typnotnull,"
                " typbasetype::regtype, typtypmod, typdefault, typcollation::regcollation, typcategory, typarray::regtype"
                " from pg_type where typname like any('{fz\\\\_%,\\\\_fz\\\\_%}')"
                " and typname !~ '^_?fz_[abc]$' order by 1",
                "select enumlabel, enumsortorder from pg_enum e join pg_type t on t.oid = enumtypid where typname = 'fz_e' order by 2",
                "select pg_get_constraintdef(oid), convalidated from pg_constraint where contypid <> 0 and conname like any('{k%,fz%}') order by 1",
                "rollback;\n\\unset ON_ERROR_ROLLBACK\nselect 1"]
        return ";\n".join(out)

    def cols_of(self, t, alias):
        return [("%s.%s" % (alias, c.split()[0]), c.split()[1]) for c in TABLES[t]]

    def query(self, depth=1):
        r = self.r
        a, b = r.choice(list(TABLES)), r.choice(list(TABLES))
        cols = self.cols_of(a, "x")
        frm = "%s x" % a
        k = r.random()
        if k < 0.6:
            jt = r.choice(["join", "left join", "right join", "full join", "join"])
            cols += self.cols_of(b, "y")
            on = "x.%s = y.%s" % (r.choice(["i", "id"]), r.choice(["i", "id"]))
            if r.random() < 0.3 and jt != "full join":
                on += " and " + self.expr("bool", 1, cols)
            frm += " %s %s y on %s" % (jt, b, on)
        elif k < 0.7:
            cols += self.cols_of(b, "y")
            frm += " cross join lateral (select * from %s z where z.i = x.i order by z.id limit 2) y" % b
        where = ""
        if r.random() < 0.6:
            where = " where " + self.expr("bool", 2, cols)
        if depth > 0 and r.random() < 0.2:
            where += (" and " if where else " where ") + "%s %s (select i from %s z where %s)" % (
                "x.i", r.choice(["in", "not in"]), b, self.expr("bool", 1, self.cols_of(b, "z")))
        if depth > 0 and r.random() < 0.15:
            where += (" and " if where else " where ") + "%s (select 1 from %s z where z.i = x.i)" % (
                r.choice(["exists", "not exists"]), b)
        form = r.random()
        types = ["int4", "text", "numeric", "date", "bool", "float8", "int8", "interval", "timestamp"]
        if form < 0.3:
            keys = [self.expr(r.choice(types), r.randrange(0, 2), cols) for _ in range(r.randrange(1, 3))]
            outs = list(keys)
            for _ in range(r.randrange(1, 4)):
                outs.append(self.agg(cols))
            g = ", ".join(str(i + 1) for i in range(len(keys)))
            how = r.random()
            if how < 0.15:
                g = "rollup(%s)" % g
            elif how < 0.25:
                g = "cube(%s)" % g
            having = " having %s" % r.choice(["count(*) > 1", "min(x.i) < 5", "count(distinct x.i) = 1"]) \
                if r.random() < 0.3 else ""
            q = "select %s from %s%s group by %s%s" % (", ".join(outs), frm, where, g, having)
        elif form < 0.45:
            w = r.choice(["order by x.id", "partition by x.i order by x.id", "partition by x.i",
                          "order by x.i, x.id rows between 1 preceding and 1 following",
                          "order by x.i range between 2 preceding and current row",
                          "order by x.i groups between 1 preceding and unbounded following exclude ties"])
            fs = [r.choice(["row_number()", "rank()", "dense_rank()", "percent_rank()", "cume_dist()", "ntile(3)",
                            "lag(x.i)", "lead(x.id, 2)", "first_value(x.i)", "last_value(x.id)", "nth_value(x.i, 2)",
                            "sum(x.i)", "count(*)", "avg(x.i)", "max(x.i)"]) for _ in range(2)]
            q = "select x.id, %s from %s%s" % (", ".join("%s over (%s)" % (f, w) for f in fs), frm, where)
        else:
            outs = [self.expr(r.choice(types), r.randrange(0, 3), cols) for _ in range(r.randrange(1, 4))]
            q = "select %s%s from %s%s" % (r.choice(["", "", "", "distinct "]), ", ".join(outs), frm, where)
        if depth > 0 and r.random() < 0.12:
            q = "select %s from %s x%s %s select %s from %s y" % (
                "x.i, x.id", a, "", r.choice(["union", "union all", "intersect", "except", "except all"]), "y.id, y.i", b)
        if r.random() < 0.25:
            q = "with w as %s(%s) select * from w" % (r.choice(["", "materialized "]), q)
        elif r.random() < 0.3:
            q += " order by 1"
        if r.random() < 0.2:
            q = "select count(*) from (%s) s" % self.named(q)
        return q

    # COPY: tables, queries and generated input through the text, CSV, binary and JSON formats

    COPY_COLS = [("a", "int4"), ("b", "text"), ("c", "date"), ("d", "numeric(8,2)"), ("e", "bool"),
                 ("f", "text not null default 'dflt'"), ("g", "int4[]"), ("h", "float8"), ("i", "varchar(5)")]
    COPY_GOOD = {"int4": ["1", "-7", "42", "2147483647", " 5 "], "date": ["2024-02-29", "infinity", "1 jan 2001"],
                 "text": ["abc", "a b", "\u00e9t\u00e9", "", "x" * 40, "tab\\tx", "\\x41\\102", "a\\", "\\\\", 'q"q', "''"],
                 "numeric": ["1.5", "-3.14159", "999999.99", "NaN", "1e3"], "bool": ["t", "false", "on", "0"],
                 "int4[]": ["{1,2}", "{}", "{NULL,3}"], "float8": ["1.25", "-inf", "1e-7"],
                 "varchar": ["ab", "vwxyz", "abc  "]}
    COPY_BAD = ["zz", "99999999999", "1234567.891", "{1,", "2024-13-40", "toolong", "\\.", "\\N", "\\D", "DD", "NULL",
                '"', "1\\"]

    def copy_options(self, fmt, frm, cols):
        """Options that mostly go together; now and then one that does not."""
        r = self.r
        o = []
        if fmt != "text" or r.random() < 0.1:
            o.append("format " + fmt)
        odd = r.random() < 0.05
        if fmt in ("text", "csv") or odd:
            if r.random() < 0.3:
                o.append("delimiter " + r.choice(["','", "'|'", "';'", "' '", "e'\\t'", "'x'", "'ab'", "'\\'", "'.'"]))
            if r.random() < 0.3:
                o.append("null " + r.choice(["'NULL'", "''", "'\\N'", "'x'", "'-'", "e'a\\nb'"]))
            if r.random() < 0.25:
                o.append("header " + r.choice(["true", "false", "match", "1", "2", "0", "on", "maybe", "-1"]))
            if frm and r.random() < 0.2:
                o.append("default " + r.choice(["'\\D'", "'DD'", "'NULL'", "e'\\r'"]))
            if r.random() < 0.08:
                o.append("encoding " + r.choice(["'latin1'", "'utf8'", "'sql_ascii'", "'nope'", "'win1252'", "'sjis'"]))
        if fmt == "csv" or odd:
            if r.random() < 0.3:
                o.append("quote " + r.choice(["'\"'", "''''", "'~'", "'ab'", "','"]))
            if r.random() < 0.25:
                o.append("escape " + r.choice(["'\"'", "'\\'", "'~'", "''"]))
            if r.random() < 0.3:
                some = ", ".join(c for c, _ in r.sample(cols, r.randrange(1, min(4, len(cols) + 1))))
                k = r.choice(["*", "*", "(%s)" % some, "(%s)" % some, "(nocol)", "(a, a)", "()"])
                o.append(r.choice(["force_not_null ", "force_null "] if frm else ["force_quote "]) + k)
        if fmt == "json" and r.random() < 0.4:
            o.append("force_array" + r.choice(["", " true", " false", " 3"]))
        if frm:
            if r.random() < 0.45:
                o.append("on_error " + r.choice(["ignore", "ignore", "set_null", "stop", "nope"]))
            if r.random() < 0.25:
                o.append("log_verbosity " + r.choice(["verbose", "default", "silent", "loud"]))
            if r.random() < 0.2:
                o.append("reject_limit " + r.choice(["1", "2", "5", "0", "-3", "'x'"]))
            if r.random() < 0.05:
                o.append("freeze")
        if r.random() < 0.02:
            o.append(r.choice(["format text", "nosuch", "format 'x'", "force_quote *", "freeze off"]))
        r.shuffle(o)
        return " with (%s)" % ", ".join(o) if o else ""

    def copy_field(self, ty, delim, null):
        r = self.r
        if r.random() < 0.12:
            return null
        base = ty.split("(")[0].split()[0]
        return r.choice(self.COPY_GOOD[base]) if r.random() < 0.88 else r.choice(self.COPY_BAD + [delim])

    def copy_input(self, cols, fmt, delim, null, header):
        r = self.r
        lines = []
        if header:
            names = [c for c, _ in cols]
            if r.random() < 0.15:
                names[r.randrange(len(names))] = r.choice(["zz", "", null, "A"])
            lines.append(delim.join(names))
        for _ in range(r.randrange(0, 7)):
            fs = [self.copy_field(t, delim, null) for _, t in cols]
            if fmt == "csv":
                fs = ['"%s"' % f.replace('"', '""') if r.random() < 0.3 or delim in f or '"' in f and r.random() < 0.9
                      else f for f in fs]
                if r.random() < 0.05:
                    fs[0] = '"two\nlines"'
            if r.random() < 0.05:
                fs = fs[:-1] if r.random() < 0.5 else fs + ["extra"]
            lines.append(delim.join(fs))
        eol = "\r\n" if r.random() < 0.08 else "\n"
        text = eol.join(lines)
        if text and r.random() > 0.05:
            text += eol
        # (psql ends the data at the first line that is \.)
        text = "".join(l for l in text.splitlines(True) if l.strip("\r\n") != "\\.")
        return text + "\n" if text and not text.endswith("\n") else text

    def copy_query(self):
        r = self.r
        form = r.random()
        fmt = r.choice(["text", "text", "csv", "csv", "csv", "json", "binary"])
        if form < 0.35:
            # out
            fmt = "csv" if fmt == "binary" else fmt
            t = r.choice(["fz_a", "fz_b", "fz_c"])
            cols = [tuple(c.split()) for c in TABLES[t]]
            if r.random() < 0.4:
                pick = r.sample(cols, r.randrange(1, len(cols) + 1))
                names = [c for c, _ in pick]
                if r.random() < 0.05:
                    names.append(r.choice(["nocol", names[0], "ctid"]))
                src = "%s (%s)" % (t, ", ".join(names))
            elif r.random() < 0.5:
                pick, src = cols, t
            else:
                pick, src = cols, "(select * from %s order by id limit %d)" % (t, r.randrange(0, 12))
                if r.random() < 0.3:
                    pick, src = [("id", "int4")], "(%s)" % self.query()
            return "copy %s to stdout%s" % (src, self.copy_options(fmt, False, pick))
        cols = r.sample(self.COPY_COLS, r.randrange(1, 7))
        mk = "drop table if exists fz_cp;\ncreate table fz_cp (%s)" % ", ".join("%s %s" % c for c in cols)
        names = [c for c, _ in cols]
        show = "select * from fz_cp order by ctid"
        if form < 0.45 and self.filedir:
            # through a file, there and back
            f = quote(self.filedir + "/fz_copy.dat")
            t = r.choice(["fz_a", "fz_b", "fz_c"])
            fmt = r.choice(["binary", "binary", "csv", "text"])
            return ("copy (select * from %s order by id) to %s with (format %s);\n"
                    "select md5(pg_read_binary_file(%s));\ncreate temp table fz_ct (like %s);\n"
                    "copy fz_ct from %s with (format %s);\nselect * from fz_ct order by id;\ndrop table fz_ct" % (
                        t, f, fmt, f, t, f, fmt))
        if fmt in ("binary", "json") and r.random() < 0.8:
            fmt = "csv"
        o = self.copy_options(fmt, True, cols)
        delim = re.search(r"delimiter '(.)'", o)
        delim = delim.group(1) if delim else "," if fmt == "csv" and "delimiter" not in o else "\t"
        null = re.search(r"null '([^']*)'", o)
        null = null.group(1) if null else "" if fmt == "csv" else "\\N"
        head = re.search(r"header (true|match|1|on)", o) is not None
        where = " where " + r.choice(["true", names[0] + " is not null", "random() < 2", "nocol > 1",
                                      "tableoid > 0::oid", "exists (select 1)"]) if r.random() < 0.12 else ""
        given = " (%s)" % ", ".join(names) if r.random() < 0.6 else ""
        if given and len(cols) > 1 and r.random() < 0.2:
            cols = cols[:-1]
            given = " (%s)" % ", ".join(c for c, _ in cols)
        pre = ""
        if r.random() < 0.12:
            pre = (";\ncreate function pg_temp.fz_cpf() returns trigger language plpgsql as $$ begin "
                   "raise notice '%', new; return case when random() < 2 then new end; end $$;\n"
                   "create trigger t before insert on fz_cp for each row execute function pg_temp.fz_cpf()")
        elif r.random() < 0.15:
            pre = ";\ncreate unique index on fz_cp (%s)" % names[0]
        elif r.random() < 0.1:
            pre = ";\nalter table fz_cp add check (%s is not null)" % names[0]
        if r.random() < 0.04:
            pre += ";\nbegin;\ntruncate fz_cp"
            show += ";\ncommit"
        return "%s%s;\ncopy fz_cp%s from stdin%s%s;\n%s\\.\n%s" % (
            mk, pre, given, o, where, self.copy_input(cols, fmt, delim, null, head), show)

    def named(self, q):
        return q

    def agg(self, cols):
        r = self.r
        if r.random() < 0.2:
            return "count(%s)" % r.choice(["*", "distinct x.i"])
        ty = r.choice(list(self.c.aggs))
        name, args = r.choice(self.c.aggs[ty])
        if not args:
            return "count(*)"
        a = ", ".join(self.expr(t, r.randrange(0, 2), cols) for t in args)
        order = " order by x.id" if name in ("array_agg", "string_agg", "json_agg", "jsonb_agg") or r.random() < 0.1 else ""
        flt = " filter (where %s)" % self.expr("bool", 1, cols) if r.random() < 0.15 else ""
        return "%s(%s%s)%s" % (self.call(name), a, order, flt)


HEAD = "\\set VERBOSITY verbose\nset statement_timeout = '20s';\nset timezone = 'America/Los_Angeles';\n"


def query_id_query(g, n):
    """EXPLAIN of a query of another kind, for its query identifier alone (`only_ids`)."""
    make = [g.query, g.expr_query, g.srf_query, g.json_query, g.poly_query, g.nest_query][n % 6]
    return "set compute_query_id = on;\nexplain (verbose, costs off) " + make().lstrip()


def only_ids(s):
    return "".join(l + "\n" for l in s.splitlines() if "Query Identifier:" in l or "ERROR:" in l)


def sections(out):
    parts = re.split(r"^#q (\d+)\n", out, flags=re.M)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


OIDS = re.compile(r"satisfies_hash_partition\('\d+'")


def clean(s):
    s = re.sub(r"^psql:FILE:\d+: ", "", s, flags=re.M)
    s = OIDS.sub("satisfies_hash_partition('OID'", s)
    return s


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("refhost"), p.add_argument("refport"), p.add_argument("host"), p.add_argument("port")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--queries", type=int, default=1000)
    p.add_argument("--batch", type=int, default=100)
    p.add_argument("--db", default="postgres")
    p.add_argument("--kind", default="expr,query,input,dml,srf,json,poly,ddl,pl,fn,trig,part,sess,nest,type,qid,copy")
    p.add_argument("--filedir", help="a directory both servers may write to, for COPY through files")
    p.add_argument("--out")
    p.add_argument("--no-ordered-sets", action="store_true", help="no ordered-set aggregates")
    p.add_argument("--print", action="store_true", dest="show")
    a = p.parse_args()
    ref, our = Run(a.refhost, a.refport, a.db), Run(a.host, a.port, a.db)
    cat = Catalog(ref)
    kinds = a.kind.split(",")
    if set(kinds) & {"query", "dml", "srf", "json", "poly", "pl", "fn", "trig", "part", "sess", "nest", "qid", "copy"}:
        for s in (ref, our):
            t = s.out(table_script())
            if "ERROR" in t:
                sys.exit("the fuzz tables cannot be made:\n" + t[-2000:])
    qs = []
    for n in range(a.queries):
        g = Gen(cat, random.Random("%d/%d" % (a.seed, n)), not a.no_ordered_sets)
        g.filedir = a.filedir
        k = kinds[n % len(kinds)]
        qs.append({"expr": g.expr_query, "query": g.query, "input": g.input_query, "dml": g.dml_query,
                   "srf": g.srf_query, "json": g.json_query, "poly": g.poly_query, "ddl": g.ddl_query,
                   "pl": g.pl_query, "fn": g.fn_query, "trig": g.trig_query, "part": g.part_query,
                   "sess": g.sess_query, "nest": g.nest_query, "type": g.type_query, "copy": g.copy_query,
                   "qid": lambda: query_id_query(g, n // len(kinds))}[k]())
    if a.show:
        for n, q in enumerate(qs):
            print("%d: %s;" % (n, q))
        return 0
    f = open(a.out, "w") if a.out else sys.stdout
    diffs = order = errors = 0
    for lo in range(0, len(qs), a.batch):
        text = HEAD + "".join("\\echo '#q %d'\n%s;\n" % (n, qs[n]) for n in range(lo, min(lo + a.batch, len(qs))))
        x, y = sections(clean(ref.out(text))), sections(clean(our.out(text)))
        gone = [n for n in y if "server closed the connection" in y[n] or "connection to server was lost" in y[n]]
        if gone or not y:
            n = max(gone) if gone else lo
            f.write("== %d/%d THE SERVER WENT AWAY\n%s;\n%s" % (a.seed, n, qs[n], y.get(n, "")))
            return 2
        for n in range(lo, min(lo + a.batch, len(qs))):
            u, v = x.get(n, "(no answer)\n"), y.get(n, "(no answer)\n")
            errors += "ERROR:" in u
            if qs[n].startswith("set compute_query_id"):
                u, v = only_ids(u), only_ids(v)
            if u == v:
                continue
            if sorted(u.splitlines()) == sorted(v.splitlines()):
                order += 1
                f.write("== %d/%d ORDER\n%s;\n" % (a.seed, n, qs[n]))
                continue
            diffs += 1
            f.write("== %d/%d\n%s;\n-- reference\n%s-- ours\n%s" % (a.seed, n, qs[n], cut(u, v), cut(v, u)))
        f.flush()
    f.write("%d queries, %d with an error on the reference, %d differ, %d differ in row order only\n" % (
        len(qs), errors, diffs, order))
    return 1 if diffs else 0


def cut(s, other):
    """The lines of `s` that `other` does not have, at most 12."""
    o = set(other.splitlines())
    ls = [l for l in s.splitlines() if l not in o]
    return "".join(l[:300] + "\n" for l in ls[:12])


if __name__ == "__main__":
    sys.exit(main())
