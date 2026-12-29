#!/usr/bin/env python3
"""Methods named `finalize`.

In Loup that is an object's finalizer: it runs when the object dies, and loup-llvm assumes that every release in the
program may do what it does. One that writes much makes the compiler copy the list of every `o.xs!` in the server.
Prints the methods; exit status 1 when there are any.
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "source")
METHOD = re.compile(r"^\s+(?:pub |safe |override |modifier |async )*func finalize\(")


def main():
    found = 0
    for folder, _, names in os.walk(ROOT):
        for name in names:
            if not name.endswith(".loup"):
                continue
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8") as file:
                for number, line in enumerate(file, 1):
                    if METHOD.match(line):
                        found += 1
                        print("%s:%d: a method named finalize is the class's finalizer"
                              % (os.path.relpath(path, ROOT), number))
    print("%d finalizers" % found)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
