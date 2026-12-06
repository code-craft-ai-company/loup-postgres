#!/usr/bin/env python3
"""
Message-level differential check of the simple query protocol, without a native server build.

Each line of a cases file (blank lines and '#' comments skipped) is sent as one Query message on a fresh
connection, as `psql -c` does. The reference side talks to a running PostgreSQL 19.0 server over TCP; the Loup
side runs tests/harness/tools/session_check.lpscr, which feeds the same lines to a BackendSession
(source/backend/tcop/simple_query.loup) under the interpreter. Both write one dump; this script diffs them.

    python3 -I tests/harness/tools/diff_session.py ref  --port 55172 CASES OUT     # dump the reference
    LOUPPATH=source loup run tests/harness/tools/session_check.lpscr -- CASES OUT  # dump Loup
    python3 -I tests/harness/tools/diff_session.py diff REF_OUT LOUP_OUT           # compare (exit 1 on a diff)

Dump format, per case: "### <line>", then one line per backend message after the startup's ReadyForQuery:
"N|E <field>=<value> ..." for notices and errors, "T <hex>", "D <hex>", "C <tag>", "I", "S <name>=<value>",
"Z <status>".
"""
import argparse
import difflib
import socket
import struct
import sys


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("server closed the connection")
        buf += chunk
    return buf


def read_message(sock):
    kind = recv_exact(sock, 1)
    (length,) = struct.unpack("!i", recv_exact(sock, 4))
    return kind.decode(), recv_exact(sock, length - 4)


def describe(kind, body):
    if kind in "EN":
        fields = [f for f in body.split(b"\0") if f]
        return kind + " " + " ".join("{}={}".format(chr(f[0]), f[1:].decode("utf-8", "replace")) for f in fields)
    if kind in "TD":
        return kind + " " + body.hex()
    if kind == "C":
        return "C " + body.rstrip(b"\0").decode()
    if kind == "I":
        return "I"
    if kind == "S":
        name, value = body.split(b"\0")[:2]
        return "S {}={}".format(name.decode(), value.decode())
    if kind == "Z":
        return "Z " + body.decode()
    return kind + " " + body.hex()


def run_case(host, port, user, db, query):
    sock = socket.create_connection((host, port))
    try:
        params = b"user\0" + user.encode() + b"\0database\0" + db.encode() + b"\0client_encoding\0UTF8\0\0"
        sock.sendall(struct.pack("!ii", 8 + len(params), 196608) + params)
        while True:
            kind, body = read_message(sock)
            if kind == "E":
                return [describe(kind, body)]
            if kind == "Z":
                break
        q = query.encode() + b"\0"
        sock.sendall(b"Q" + struct.pack("!i", 4 + len(q)) + q)
        out = []
        while True:
            kind, body = read_message(sock)
            out.append(describe(kind, body))
            if kind == "Z":
                break
        sock.sendall(b"X\0\0\0\4")
        return out
    finally:
        sock.close()


def read_cases(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line == "" or line.startswith("#"):
                continue
            yield line


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("ref")
    r.add_argument("--host", default="127.0.0.1")
    r.add_argument("--port", type=int, required=True)
    r.add_argument("--user", default=None)
    r.add_argument("--db", default="postgres")
    r.add_argument("cases")
    r.add_argument("out")
    d = sub.add_parser("diff")
    d.add_argument("ref")
    d.add_argument("loup")
    d.add_argument("--summary", action="store_true", help="per-case verdicts instead of a unified diff")
    args = ap.parse_args()
    if args.cmd == "ref":
        import getpass
        user = args.user or getpass.getuser()
        with open(args.out, "w", encoding="utf-8") as out:
            for q in read_cases(args.cases):
                out.write("### " + q + "\n")
                for line in run_case(args.host, args.port, user, args.db, q):
                    out.write(line + "\n")
        return 0
    ref = open(args.ref, encoding="utf-8").read().split("\n")
    loup = open(args.loup, encoding="utf-8").read().split("\n")
    if args.summary:
        def cases(lines):
            res, cur = {}, None
            order = []
            for l in lines:
                if l.startswith("### "):
                    cur = l[4:]
                    order.append(cur)
                    res[cur] = []
                elif cur is not None and l:
                    res[cur].append(l)
            return order, res
        order, rc = cases(ref)
        _, lc = cases(loup)
        bad = 0
        for q in order:
            if rc[q] != lc.get(q):
                bad += 1
                print("DIFF " + q)
                for l in difflib.unified_diff(rc[q], lc.get(q, []), lineterm="", n=0):
                    if not l.startswith(("---", "+++", "@@")):
                        print("   " + l[:300])
        print("diff_session: {} identical / {} cases".format(len(order) - bad, len(order)))
        return 1 if bad else 0
    diff = list(difflib.unified_diff(ref, loup, "reference", "loup", lineterm=""))
    for l in diff:
        print(l)
    n = sum(1 for l in ref if l.startswith("### "))
    print("diff_session: {} ({} cases)".format("identical" if not diff else "DIFFERENT", n))
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main())
