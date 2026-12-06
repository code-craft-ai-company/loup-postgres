#!/usr/bin/env python3
"""List the top-level functions defined under the same name in more than one module of source/. Natively,
Loup 1.36.0 can stop freeing the results and arguments of calls to such a function
(status/loup-asks/native-same-name-function-leak.md). Functions whose signature takes and returns only
int, float or bool are listed apart: no leak has been seen with those.

    python3 -I tools/leakcheck/dupfuncs.py            # every collision
    python3 -I tools/leakcheck/dupfuncs.py parser     # only those involving a path containing `parser`
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "source")
DEF = re.compile(r'^(?:pub\s+)?(?:safe\s+)?func\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:\[[^\]]*\])?\((.*)$')
SCALAR = re.compile(r'^(int|float|bool|void)$')


def signature_is_scalar(rest):
    """Whether a one-line signature's parameters and result are all int/float/bool (unknown: False)."""
    m = re.match(r'(.*)\)\s*:\s*([^{]+)\{', rest)
    if not m:
        return False
    params, ret = m.group(1), m.group(2).strip()
    if not SCALAR.match(ret):
        return False
    for p in [p for p in params.split(",") if p.strip()]:
        if ":" not in p or not SCALAR.match(p.split(":", 1)[1].strip()):
            return False
    return True


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    defs = {}
    for d, _, fs in os.walk(ROOT):
        for f in sorted(fs):
            if not f.endswith(".loup"):
                continue
            p = os.path.join(d, f)
            with open(p, encoding="utf-8") as fh:
                for ln, line in enumerate(fh, 1):
                    m = DEF.match(line)
                    if m:
                        defs.setdefault(m.group(1), []).append(
                            (os.path.relpath(p, ROOT), ln, signature_is_scalar(m.group(2))))
    heap, scalar = [], []
    for name in sorted(defs):
        locs = defs[name]
        if len({l[0] for l in locs}) < 2 or (only and not any(only in l[0] for l in locs)):
            continue
        (scalar if all(l[2] for l in locs) else heap).append((name, locs))
    for title, group in (("with string/list/class/struct/enum parameters or results", heap),
                         ("int/float/bool only", scalar)):
        print("%d same-named functions %s:" % (len(group), title))
        for name, locs in group:
            print("  %s: %s" % (name, ", ".join("%s:%d" % (l[0], l[1]) for l in locs)))


if __name__ == "__main__":
    main()
