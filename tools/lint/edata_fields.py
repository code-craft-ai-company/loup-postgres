#!/usr/bin/env python3
"""A string field of an exception's struct handed straight to a function (`f(e.edata, e.edata.context)`) or bound by a
`let` (`let m = e.edata.message`): one such place anywhere in the program makes native code keep every thrown PgError
for good, in all functions (status/loup-asks/native-exception-struct-field-argument-leaks.md). Take the struct first:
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
sys.exit(1 if bad else 0)
