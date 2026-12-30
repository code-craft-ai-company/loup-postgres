#!/usr/bin/env python3
"""Fail on import cycles between modules under source/.

An import cycle makes Loup 1.36.x report type-identity errors such as "expected 'Datum', found 'Datum'"
(status/loup-asks/import-cycle-type-identity-errors.md), far from the import that caused it. Run by
tools/test.sh; exits 1 and prints one concrete cycle per strongly connected component.

    python3 -I tools/lint/import_cycles.py
"""
import os
import re
import sys
from collections import deque

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "source")
IMPORT_RE = re.compile(r"^from\s+([\w.]+)\s+import", re.M)


def module_graph(root):
    graph = {}
    for d, _, files in os.walk(root):
        for f in files:
            if not (f.endswith(".loup") or f.endswith(".lphc")):
                continue
            p = os.path.join(d, f)
            mod = os.path.relpath(p, root).rsplit(".", 1)[0].replace(os.sep, ".")
            with open(p, encoding="utf-8") as fh:
                graph[mod] = set(IMPORT_RE.findall(fh.read()))
    return graph


def components(graph):
    """Tarjan's strongly connected components with more than one module or a module that imports itself."""
    index, low, on, stack, out = {}, {}, set(), [], []
    counter = 0
    for root in graph:
        if root in index:
            continue
        work = [(root, iter(sorted(graph[root])))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            advanced = False
            for w in it:
                if w not in graph:
                    continue
                if w not in index:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(sorted(graph[w]))))
                    advanced = True
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                if len(comp) > 1 or v in graph[v]:
                    out.append(sorted(comp))
    return out


def one_cycle(graph, comp):
    cs, start = set(comp), comp[0]
    prev, q = {start: None}, deque([start])
    while q:
        u = q.popleft()
        for w in sorted(graph[u]):
            if w == start:
                path = [u]
                while prev[path[-1]] is not None:
                    path.append(prev[path[-1]])
                return list(reversed(path)) + [start]
            if w in cs and w not in prev:
                prev[w] = u
                q.append(w)
    return comp


def main():
    graph = module_graph(ROOT)
    comps = components(graph)
    for c in comps:
        print("import cycle among %d modules: %s" % (len(c), " -> ".join(one_cycle(graph, c))))
    return 1 if comps else 0


if __name__ == "__main__":
    sys.exit(main())
