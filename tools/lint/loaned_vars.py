#!/usr/bin/env python3
"""Lint: node variables that never give back what they hold (status/loup-asks/indexed-call-result-leaks.md).

Three forms leak one object (or one list) every time they run in native code:

1. `listCells(l)[i]`, `cellsOf(l)[i]`: the list the call builds. Write `nthCell(l, i)`.
2. `for (c in cells) { var e = c; ... e = r.clause; }` on `Node?` cells: `e` starts as a loan, so the count that the
   later assignment takes has no owner. Write `let e0: Node? = c; var e = e0;`.
3. `var s: T = x! as T; ... s = l;`: the same through a cast. Write `let s0: T = x! as T; var s = s0;`.
"""
import re
import sys
from pathlib import Path

INDEXED = re.compile(r"\b(listCells|cellsOf)\((?:[^()]|\([^()]*\))*\)\[")
LOOP = re.compile(r"\bfor \((\w+) in (.*)")
VAR = re.compile(r"\s*var (\w+)(?:: Node\?)? = (\w+);")
CAST = re.compile(r"\s*var (\w+): [\w?]+ = \w+(?:\.\w+)*! as [A-Z]\w*;")


def indent(line):
    return len(line) - len(line.lstrip())


def block(lines, i):
    """The rest of the block that line i stands in."""
    out = []
    for line in lines[i + 1:]:
        if line.strip() and indent(line) < indent(lines[i]):
            break
        out.append(line)
    return out


def check(path):
    lines = path.read_text().split("\n")
    loops = []
    for i, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        loops = [x for x in loops if x[1] < indent(line)]
        if INDEXED.search(line):
            yield i + 1, "an element read straight off a call's list: use nthCell(l, i)"
        m = LOOP.search(line)
        if m:
            if ".." not in m[2]:
                loops.append((m[1], indent(line)))
            continue
        m = CAST.match(line)
        name, node = (m[1], True) if m else (None, False)
        if not m:
            m = VAR.match(line)
            if m and any(x[0] == m[2] for x in loops):
                name = m[1]
                body = "\n".join(block(lines, i))
                node = re.search(rf"\b({name}|{m[2]})(! as |!\.tag\b|, T_)|nodeTag\(({name}|{m[2]})\)", body)
        if name and node:
            if any(re.search(rf"(^|[{{;])\s*{name} = ", x) for x in block(lines, i)):
                yield i + 1, f"`{name}` starts as a loan and is assigned later: initialise it from a typed `let`"


def main():
    root = Path(__file__).resolve().parents[2] / "source"
    bad = 0
    for path in sorted(root.rglob("*.loup")):
        for n, what in check(path):
            print(f"{path.relative_to(root.parent)}:{n}: {what}")
            bad += 1
    print(f"loaned_vars: {bad} finding(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
