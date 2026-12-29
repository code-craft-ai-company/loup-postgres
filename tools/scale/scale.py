#!/usr/bin/env python3
"""How the time of a statement grows with its size, on two servers: finds what is O(n^2) here and not upstream.

scale.py run HOST PORT OUT [CASE...]     run the cases (cases.txt: name|n|SQL with :n) at n and 4n, in a transaction
                                         that is rolled back; appends name|n|ms|ms|ratio|error to OUT
scale.py compare REFERENCE OURS          the table, the slowest relative to the reference first
"""
import os
import re
import subprocess
import sys

CASES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases.txt")


def run(host, port, sql):
    script = "begin; create table t(a int, b text);\n\\timing on\n" + sql + ";\n\\timing off\nrollback;"
    cmd = ["psql", "-XAtq", "-h", host, "-p", port, "-U", "postgres", "-v", "ON_ERROR_STOP=1", "postgres"]
    try:
        r = subprocess.run(cmd, input=script, capture_output=True, text=True, timeout=150)
    except subprocess.TimeoutExpired:
        return -1.0, "timeout"
    ms = sum(float(x.split()[1]) for x in r.stdout.split("\n") if x.startswith("Time:"))
    return ms, r.stderr.strip().split("\n")[0][:120] if r.returncode else ""


def cases():
    for line in open(CASES):
        name, n, sql = line.rstrip("\n").split("|", 2)
        yield name, int(n), sql


def main(argv):
    if argv[0] == "run":
        host, port, out = argv[1:4]
        only = set(argv[4:])
        with open(out, "a") as f:
            for name, n, sql in cases():
                if only and name not in only:
                    continue
                a, e1 = run(host, port, re.sub(r":n\b", str(n), sql))
                b, e2 = run(host, port, re.sub(r":n\b", str(4 * n), sql))
                f.write(f"{name}|{n}|{a:.1f}|{b:.1f}|{b / max(a, .01):.1f}|{e1 or e2}\n")
                f.flush()
        return
    ref = {x.split("|")[0]: x.rstrip("\n").split("|") for x in open(argv[1])}
    rows = []
    for line in open(argv[2]):
        o = line.rstrip("\n").split("|")
        if o[0] in ref:
            rows.append((float(o[3]) / max(float(ref[o[0]][3]), .05), o, ref[o[0]]))
    print(f"{'':14}{'n':>6} {'ours n':>9} {'ours 4n':>9} {'x':>6} | {'ref n':>8} {'ref 4n':>8} {'x':>6} | times slower")
    for s, o, q in sorted(rows, key=lambda x: -x[0]):
        print(f"{o[0]:14}{o[1]:>6} {o[2]:>9} {o[3]:>9} {o[4]:>6} | {q[2]:>8} {q[3]:>8} {q[4]:>6} | {s:8.1f} {o[5]}")


main(sys.argv[1:])
