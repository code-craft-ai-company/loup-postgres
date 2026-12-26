#!/usr/bin/env python3
"""Names that a module imports twice (an error from Loup 1.36.2 on: E0109).

    python3 -I tools/lint/double_imports.py [--fix] [FILE...]

Without files: every Loup file of the repository. --fix takes the second import of a name out when both come from the
same module; the others are only listed. Exit status 1 when any are left.
"""
import re
import subprocess
import sys

IMPORT = re.compile(r'^from ([\w.]+) import \(([^)]*)\);[ \t]*\n', re.M)
WIDTH = 120


def render(module, names):
    out = 'from %s import (' % module
    line = out
    lines = []
    for i, name in enumerate(names):
        piece = name + (',' if i + 1 < len(names) else ');')
        if len(line) + len(piece) + (0 if line.endswith('(') or line.isspace() else 1) > WIDTH:
            lines.append(line)
            line = '    '
        if not (line.endswith('(') or line.isspace()):
            line += ' '
        line += piece
    lines.append(line)
    return '\n'.join(lines) + '\n'


def look(path, fix):
    text = open(path, encoding='utf-8').read()
    seen = {}
    left = 0
    changed = False
    out = []
    at = 0
    for m in IMPORT.finditer(text):
        module = m.group(1)
        names = [n.strip() for n in m.group(2).split(',') if n.strip()]
        kept = []
        for n in names:
            bound = n.split(' as ')[-1].strip()
            if bound in seen:
                same = seen[bound] == (module, n)
                print('%s:%d: %s is imported twice (%s, %s)' % (
                    path, text.count('\n', 0, m.start()) + 1, bound, seen[bound][0], module))
                if fix and same:
                    changed = True
                    continue
                left += 1
            else:
                seen[bound] = (module, n)
            kept.append(n)
        out.append(text[at:m.start()])
        if len(kept) == len(names):
            out.append(m.group(0))
        elif kept:
            out.append(render(module, kept))
        at = m.end()
    if changed:
        out.append(text[at:])
        open(path, 'w', encoding='utf-8').write(''.join(out))
    return left


def main():
    args = sys.argv[1:]
    fix = '--fix' in args
    files = [a for a in args if a != '--fix']
    if not files:
        listed = subprocess.run(['git', 'ls-files', 'source', 'tests', 'tools'], capture_output=True, text=True,
                                check=True).stdout.split('\n')
        files = [f for f in listed if f.endswith(('.loup', '.lphc', '.lpscr')) and not f.startswith('tests/upstream/')]
    left = sum(look(f, fix) for f in files)
    sys.exit(1 if left else 0)


main()
