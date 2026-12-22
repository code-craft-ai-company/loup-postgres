#!/usr/bin/env python3
"""
The binary formats of the types, compared between two servers over the extended query protocol.

For every value of the corpus: SELECT 'text'::type with a binary result gives the send function's bytes; those
bytes go back as a binary parameter ($1::type::text gives the receive function's value), then damaged: one byte
short, one byte long, the first and the last byte changed. The outcome of each step (bytes, text, or the error's
SQLSTATE, message and source location) must be the same on both servers.

    python3 -I tests/harness/tools/diff_binary.py --ref 55090 --port 54333 [--user postgres] [--db postgres] [-v]

Prints each difference and a count; exit status 1 when there is one.
"""
import argparse
import socket
import struct
import sys

SETUP = [
    "drop type if exists bin_comp, bin_enum cascade", "drop domain if exists bin_dom",
    "create type bin_enum as enum ('red', 'green', 'dark blue')", "create domain bin_dom as int check (value > 0)",
    "create type bin_comp as (a int, b text, c bin_enum, d numeric(6,2)[])",
    "set timezone = 'America/Los_Angeles'", "set datestyle = 'Postgres, MDY'",
]
TEARDOWN = ["drop type bin_comp, bin_enum cascade", "drop domain bin_dom"]

VALUES = {
    "bool": ["t", "f"], "int2": ["-32768", "7"], "int4": ["2147483647", "-1"], "int8": ["-9223372036854775808", "12"],
    "float4": ["1.5", "NaN", "-Infinity"], "float8": ["-0", "1e300"], "oid": ["4294967295"], "xid": ["3"],
    "text": ["", "h\u00e9llo"], "varchar(3)": ["abc"], "bpchar": ["ab "], "name": ["some_name"], '"char"': ["x"],
    "bytea": ["\\x00ff10"], "money": ["$1,234.56", "-0.01"],
    "numeric": ["0", "0.00", "-1234567.890123", "NaN", "Infinity", "-Infinity", "1e-20", "1e100", "10000", "0.0001"],
    "numeric(5,2)": ["123.45", "-0.5"],
    "date": ["2024-02-29", "infinity", "4714-11-24 BC", "-infinity"], "time": ["23:59:59.999999", "24:00:00"],
    "time(2)": ["12:34:56.789"], "timetz": ["12:00:00-07", "00:00:00+15:59"],
    "timestamp": ["2024-01-02 03:04:05.678901", "infinity", "4714-11-24 00:00 BC"],
    "timestamp(0)": ["2024-01-02 03:04:05.678901"],
    "timestamptz": ["2024-07-02 03:04:05+00", "-infinity"],
    "interval": ["1 year 2 mons -3 days 04:05:06.7", "infinity", "0"], "interval(1)": ["1.55 s"],
    "uuid": ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"], "tid": ["(4294967295,65535)", "(0,1)"],
    "json": ['{"a": [1, 2]}'], "jsonb": ['{"b": 1, "a": null}', "3"], "jsonpath": ["$.a[*] ? (@ > 1)"],
    "bit(5)": ["10110"], "varbit": ["", "1", "1011001110001"], "varbit(4)": ["101"],
    "int4[]": ["{}", "{1,NULL,3}", "[2:3][0:1]={{1,2},{3,4}}"], "text[]": ['{a,"b c",NULL}'], "numeric[]": ["{1.5,NaN}"],
    "date[]": ["{2024-01-01}"], "oidvector": ["1 2 3"], "int2vector": ["4 5"],
    "bin_enum": ["green", "dark blue"], "bin_enum[]": ["{red,green}"], "bin_dom": ["5"],
    "bin_comp": ['(1,x,red,"{1.00,2.50}")', "(,,,)"], "bin_comp[]": ['{"(1,x,red,{})",NULL}'],
    "int4range": ["[1,5)", "empty", "(,)"], "numrange": ["(1.5,2.5]"], "tstzrange": ["[2024-01-01,)"],
    "int4multirange": ["{[1,3),[5,8)}", "{}"], "inet": ["10.0.0.1/8", "::1"], "cidr": ["10.0.0.0/8"],
    "macaddr": ["08:00:2b:01:02:03"], "macaddr8": ["08:00:2b:01:02:03:04:05"],
    "point": ["(1,2)"], "box": ["(3,4),(1,2)"], "polygon": ["((0,0),(1,1),(2,0))"], "path": ["[(0,0),(1,1)]"],
    "circle": ["<(1,2),3>"], "line": ["{1,2,3}"], "lseg": ["[(1,2),(3,4)]"],
    "regclass": ["pg_class"], "regtype": ["int4"], "regproc": ["now"], "regrole": ["postgres"], "regnamespace": ["public"],
    "tsvector": ["'a':1A 'b'"], "tsquery": ["a & !b"], "pg_lsn": ["16/B374D848"], "pg_snapshot": ["10:20:10,14,15"],
}


class Conn:
    def __init__(self, port, user, db):
        self.sock = socket.create_connection(("127.0.0.1", port))
        self.buf = b""
        body = struct.pack("!i", 196608) + b"user\0" + user.encode() + b"\0database\0" + db.encode() + b"\0\0"
        self.sock.sendall(struct.pack("!i", len(body) + 4) + body)
        self.until_ready()

    def message(self):
        while True:
            if len(self.buf) >= 5:
                n = struct.unpack("!i", self.buf[1:5])[0]
                if len(self.buf) >= n + 1:
                    m = (self.buf[:1], self.buf[5:n + 1])
                    self.buf = self.buf[n + 1:]
                    return m
            d = self.sock.recv(65536)
            if not d:
                raise SystemExit("connection closed")
            self.buf += d

    def until_ready(self):
        out = []
        while True:
            k, b = self.message()
            if k == b"Z":
                return out
            out.append((k, b))

    def run(self, sql, params=(), param_types=(), result_format=0):
        def msg(kind, body):
            return kind + struct.pack("!i", len(body) + 4) + body
        parse = b"\0" + sql.encode() + b"\0" + struct.pack("!h", len(param_types)) + \
            b"".join(struct.pack("!I", t) for t in param_types)
        bind = b"\0\0" + struct.pack("!hh", 1, 1) + struct.pack("!h", len(params))
        for p in params:
            bind += struct.pack("!i", len(p)) + p
        bind += struct.pack("!hh", 1, result_format)
        self.sock.sendall(msg(b"P", parse) + msg(b"B", bind) + msg(b"E", b"\0" + struct.pack("!i", 0)) + msg(b"S", b""))
        value = None
        for k, b in self.until_ready():
            if k == b"E":
                f = {p[:1].decode(): p[1:].decode(errors="replace") for p in b.split(b"\0") if p}
                return ("error", f.get("C"), f.get("M"), f.get("F"), f.get("L"), f.get("R"), f.get("W"))
            if k == b"D":
                n = struct.unpack("!i", b[2:6])[0]
                value = None if n < 0 else b[6:6 + n]
        return ("ok", value)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", type=int, required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--user", default="postgres")
    ap.add_argument("--db", default="postgres")
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    ref, our = Conn(a.ref, a.user, a.db), Conn(a.port, a.user, a.db)
    checks = diffs = 0

    def mask(r, user_oids):
        """User types' OIDs differ between the servers."""
        if r[0] == "ok" and r[1] is not None:
            b = r[1]
            for name, o in user_oids.items():
                b = b.replace(struct.pack("!I", o), b"<" + name.encode() + b">")
            return ("ok", b)
        return r

    def both(what, sql, pref=(), pour=(), fmt=0):
        nonlocal checks, diffs
        x, y = ref.run(sql, pref, (), fmt), our.run(sql, pour, (), fmt)
        checks += 1
        if mask(x, oids[0]) != mask(y, oids[1]):
            diffs += 1
            print("%s\n  reference: %s\n  ours:      %s" % (what, x, y))
        elif a.v:
            print(what, x)
        return x, y

    oids = [{}, {}]
    for s in SETUP:
        for c in (ref, our):
            r = c.run(s)
            if r[0] != "ok":
                print("setup", s, r)
    for i, c in enumerate((ref, our)):
        for t in ("bin_enum", "bin_comp", "bin_dom"):
            r = c.run("select '%s'::regtype::oid::text" % t)
            if r[0] == "ok":
                oids[i][t] = int(r[1])
    for typ, values in VALUES.items():
        for v in values:
            lit = v.replace("'", "''")
            x, y = both("send %s %r" % (typ, v), "select '%s'::%s" % (lit, typ), fmt=1)
            if x[0] != "ok" or y[0] != "ok":
                continue
            back = "select $1::%s::text" % typ
            both("recv %s %r" % (typ, v), back, [x[1]], [y[1]])
            for name, f in (("short", lambda b: b[:-1]), ("long", lambda b: b + b"\1"),
                            ("first", lambda b: bytes([b[0] ^ 0x55]) + b[1:] if b else b),
                            ("last", lambda b: b[:-1] + bytes([b[-1] ^ 0x55]) if b else b)):
                both("recv %s %r %s" % (typ, v, name), back, [f(x[1])], [f(y[1])])
    for c in (ref, our):
        for s in TEARDOWN:
            c.run(s)
    print("%d checks, %d differences" % (checks, diffs))
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
