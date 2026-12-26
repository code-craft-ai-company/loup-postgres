#!/usr/bin/env python3
"""Top-level functions with default arguments whose name another module's top-level function has too.

The native lane renames such a function, but not its defaults: "the name resolves to no function" at the end of a
half-hour build. Prints the clashes; exit status 1 when there are any.
"""
import collections
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "source")
HEAD = re.compile(r"^(?:pub )?(?:safe )?(?:async )?func (\w+)\(", re.M)


def parameters(text, at):
    """The parameter list that starts behind the parenthesis at `at`."""
    depth = 1
    i = at
    while i < len(text) and depth > 0:
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
        i += 1
    return text[at:i - 1]


def main():
    places = collections.defaultdict(list)
    for folder, _, names in os.walk(ROOT):
        for name in sorted(names):
            if not name.endswith((".loup", ".lphc")):
                continue
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            for m in HEAD.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                places[m.group(1)].append((os.path.relpath(path, ROOT), line, "=" in parameters(text, m.end())))
    bad = 0
    for name, found in sorted(places.items()):
        if len({p for p, _, _ in found}) > 1 and any(d for _, _, d in found):
            bad += 1
            print("%s has default arguments and is not alone: %s"
                  % (name, ", ".join("%s:%d" % (p, line) for p, line, _ in found)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
