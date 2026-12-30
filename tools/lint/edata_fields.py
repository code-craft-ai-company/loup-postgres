#!/usr/bin/env python3
"""A string field of an exception's struct handed straight to a function (`f(e.edata, e.edata.context)`) or bound by a
`let` (`let m = e.edata.message`): one such place anywhere in the program makes native code keep every thrown PgError
for good, in all functions (status/loup-asks/native-exception-struct-field-argument-leaks.md). The struct handed
to a method (`self.report(e.edata)`; a list's push is fine) does the same. Take the struct first:
`let d = e.edata; f(d, d.context)`."""
import re
import subprocess
import sys

FIELD = r"\b\w+\.edata\.[a-z_]+"
STRINGS = ("severity", "sqlstate", "message", "detail", "hint", "file", "routine", "context", "schema_name", "table_name",
           "column_name", "datatype_name", "constraint_name", "internalquery")
bad = 0
files = subprocess.run(["git", "ls-files", "source"], capture_output=True, text=True).stdout.split()
for path in files:
    if not path.endswith((".loup", ".lphc")):
        continue
    for no, line in enumerate(open(path, encoding="utf-8"), 1):
        code = line.split("#")[0]
        for m in re.finditer(FIELD, code):
            if m.group().rsplit(".", 1)[1] not in STRINGS:
                continue
            before, after = code[:m.start()].rstrip(), code[m.end():].lstrip()
            argument = before.endswith(("(", ",")) and after[:1] in (",", ")") and not re.search(r"\bif \($", before)
            bound = re.search(r"\blet \w+(: \w+)? =$", before) and after.startswith(";")
            if argument or bound:
                bad += 1
                print(f"{path}:{no}: {line.strip()}")
    # the struct itself as an argument of a method call
    text = "\n".join(l.split("#")[0] for l in open(path, encoding="utf-8").read().split("\n"))
    for m in re.finditer(r"\.edata\b(?!\.)", text):
        if not text[m.end():].lstrip().startswith((",", ")")):
            continue
        depth, i = 0, m.start()
        while i >= 0 and depth >= 0 and text[i] not in ";{}":
            depth += {")": 1, "(": -1}.get(text[i], 0)
            i -= 1
        called = re.search(r"\.(\w+)$", text[:i + 1]) if depth < 0 else None
        if called and called.group(1) != "push":
            bad += 1
            print(f"{path}:{text.count(chr(10), 0, m.start()) + 1}: the struct is handed to .{called.group(1)}()")
sys.exit(1 if bad else 0)
