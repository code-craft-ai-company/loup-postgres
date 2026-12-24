#!/usr/bin/env python3
"""Locals of a class, list or Option type declared without a value (`var t: HeapTuple;`) in source/.

Natively whatever is assigned to such a variable later is never freed
(status/loup-asks/native-uninitialised-var-leak.md): INSERT kept 2.6 KB per row that way. Initialise the variable,
or let a helper function return the choice. Prints each one; exit status 1 if there are any.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCALAR = {'int', 'bool', 'string', 'float', 'float32', 'int32', 'int16', 'int64'}
DECL = re.compile(r'^\s+var (\w+): ([^=;]+);\s*(#.*)?$')
TYPE_START = re.compile(r'^(?:pub |sealed |safe )*(?:class|struct)\b')
FUNC_START = re.compile(r'^\s*(?:pub |safe |override |modifier |async )*func\b')


def main():
    found = 0
    for d, _, files in os.walk(os.path.join(ROOT, 'source')):
        for name in sorted(files):
            if not name.endswith(('.loup', '.lphc')):
                continue
            path = os.path.join(d, name)
            fields = False      # directly inside a class body, where such a line declares a field
            with open(path, encoding='utf-8') as f:
                for number, line in enumerate(f, 1):
                    if TYPE_START.match(line):
                        fields = True
                    elif FUNC_START.match(line) and not line.startswith(' '):
                        fields = False
                    m = DECL.match(line)
                    if m is None or m.group(2).strip() in SCALAR:
                        continue
                    if fields and re.match(r'^ {4}\S', line):
                        continue
                    print(f'{os.path.relpath(path, ROOT)}:{number}: var {m.group(1)}: {m.group(2)}')
                    found += 1
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
