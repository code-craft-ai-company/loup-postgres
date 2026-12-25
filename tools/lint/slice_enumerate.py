#!/usr/bin/env python3
"""Loops over `x.enumerate()` where `x` is an untyped local holding a `.slice(...)` (`let b = r.slice(0, n);`).

The native compiler refuses such a call after about forty minutes of building (E-CODEGEN-UNHANDLED-METHOD), while
`loup check` and `loup test` accept it. Write the variable's type (`let b: list[int] = ...`) or loop over the
positions. Prints each one; exit status 1 if there are any.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOUND = re.compile(r'\b(?:let|var) (\w+)(:[^=;]+)? = ([^;]*)')
LOOP = re.compile(r'\bin (?:(\w+)|[^;{]*\.slice\([^;{]*\))\.enumerate\(\)')
FUNC_START = re.compile(r'^\s*(?:pub |safe |override |modifier |async )*func\b')


def main():
    found = 0
    for d, _, files in os.walk(os.path.join(ROOT, 'source')):
        for name in sorted(files):
            if not name.endswith(('.loup', '.lphc')):
                continue
            path = os.path.join(d, name)
            untyped = set()
            with open(path, encoding='utf-8') as f:
                for number, line in enumerate(f, 1):
                    if FUNC_START.match(line):
                        untyped = set()
                    for var, typed, value in BOUND.findall(line):
                        untyped.discard(var)
                        if not typed and re.search(r'\.slice\([^()]*(\([^()]*\)[^()]*)*\)$', value.strip()):
                            untyped.add(var)
                    m = LOOP.search(line)
                    if m and (m.group(1) is None or m.group(1) in untyped):
                        print(f'{os.path.relpath(path, ROOT)}:{number}: {line.strip()}')
                        found += 1
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
