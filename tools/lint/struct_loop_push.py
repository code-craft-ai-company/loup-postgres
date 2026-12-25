#!/usr/bin/env python3
"""Finds loops over a stored list of structs that push the loop variable onto another list.

Natively `for (p in someGlobal) { keep.push(p); }` (or over a field) iterates a temporary copy of the list when the
compiler can't prove that the body leaves the list alone, and `push` takes the element without copying it: the copy
is freed after the loop and `keep` holds freed memory (server crash at the end of a session; whether the copy is made
depends on the whole program, so small tests don't show it; status/loup-asks/native-loop-push-struct-freed.md).
Write `let q = p; keep.push(q);`.
A field is known by its name only: where one class has a list of structs and another a list of objects under the same
name, the loop is reported in the files that declare or import the first class.
Prints the places; exit status 1 when there are any.
"""
import os
import re
import sys

GLOBAL = re.compile(r'(?:pub )?(?:let|var) (\w+): list\[(\w+)\]')
FIELD = re.compile(r'\s+(?:pub )?(?:let|var) (\w+): list\[(\w+)\]')
LOOP = re.compile(r'for \((\w+) in ([\w.!]+(?:\[[^\]]*\])?[\w.!]*)\) ?\{')


def body_of(lines, i, at):
    depth = 0
    out = []
    for j in range(i, len(lines)):
        text = lines[j][at:] if j == i else lines[j]
        for k, c in enumerate(text):
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    out.append(text[:k])
                    return '\n'.join(out)
        out.append(text)
    return '\n'.join(out)


def main():
    files = []
    for root, _, names in os.walk('source'):
        for n in sorted(names):
            if n.endswith(('.loup', '.lphc')):
                p = os.path.join(root, n)
                files.append((p, open(p, encoding='utf-8').read()))
    structs = set()
    for _, t in files:
        structs.update(re.findall(r'^(?:pub )?struct (\w+)', t, re.M))
    top, fields, others = set(), {}, set()
    for _, t in files:
        owner = ''
        for l in t.split('\n'):
            m = re.match(r'(?:pub )?(?:\w+ )*(?:class|struct) (\w+)', l)
            if m:
                owner = m[1]
            m = GLOBAL.match(l)
            if m and m[2] in structs:
                top.add(m[1])
            m = FIELD.match(l)
            if m and l.startswith('    ') and l[4] != ' ':
                if m[2] in structs:
                    fields.setdefault(m[1], set()).add(owner)
                else:
                    others.add(m[1])
    bad = 0
    for p, t in files:
        lines = t.split('\n')
        for i, l in enumerate(lines):
            m = LOOP.search(l)
            if not m:
                continue
            var, over = m[1], m[2].rstrip('!')
            last = over.split('.')[-1]
            if '.' not in over:
                if over not in top:
                    continue
            elif last not in fields:
                continue
            elif last in others and not any(re.search(r'\b%s\b' % o, t) for o in fields[last]):
                continue
            if re.search(r'\bpush\(%s\)' % var, body_of(lines, i, m.end() - 1)):
                bad += 1
                print('%s:%d: the loop variable `%s` over `%s` is pushed: bind it with `let` first' % (p, i + 1, var, over))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
