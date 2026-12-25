#!/usr/bin/env python3
"""Finds uses of an object after its dictionary entry was removed or replaced.

Natively `let x = d[k];` takes no reference: `d.remove(k)` or `d[k] = other` frees the object while `x` is still in use
(a prepared transaction's catalog row locks, crash at COMMIT PREPARED). Copy what is needed into a new object, or go
through a function that returns the entry (a returned value is counted).
Prints the places; exit status 1 when there are any.
"""
import os
import re
import sys

LET = re.compile(r'^\s*(?:let|var) (\w+)(?:: [\w\[\], ?]+)? = ((?:\w+\.)*\w+)\[([^\]]+)\];')
SCALAR = re.compile(r'^\s*(?:let|var) \w+: (?:int|bool|float|string)\b')


def functions(lines):
    start = None
    for i, l in enumerate(lines):
        if re.match(r'^(    )?(?:(?:pub|override|safe|modifier|async|private) )*func ', l):
            start = i
        if start is not None and re.match(r'^(    )?}\s*$', l) and l.index('}') <= len(lines[start]) - len(lines[start].lstrip()):
            yield start, i
            start = None


def dict_types(text):
    """Names declared as dictionaries of objects (not of numbers, strings or lists)."""
    out = {}
    for m in re.finditer(r'(?:var|let) (\w+): dict\[[\w]+, ([\w\[\], ]+)\]', text):
        out[m.group(1)] = m.group(2)
    return out


def main():
    bad = 0
    decl = {}
    lists = set()
    files = []
    for root, _, names in os.walk('source'):
        for n in sorted(names):
            if n.endswith(('.loup', '.lphc')) and 'generated' not in root:
                p = os.path.join(root, n)
                t = open(p, encoding='utf-8').read()
                files.append((p, t))
                for k, v in dict_types(t).items():
                    if not v.startswith('list['):      # (a list read from a dictionary is counted)
                        decl.setdefault(k, set()).add(v)
                lists.update(re.findall(r'(?:var|let) (\w+): list\[', t))
    # (a name that is a list somewhere else is looked at only where it is a dictionary)
    scalars = {'int', 'bool', 'float', 'string'}
    for p, t in files:
        lines = t.split('\n')
        own = dict_types(t)
        for a, b in functions(lines):
            for i in range(a, b):
                m = LET.match(lines[i])
                if not m or SCALAR.match(lines[i]):
                    continue
                name, d, key = m.groups()
                last = d.split('.')[-1]
                if last not in decl or decl[last] <= scalars or (last in lists and last not in own):
                    continue
                gone = None
                for j in range(i + 1, b):
                    l = lines[j]
                    if re.match(r'^\s*(?:let|var) ' + name + r'\b', l):
                        break
                    if gone is not None and re.search(r'\b' + name + r'\b', l.split('#')[0]):
                        print('%s:%d: `%s` (taken from %s in line %d) is used after line %d let its entry go'
                              % (p, j + 1, name, d, i + 1, gone + 1))
                        bad += 1
                        break
                    if re.search(re.escape(d) + r'(\.remove\(|\[' + re.escape(key) + r'\] = |\s*=\s)', l) or \
                            re.search(re.escape(d) + r'\.set\(' + re.escape(key) + ',', l):
                        ind = len(l) - len(l.lstrip())
                        nxt = lines[j + 1].strip() if j + 1 < b else ''
                        if nxt.startswith(('return', 'continue', 'break', 'throw')):
                            continue
                        gone = j
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
