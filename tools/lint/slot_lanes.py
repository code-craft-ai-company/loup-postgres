#!/usr/bin/env python3
"""Whole uses of a row slot's `refs` or a call frame's `argref`.

One of them anywhere keeps every slot (or frame) of the server from releasing the values that are replaced in it:
specs/performance.md, "Values that are never freed". Use `slot.refLane(n)`, `slot.setRefs(refs)`, `argRefLane(fc)`.

Follows only names whose type is written in the same function or class; the native build's `elem_fields=` is the proof.
Exit status 1 when there are any.
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "source")
TYPES = {"TupleTableSlot": "refs", "FunctionCallInfo": "argref"}
FUNC = re.compile(r"^\s*(?:pub |safe |override |modifier |async )*func ")
TYPED = re.compile(r"\b(\w+)\s*(?::|=)\s*(TupleTableSlot|FunctionCallInfo)\b(?!\?|\])")
ELEMENT = re.compile(r"^(?:\[|\.length\(\)|\.push\(|\.pop\(\))")


def main():
    found = 0
    for folder, _, names in os.walk(ROOT):
        for name in names:
            if not name.endswith(".loup"):
                continue
            path = os.path.join(folder, name)
            known = {}
            with open(path, encoding="utf-8") as file:
                for number, line in enumerate(file, 1):
                    if FUNC.match(line):
                        known = {}
                    code = line.split("#", 1)[0]
                    for variable, of in TYPED.findall(code):
                        known[variable] = TYPES[of]
                    for variable, field in known.items():
                        for use in re.finditer(r"(?<![\w.])%s\.%s\b" % (re.escape(variable), field), code):
                            if not ELEMENT.match(code[use.end():]):
                                found += 1
                                print("%s:%d: %s.%s used as a whole"
                                      % (os.path.relpath(path, ROOT), number, variable, field))
    print("%d whole lanes" % found)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
