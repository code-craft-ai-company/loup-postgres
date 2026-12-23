#!/usr/bin/env python3
"""Every `Enum.Case` names a case the enum has.

`loup check` accepts a case that the enum does not declare when another module has an enum of the same name with that
case (this tree has two `Datum`: catstore's and fmgr's); the native build then fails at its very end with
"no lowering for method". This finds them in seconds.

    python3 -I tools/lint/enum_cases.py [--check]     exit status 1 when there is one
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "source")
ENUM = re.compile(r"^(?:pub )?enum (\w+)(?:\[[^\]]*\])? \{(.*?)^\}", re.M | re.S)
IMPORT = re.compile(r"^(?:pub )?from ([\w.]+) import \(([^)]*)\);", re.M | re.S)
METHOD = re.compile(r"\bfunc (\w+)\(")


def strip(text):
    """The source without comments and the contents of strings, line breaks kept."""
    text = re.sub(r'"""(.*?)"""', lambda m: '"' + "\n" * m.group(1).count("\n") + '"', text, flags=re.S)
    return re.sub(r'("(?:\\.|[^"\\\n])*")|(#[^\n]*)', lambda m: '""' if m.group(1) else "", text)


def cases(body):
    depth, out = 0, []
    for token in re.findall(r"\w+|[()\[\]{},]", body):
        if token in "([{":
            depth += 1
        elif token in ")]}":
            depth -= 1
        elif token != "," and depth == 0:
            out.append(token)
    return set(out) | set(METHOD.findall(body))


def main():
    mods = {}
    for top, _, files in os.walk(ROOT):
        for name in files:
            if name.endswith((".loup", ".lphc")):
                path = os.path.join(top, name)
                mod = os.path.relpath(path, ROOT).rsplit(".", 1)[0].replace(os.sep, ".")
                with open(path, encoding="utf-8") as f:
                    mods[mod] = (path, strip(f.read()))
    enums = {m: {e.group(1): cases(e.group(2)) for e in ENUM.finditer(t)} for m, (_, t) in mods.items()}
    imports = {}
    for m, (_, t) in mods.items():
        names = {}
        for i in IMPORT.finditer(t):
            for part in i.group(2).split(","):
                words = part.split()
                if words:
                    names[words[-1]] = (i.group(1), words[0])
        imports[m] = names

    def find(mod, name, hops=0):
        if mod not in enums or hops > 8:
            return None
        if name in enums[mod]:
            return enums[mod][name]
        if name in imports[mod]:
            return find(*imports[mod][name], hops + 1)
        return None

    bad = 0
    for mod, (path, text) in sorted(mods.items()):
        known = {n: find(mod, n) for n in set(imports[mod]) | set(enums[mod])}
        known = {n: c for n, c in known.items() if c}
        if not known:
            continue
        for use in re.finditer(r"(?<![\w.])(" + "|".join(sorted(known)) + r")\.(\w+)", text):
            if use.group(2) not in known[use.group(1)]:
                line = text.count("\n", 0, use.start()) + 1
                print(f"{os.path.relpath(path)}:{line}: enum {use.group(1)} has no case {use.group(2)}")
                bad += 1
    print(f"enum_cases: {sum(map(len, enums.values()))} enums, {bad} unknown case(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
