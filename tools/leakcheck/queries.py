#!/usr/bin/env python3
"""Write the parse leak check's queries: statements of the upstream regress suite's SQL files
(tests/upstream/src/test/regress/sql/*.sql; psql meta-command lines dropped, a statement ends at a line ending
in `;`), every k-th one so that about <count> remain, NUL-separated. Statements the grammar rejects are fine:
the error path is checked too. Usage: queries.py <out file> <count>
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def statements():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "tests", "upstream", "src", "test", "regress", "sql", "*.sql"))):
        cur = []
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("\\") or (not cur and line.strip() == ""):
                    continue
                cur.append(line)
                if line.rstrip().endswith(";"):
                    out.append("".join(cur).strip())
                    cur = []
    return [s for s in out if "\0" not in s]


def main():
    count = int(sys.argv[2])
    stmts = statements()
    step = max(1, len(stmts) // count)
    picked = stmts[::step][:count]
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write("\0".join(picked) + "\0")
    print("queries.py: %d of %d regress statements" % (len(picked), len(stmts)))


if __name__ == "__main__":
    main()
