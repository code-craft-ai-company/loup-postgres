#!/usr/bin/env python3
"""Compare the times of two runs of tpch_queries.sql: tpch_compare.py OURS REFERENCE

Load the tables with tpch_tables.sql on both servers, run each twice and keep the second output:
  psql -Xq -d postgres -f tools/scale/tpch_queries.sql > OURS 2>&1
Prints milliseconds here, there, and how many times longer it takes here."""
import re
import sys


def times(path):
    found, label = {}, None
    for line in open(path, errors="replace"):
        m = re.match(r"Time: ([\d.]+) ms", line)
        if m:
            if label:
                found[label] += float(m[1])
        elif re.fullmatch(r"[a-z]\w+\n", line):   # an \echo; column headings are indented
            label = line.strip()
            found[label] = 0.0
    return found


ours, ref = times(sys.argv[1]), times(sys.argv[2])
for name, t in ours.items():
    print("%-9s %8.1f %8.1f %6.1f" % (name, t, ref.get(name, 0), t / ref[name] if ref.get(name) else 0))
