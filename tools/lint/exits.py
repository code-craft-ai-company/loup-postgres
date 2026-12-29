#!/usr/bin/env python3
"""Calls of `exit(code)`.

Since Loup 1.36.2 it raises SystemExit and unwinds: every `catch (Exception)` on the way stops it, and a program with
tasks waits for all of them (a server with a standby never ended after an immediate shutdown). What C's exit() does is
`exitNow(code)`. Prints the calls; exit status 1 when there are any.
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "source")
CALL = re.compile(r"(?:^|[^A-Za-z_.0-9])exit\(")


def main():
    found = 0
    for folder, _, names in os.walk(ROOT):
        for name in names:
            if not name.endswith((".loup", ".lphc")):
                continue
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8") as file:
                for number, line in enumerate(file, 1):
                    if line.lstrip().startswith("#"):
                        continue
                    for call in CALL.finditer(line):
                        if line[:call.start()].count('"') % 2 == 0:
                            found += 1
                            print("%s:%d: exit() unwinds, write exitNow()" % (os.path.relpath(path, ROOT), number))
    print("%d calls of exit" % found)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
