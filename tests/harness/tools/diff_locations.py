#!/usr/bin/env python3
"""Compare SQLSTATE and LOCATION of every message two servers give for the same SQL.

    PG_ABS_SRCDIR=.../src/test/regress python3 -I tests/harness/tools/diff_locations.py REFPORT LOUPPORT OUT FILE.sql...

Runs every file with VERBOSITY verbose in a new database of each server, after test_setup.sql. A message is compared
when both servers give the same text for the same input line; OUT lists the differences.
RESTART: a command that starts the second server anew before each file.
"""
import os
import re
import subprocess
import sys


def psql(port, args, timeout=600):
    env = dict(os.environ, PGTZ="UTC")
    p = subprocess.run([os.environ.get("PSQL", "psql"), "-X", "-h", "127.0.0.1", "-p", str(port), "-U", "postgres"] + args, env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    return p.stdout.decode("utf-8", "replace")


def run(port, path):
    db = "locs%d" % os.getpid()
    psql(port, ["-d", "postgres", "-c", 'drop database if exists %s' % db])
    psql(port, ["-d", "postgres", "-c", 'create database %s template template0' % db])
    try:
        if not path.endswith("/test_setup.sql"):
            psql(port, ["-d", db, "-f", os.path.join(os.environ["PG_ABS_SRCDIR"], "sql/test_setup.sql")])
        return psql(port, ["-d", db, "-v", "VERBOSITY=verbose", "-f", path])
    finally:
        psql(port, ["-d", "postgres", "-c", 'drop database if exists %s with (force)' % db])


def messages(text):
    """{(input line, n-th there, severity and text): (SQLSTATE, location)}"""
    out, cur, count = {}, None, {}
    for line in text.split("\n"):
        m = re.match(r"psql:\S*?:(\d+): (\w+):  (\w{5}): (.*)$", line)
        if m:
            key = (int(m.group(1)), m.group(2) + ": " + m.group(4))
            count[key] = count.get(key, 0) + 1
            cur = key + (count[key],)
            out[cur] = (m.group(3), "")
            continue
        m = re.match(r"LOCATION:  (.*)$", line)
        if m and cur is not None:
            out[cur] = (out[cur][0], m.group(1))
            cur = None
    return out


def main():
    ref, loup = int(sys.argv[1]), int(sys.argv[2])
    with open(sys.argv[3], "w") as f:
        for path in sys.argv[4:]:
            name = os.path.basename(path)
            if os.environ.get("RESTART"):
                subprocess.run(os.environ["RESTART"], shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            try:
                a, b = messages(run(ref, path)), messages(run(loup, path))
            except subprocess.TimeoutExpired:
                print("%-28s timed out" % name, flush=True)
                continue
            n = bad = 0
            for k in a:
                if k in b:
                    n += 1
                    if a[k] != b[k]:
                        bad += 1
                        f.write("%s:%d %s\n    ref  %s %s\n    loup %s %s\n" % ((name,) + k[:2] + a[k] + b[k]))
            f.flush()
            print("%-28s %4d messages %4d compared %4d differ" % (name, len(a), n, bad), flush=True)


main()
