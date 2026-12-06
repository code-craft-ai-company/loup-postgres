#!/usr/bin/env python3
"""Compare the executor (roadmap E07) with the reference server, plan by plan, before the parser and planner
exist.

For each SELECT of a corpus the reference server (a private cluster started from third_party/pg-ref) is asked
to run the query with debug_print_plan=on, debug_pretty_print=off and client_min_messages=log: the LOG message
carries the PlannedStmt (nodeToString text) and the rest of the response is what a client receives. The plan
is then run by the native runner (tests/harness/tools/execute_runner: stringToNode -> ExecutorStart /
ExecutorRun -> printtup), and the RowDescription / DataRow messages are compared byte for byte, with the
command tag, or the error's SQLSTATE, message, file:line and routine.

  diff_execute.py capture --port 55140 --corpus corpus.sql --out cases.txt
  diff_execute.py run --cases cases.txt --runner <prog> --out results.txt
  diff_execute.py compare --cases cases.txt --results results.txt [--verbose]
  diff_execute.py all --port 55140 --corpus corpus.sql --runner <prog> --workdir <dir>

Corpus: one query per line ("--" comment lines and blank lines skipped). Session settings the plans need
(enable_indexscan=off, ... so catalog queries scan the catalogs sequentially) are sent before each query.
Cases file: per query a block "### <n> <query>", "P <plan>", then the reference's response lines in the
runner's format ("T <hex>", "D <hex>", "C <tag>", "E <sqlstate>\\t<message>\\t<file>:<line>\\t<routine>").
"""
import argparse
import os
import socket
import struct
import subprocess
import sys

SESSION_SETTINGS = [
    "SET enable_indexscan = off",
    "SET enable_bitmapscan = off",
    "SET enable_indexonlyscan = off",
    "SET enable_hashagg = off",
    "SET jit = off",
    "SET max_parallel_workers_per_gather = 0",
]


class Conn:
    """A minimal protocol-v3 client (trust authentication, simple query protocol)."""

    def __init__(self, port, user, db):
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
                raise RuntimeError("connection closed")
            self.buf += chunk
        kind = self.buf[:1]
        n = struct.unpack("!i", self.buf[1:5])[0]
        while len(self.buf) < 1 + n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise RuntimeError("connection closed")
            self.buf += chunk
        msg = self.buf[: 1 + n]
        self.buf = self.buf[1 + n :]
        return kind, msg

    def query(self, sql):
        """Run one query: returns the list of (kind, whole message bytes) up to ReadyForQuery."""
        body = sql.encode() + b"\0"
        self.s.sendall(b"Q" + struct.pack("!i", len(body) + 4) + body)
        out = []
        while True:
            kind, msg = self.read()
            if kind == b"Z":
                return out
            out.append((kind, msg))


def fields(msg):
    """The fields of an ErrorResponse / NoticeResponse message."""
    d = {}
    body = msg[5:]
    i = 0
    while i < len(body) and body[i] != 0:
        code = chr(body[i])
        j = body.index(b"\0", i + 1)
        d[code] = body[i + 1 : j].decode("utf-8", "replace")
        i = j + 1
    return d


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")


UNITS_KB = {"kB": 1, "MB": 1024, "GB": 1024 * 1024, "TB": 1024 * 1024 * 1024}


def is_setting(line):
    """A corpus line that changes a session setting (sent to the reference, not a case)."""
    w = line.strip().split(None, 1)
    return bool(w) and w[0].upper() in ("SET", "RESET")


def show(conn, name):
    for kind, msg in conn.query("SHOW " + name):
        if kind == b"D":
            ln = struct.unpack("!i", msg[7:11])[0]
            return msg[11:11 + ln].decode()
    raise RuntimeError("SHOW %s returned no row" % name)


def memory_settings(conn):
    """work_mem in kB and hash_mem_multiplier, as the runner's "S" line wants them."""
    wm = show(conn, "work_mem")
    num = wm.rstrip("kMGTB")
    unit = wm[len(num):] or "kB"
    return "%d %s" % (int(num) * UNITS_KB[unit], show(conn, "hash_mem_multiplier"))


def capture(args):
    conn = Conn(args.port, args.user, args.db)
    for s in SESSION_SETTINGS + ["SET debug_print_plan = on", "SET debug_pretty_print = off",
                                 "SET client_min_messages = log"]:
        conn.query(s)
    lines_in = []
    for line in open(args.corpus, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("--"):
            continue
        lines_in.append(line)
    settings = memory_settings(conn)
    n = 0
    with open(args.out, "w", encoding="utf-8") as f:
        for q in lines_in:
            if is_setting(q):
                for kind, msg in conn.query(q):
                    if kind == b"E":
                        raise RuntimeError("setting failed: %s: %r" % (q, fields(msg)))
                settings = memory_settings(conn)
                continue
            n += 1
            resp = conn.query(q)
            plan = None
            lines = []
            for kind, msg in resp:
                if kind == b"N":
                    d = fields(msg)
                    if d.get("M") == "plan:":
                        plan = " ".join(d.get("D", "").split("\n"))
                    continue
                if kind in (b"T", b"D"):
                    lines.append(kind.decode() + " " + msg.hex())
                elif kind == b"C":
                    lines.append("C " + msg[5:-1].decode())
                elif kind == b"E":
                    d = fields(msg)
                    lines.append("E %s\t%s\t%s:%s\t%s" % (d.get("C"), esc(d.get("M", "")), d.get("F"), d.get("L"),
                                                          d.get("R")))
            f.write("### %d %s\n" % (n, esc(q)))
            f.write("S %s\n" % settings)
            f.write("P %s\n" % (plan if plan is not None else "-"))
            for l in lines:
                f.write(l + "\n")
    print("captured %d queries into %s" % (n, args.out))


def read_cases(path):
    cases = []
    cur = None
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("### "):
            num, _, q = line[4:].partition(" ")
            cur = {"n": num, "query": q, "plan": None, "lines": [], "settings": None}
            cases.append(cur)
        elif line.startswith("S ") and cur is not None and cur["plan"] is None:
            cur["settings"] = line[2:]
        elif line.startswith("P ") and cur is not None and cur["plan"] is None:
            cur["plan"] = line[2:]
        elif cur is not None:
            cur["lines"].append(line)
    return cases


def run(args):
    cases = read_cases(args.cases)
    plans_path = args.out + ".plans"
    with open(plans_path, "w", encoding="utf-8") as f:
        for c in cases:
            f.write("### %s\n" % c["n"])
            if c.get("settings"):
                f.write("S %s\n" % c["settings"])
            f.write("%s\n" % (c["plan"] if c["plan"] else "-"))
    with open(args.out, "w", encoding="utf-8") as out:
        subprocess.run([args.runner, plans_path, "--user", args.user], stdout=out, check=False)
    print("ran %d plans into %s" % (len(cases), args.out))


def read_results(path):
    res = {}
    cur = None
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("### "):
            cur = line[4:].strip()
            res[cur] = []
        elif cur is not None:
            if line.startswith("E "):
                # the runner prints the message as it is; the captured reference escapes it (esc)
                f = line.split("\t")
                if len(f) >= 4:
                    line = "\t".join([f[0], esc("\t".join(f[1:-2]))] + f[-2:])
            res[cur].append(line)
    return res


def decode(line):
    """A readable form of a T / D line for diffs."""
    if line[:2] not in ("T ", "D "):
        return line
    b = bytes.fromhex(line[2:])
    if line[0] == "D":
        n = struct.unpack("!h", b[5:7])[0]
        i = 7
        vals = []
        for _ in range(n):
            ln = struct.unpack("!i", b[i : i + 4])[0]
            i += 4
            if ln < 0:
                vals.append("NULL")
            else:
                vals.append(repr(b[i : i + ln].decode("utf-8", "replace")))
                i += ln
        return "D " + " | ".join(vals)
    n = struct.unpack("!h", b[5:7])[0]
    i = 7
    cols = []
    for _ in range(n):
        j = b.index(b"\0", i)
        name = b[i:j].decode()
        tbl, col, typ, ln, mod, fmt = struct.unpack("!ihihih", b[j + 1 : j + 19])
        cols.append("%s(tbl=%d col=%d typ=%d len=%d mod=%d fmt=%d)" % (name, tbl, col, typ, ln, mod, fmt))
        i = j + 19
    return "T " + ", ".join(cols)


def category(ref, got):
    for l in got:
        if l.startswith("E 0A000"):
            return "not supported: " + l.split("\t")[1]
        if l.startswith("E XX000") or l.startswith("E 42883"):
            return "error: " + l.split("\t")[1][:90]
    for l in got:
        if l.startswith("E "):
            if not any(r.startswith("E ") for r in ref):
                return "unexpected error: " + l.split("\t")[1][:90]
    rr = [l for l in ref if l.startswith("D ")]
    gg = [l for l in got if l.startswith("D ")]
    if sorted(rr) == sorted(gg) and rr != gg:
        return "row order"
    if [l for l in ref if l.startswith("T ")] != [l for l in got if l.startswith("T ")]:
        return "RowDescription"
    if any(l.startswith("E ") for l in ref):
        return "error differs"
    return "values"


def compare(args):
    cases = read_cases(args.cases)
    results = read_results(args.results)
    same = 0
    unplanned = []
    diffs = {}
    for c in cases:
        ref = c["lines"]
        got = results.get(c["n"], ["(no result)"])
        if c["plan"] is None or c["plan"] == "-":
            # the reference failed before execution (parse analysis or the planner's constant folding)
            unplanned.append(c)
            continue
        if ref == got:
            same += 1
            continue
        cat = category(ref, got)
        diffs.setdefault(cat, []).append(c)
        if args.verbose:
            print("--- %s %s   [%s]" % (c["n"], c["query"], cat))
            for l in ref[:args.lines]:
                print("  ref " + decode(l))
            for l in got[:args.lines]:
                print("  got " + decode(l))
    total = len(cases) - len(unplanned)
    print("identical: %d / %d, different: %d (and %d queries the reference rejected before execution)"
          % (same, total, total - same, len(unplanned)))
    for cat, cs in sorted(diffs.items(), key=lambda x: -len(x[1])):
        print("  %4d  %s   (e.g. #%s %s)" % (len(cs), cat, cs[0]["n"], cs[0]["query"][:70]))
    return 0 if same == total else 1


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("--port", type=int, default=55140)
    c.add_argument("--user", default=os.environ.get("USER", "postgres"))
    c.add_argument("--db", default="postgres")
    c.add_argument("--corpus", required=True)
    c.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("--cases", required=True)
    r.add_argument("--runner", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--user", default=os.environ.get("USER", "postgres"))
    m = sub.add_parser("compare")
    m.add_argument("--cases", required=True)
    m.add_argument("--results", required=True)
    m.add_argument("--verbose", action="store_true")
    m.add_argument("--lines", type=int, default=6)
    a = sub.add_parser("all")
    a.add_argument("--port", type=int, default=55140)
    a.add_argument("--user", default=os.environ.get("USER", "postgres"))
    a.add_argument("--db", default="postgres")
    a.add_argument("--corpus", required=True)
    a.add_argument("--runner", required=True)
    a.add_argument("--workdir", required=True)
    a.add_argument("--verbose", action="store_true")
    a.add_argument("--lines", type=int, default=6)
    args = ap.parse_args()
    if args.cmd == "capture":
        capture(args)
    elif args.cmd == "run":
        run(args)
    elif args.cmd == "compare":
        sys.exit(compare(args))
    else:
        os.makedirs(args.workdir, exist_ok=True)
        args.out = os.path.join(args.workdir, "cases.txt")
        capture(args)
        args.cases = args.out
        args.out = os.path.join(args.workdir, "results.txt")
        run(args)
        args.results = args.out
        sys.exit(compare(args))


if __name__ == "__main__":
    main()
