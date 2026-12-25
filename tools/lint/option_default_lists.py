#!/usr/bin/env python3
"""Uses of `optional ?? []` in source/ whose list is stored or returned.

Natively the elements of such a list (strings, objects) are freed while the list lives on
(status/loup-asks/native-option-default-list-elements-freed.md): take the list out with `match` instead. Lists of
numbers are safe (ALLOWED). Exit status 1 if there are any.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
USE = re.compile(r'^\s+(?:return .*|[\w.\[\]]+ = .*)\?\? \[\];')
# lists of numbers
ALLOWED = {'source/port/xml/xslt_run.loup'}


def main():
    found = 0
    for d, _, files in os.walk(os.path.join(ROOT, 'source')):
        for name in sorted(files):
            path = os.path.join(d, name)
            rel = os.path.relpath(path, ROOT)
            if not name.endswith(('.loup', '.lphc')) or rel in ALLOWED:
                continue
            with open(path, encoding='utf-8') as f:
                for number, line in enumerate(f, 1):
                    if USE.match(line):
                        print(f'{rel}:{number}: {line.strip()}')
                        found += 1
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
