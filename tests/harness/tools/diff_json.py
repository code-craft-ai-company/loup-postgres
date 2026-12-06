#!/usr/bin/env python3
"""Differential corpus for json and jsonb (roadmap E09.15): statements run through a server, results compared
with the reference PostgreSQL 19.0 server's, byte for byte (row values, or the error's SQLSTATE, message, DETAIL,
HINT, CONTEXT, file:line and routine).

  diff_json.py extract                      tests/unit/json/data/corpus.sql from the regression tests' json.sql,
                                            jsonb.sql and json_encoding.sql plus tests/unit/json/data/extra.sql
  diff_json.py capture --port 55230         run the corpus on the reference: tests/unit/json/data/expected.txt
                                            (statements that need a table or type of the
                                            regression tests are dropped: 42P01, 42704)
  diff_json.py check --port 54391 [--verbose] [--show N]
                                            run the expected file's statements on a server and compare

Corpus: SQL statements ending with ';' at the end of a line (one session, in order: SET / RESET / BEGIN / COMMIT
are kept). jsonpath (out of scope of E09.15) and psql meta-commands are left out. Expected file: per statement a
line "### <statement>" (backslash, tab and newline escaped as \\\\, \\t, \\n), then the response:
"T <name>:<type oid>,...", "R <value>\\t..." (NULL as \\N), "C <tag>", or
"E <sqlstate>\\t<message>\\t<detail>\\t<hint>\\t<context>\\t<file>:<line>\\t<routine>".
tools/json/check.sh starts the native server and runs `check`.
"""
import argparse
import os
import socket
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA = os.path.join(ROOT, "tests", "unit", "json", "data")
REGRESS = os.path.join(ROOT, "tests", "upstream", "src", "test", "regress", "sql")
SOURCES = ["json.sql", "jsonb.sql", "json_encoding.sql"]
KEEP_FIRST_WORDS = ("select", "values", "set", "reset", "begin", "commit", "rollback", "with")
OUT_OF_SCOPE = ("jsonpath", "jsonb_path_", "@?", "@@", "json_query", "json_value", "json_exists", "json_table",
                "json_serialize", "json_scalar", "is json", "json_objectagg", "json_arrayagg")


class Conn:
    """A minimal protocol-v3 client (trust authentication, simple query protocol)."""

    def __init__(self, port, user="postgres", db="postgres"):
        self.s = socket.create_connection(("127.0.0.1", port))
        params = b"user\0" + user.encode() + b"\0database\0" + db.encode() + b"\0\0"
        body = struct.pack("!i", 196608) + params
        self.s.sendall(struct.pack("!i", len(body) + 4) + body)
        self.buf = b""
        while True:
            kind, payload = self.read()
            if kind == b"E":
                raise RuntimeError("connection failed: %r" % payload)
            if kind == b"Z":
                break

    def read(self):
        while len(self.buf) < 5:
            chunk = self.s.recv(65536)
            if not chunk:
                raise ConnectionError("connection closed")
            self.buf += chunk
        kind = self.buf[:1]
        n = struct.unpack("!i", self.buf[1:5])[0]
        while len(self.buf) < 1 + n:
            chunk = self.s.recv(1 << 20)
            if not chunk:
                raise ConnectionError("connection closed")
            self.buf += chunk
        msg = self.buf[: 1 + n]
        self.buf = self.buf[1 + n:]
        return kind, msg

    def query(self, sql):
        body = sql.encode() + b"\0"
        self.s.sendall(b"Q" + struct.pack("!i", len(body) + 4) + body)
        out = []
        while True:
            kind, msg = self.read()
            if kind == b"Z":
                return out
            out.append((kind, msg))


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")


def unesc(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            n = s[i + 1]
            out.append({"t": "\t", "n": "\n", "\\": "\\"}.get(n, "\\" + n))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def fields(msg):
    d = {}
    body = msg[5:]
    i = 0
    while i < len(body) and body[i] != 0:
        code = chr(body[i])
        j = body.index(b"\0", i + 1)
        d[code] = body[i + 1:j].decode("utf-8", "replace")
        i = j + 1
    return d


def response_lines(resp):
    """The comparable lines of one statement's response."""
    lines = []
    for kind, msg in resp:
        if kind == b"T":
            n = struct.unpack("!h", msg[5:7])[0]
            p = 7
            cols = []
            for _ in range(n):
                j = msg.index(b"\0", p)
                name = msg[p:j].decode("utf-8", "replace")
                p = j + 1
                typ = struct.unpack("!i", msg[p + 6:p + 10])[0]
                p += 18
                cols.append("%s:%d" % (name, typ))
            lines.append("T " + ",".join(cols))
        elif kind == b"D":
            n = struct.unpack("!h", msg[5:7])[0]
            p = 7
            vals = []
            for _ in range(n):
                ln = struct.unpack("!i", msg[p:p + 4])[0]
                p += 4
                if ln < 0:
                    vals.append("\\N")
                else:
                    vals.append(esc(msg[p:p + ln].decode("utf-8", "replace")))
                    p += ln
            lines.append("R " + "\t".join(vals))
        elif kind == b"C":
            lines.append("C " + msg[5:-1].decode())
        elif kind == b"E":
            d = fields(msg)
            lines.append("E " + "\t".join([d.get("C", ""), esc(d.get("M", "")), esc(d.get("D", "")),
                                           esc(d.get("H", "")), esc(d.get("W", "")),
                                           "%s:%s" % (d.get("F", ""), d.get("L", "")), d.get("R", "")]))
    return lines


def split_statements(text):
    """Statements ending with ';' at the end of a line (outside quotes); psql meta-commands are dropped."""
    stmts = []
    cur = []
    inq = False
    for line in text.split("\n"):
        if not inq and not cur and (not line.strip() or line.lstrip().startswith("--")):
            continue
        if not inq and line.lstrip().startswith("\\"):
            continue
        if not inq and line.rstrip().endswith("\\gset"):
            cur = []
            continue
        cur.append(line)
        # track single quotes across the line ('' is a quote inside a literal)
        i = 0
        endpos = -1
        while i < len(line):
            c = line[i]
            if inq:
                if c == "'":
                    if i + 1 < len(line) and line[i + 1] == "'":
                        i += 1
                    else:
                        inq = False
            else:
                if c == "'":
                    inq = True
                elif c == "-" and line[i:i + 2] == "--":
                    break
                elif c == ";":
                    endpos = i
            i += 1
        if not inq and endpos >= 0 and line[endpos + 1:].strip()[:2] in ("", "--"):
            cur[-1] = line[:endpos + 1]
            stmts.append("\n".join(cur).strip())
            cur = []
    return stmts


def extract(args):
    stmts = []
    for name in SOURCES:
        stmts += split_statements(open(os.path.join(REGRESS, name), encoding="utf-8").read())
    extra = os.path.join(DATA, "extra.sql")
    if os.path.exists(extra):
        stmts += split_statements(open(extra, encoding="utf-8").read())
    kept = []
    for s in stmts:
        low = s.lower()
        first = low.split(None, 1)[0] if low.split() else ""
        if first not in KEEP_FIRST_WORDS:
            continue
        if any(k in low for k in OUT_OF_SCOPE):
            continue
        if first == "set" and "enable_" in low:
            continue
        kept.append(s)
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "corpus.sql"), "w", encoding="utf-8") as f:
        f.write("-- Generated by tests/harness/tools/diff_json.py extract: do not edit (add cases to extra.sql).\n")
        for s in kept:
            f.write(s + "\n")
    print("extracted %d statements" % len(kept))


def capture(args):
    stmts = split_statements(open(os.path.join(DATA, "corpus.sql"), encoding="utf-8").read())
    conn = Conn(args.port, args.user, args.db)
    kept = 0
    with open(os.path.join(DATA, "expected.txt"), "w", encoding="utf-8") as f:
        for s in stmts:
            lines = response_lines(conn.query(s))
            # objects the regression tests create (tables, composite types) are not here
            if any(l.startswith("E 42P01\t") or (l.startswith("E 42704\ttype ") and "does not exist" in l)
                   for l in lines):
                continue
            f.write("### " + esc(s) + "\n")
            for l in lines:
                f.write(l + "\n")
            kept += 1
    print("captured %d statements" % kept)


def read_expected():
    cases = []
    for line in open(os.path.join(DATA, "expected.txt"), encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("### "):
            cases.append([unesc(line[4:]), []])
        elif cases:
            cases[-1][1].append(line)
    return cases


def check(args):
    cases = read_expected()
    conn = Conn(args.port, args.user, args.db)
    same = diff = crashed = 0
    shown = 0
    for stmt, want in cases:
        try:
            got = response_lines(conn.query(stmt))
        except (ConnectionError, OSError) as e:
            crashed += 1
            print("CRASH: %s (%s)" % (stmt[:200], e))
            try:
                conn = Conn(args.port, args.user, args.db)
            except Exception:
                print("server gone; stopping")
                break
            continue
        if got == want:
            same += 1
            continue
        diff += 1
        if args.verbose or shown < args.show:
            shown += 1
            print("--- " + stmt)
            for l in want:
                if l not in got:
                    print("  want " + l[:400])
            for l in got:
                if l not in want:
                    print("  got  " + l[:400])
    total = len(cases)
    print("json corpus: %d of %d identical, %d differ, %d crashed" % (same, total, diff, crashed))
    return 0 if same == total else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["extract", "capture", "check"])
    ap.add_argument("--port", type=int, default=54391)
    ap.add_argument("--user", default=None, help="default: postgres for capture, the OS user for check")
    ap.add_argument("--db", default="postgres")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--show", type=int, default=0)
    args = ap.parse_args()
    if args.user is None:
        args.user = "postgres" if args.cmd == "capture" else os.environ.get("USER", "postgres")
    if args.cmd == "extract":
        extract(args)
        return 0
    if args.cmd == "capture":
        capture(args)
        return 0
    return check(args)


if __name__ == "__main__":
    sys.exit(main())
