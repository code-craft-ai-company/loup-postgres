#!/usr/bin/env python3
"""Finds two ways of using what a call returns that are never released natively.

1. `f(x).field` where f returns an object of a class and the field's type is a struct: the object stays
   (`pathTarget(path).cost` left a PathTarget for every SELECT with a set-returning function).
2. `o.m(.., f(x), ..)` where m is an overridden method and f returns a list of objects: the list's elements stay
   (every by-reference argument of a PL function).
Bind the result first: `let t = f(x);`. Prints the places; exit status 1 when there are any.
"""
import collections
import os
import re
import sys

FUNC = re.compile(r'\s*(?:pub |override |safe |modifier |static )*func (\w+)\((.*)\): ([^{;]+?) *[{;]')
OFF = re.compile(r'(\w+)\((?:[^()]|\([^()]*\))*\)!?\.(\w+)\b(?!\()')


def arguments(text, at):
    """The arguments of the call whose opening parenthesis is before `at`."""
    out, depth, start, quoted = [], 0, at, False
    for i in range(at, len(text)):
        c = text[i]
        if c == '"' and text[i - 1] != '\\':
            quoted = not quoted
        if quoted:
            continue
        if c in '([{':
            depth += 1
        elif c in ')]}':
            if depth == 0:
                out.append(text[start:i].strip())
                return out
            depth -= 1
        elif c == ',' and depth == 0:
            out.append(text[start:i].strip())
            start = i + 1
    return out


def main():
    texts = {}
    structs, classes = set(), set()
    for root, _, names in os.walk('source'):
        for n in names:
            if n.endswith(('.loup', '.lphc')) and '_rows' not in n and n != 'sqlbodies.loup':
                p = os.path.join(root, n)
                texts[p] = open(p, encoding='utf-8').read()
                structs.update(re.findall(r'^(?:pub )?struct (\w+)', texts[p], re.M))
                classes.update(re.findall(r'^(?:pub )?(?:class|enum) (\w+)', texts[p], re.M))
    fields, gives, lists = set(), set(), set()
    overridden = collections.defaultdict(set)
    for t in texts.values():
        kind = None
        for l in t.split('\n'):
            m = re.match(r'(?:pub )?(class|struct) (\w+)', l)
            if m:
                kind = m.group(1)
            elif l.startswith('}'):
                kind = None
            elif kind == 'class':
                m = re.match(r'    (?:pub )?(?:let|var) (\w+): (\w+)\??(?: =|;|$)', l)
                if m and m.group(2) in structs:
                    fields.add(m.group(1))
        for m in re.finditer(r'^[^\n#]*\bfunc \w+\([^{;]*?\): [^{;\n]+[{;]', t, re.M):
            f = FUNC.match(re.sub(r'\s*\n\s*', ' ', m.group(0)))
            if not f:
                continue
            r = f.group(3)
            if r.rstrip('?') in classes:
                gives.add(f.group(1))
            e = re.match(r'list\[(\w+)\??\]$', r)
            if e and e.group(1) in classes:
                lists.add(f.group(1))
            if ' override ' in ' ' + m.group(0):
                for k, a in enumerate(arguments(f.group(2) + ')', 0)):
                    e = re.search(r': list\[(\w+)\??\]$', a)
                    if e and e.group(1) in classes:
                        overridden[f.group(1)].add(k)
    bad = 0
    for p, t in sorted(texts.items()):
        for m in OFF.finditer(t):
            if m.group(2) in fields - {'tag'} and m.group(1) in gives and '\n' not in m.group(0):
                print(f'{p}:{t.count(chr(10), 0, m.start()) + 1}: a struct read off a call: {m.group(0)}')
                bad += 1
        for m in re.finditer(r'\.(\w+)\(', t):
            if m.group(1) not in overridden:
                continue
            args = arguments(t, m.end())
            for k in overridden[m.group(1)]:
                c = re.match(r'(?:\w+\.)*(\w+)\(', args[k]) if k < len(args) else None
                if c and c.group(1) in lists:
                    print(f'{p}:{t.count(chr(10), 0, m.start()) + 1}: .{m.group(1)}({args[k]}) is passed a new list')
                    bad += 1
    print(f'off_call: {bad} finding(s)')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
