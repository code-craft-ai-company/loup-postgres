#!/usr/bin/env python3
"""Put every Loup statement on its own line (user rule, 2026-12-19): line numbers are a debugger's address for a
statement and what a stack trace names, so `if (c) { s; }` hides `s` from both.

Usage: python3 tools/lint/one_statement_per_line.py [--check] [--lines FILE:N,N,...] FILE...
  --check   report the lines that would be split (exit 1 if any) and change nothing
A line holding a non-empty block that opens and closes on it (`if (c) { s; }`), or two statements
(`a; b;`), is split: `{` ends the line, each statement gets a line, `}` gets its own line (followed by
`else`, `)` or `,` when those come next). Strings and `#` comments are left alone; `;` inside
parentheses or brackets (C-style `for` headers) does not split. --lines limits the rewrite of a file to
the given 1-based line numbers. The non-whitespace text of each rewritten line is checked unchanged.
"""
import sys


def split_line(line):
    """The line's replacement lines, or None when it is already one statement per line."""
    body = line.rstrip("\n")
    stripped = body.lstrip(" ")
    base = len(body) - len(stripped)
    if stripped.startswith("#") or not stripped:
        return None
    out = []          # finished lines (without indent)
    cur = ""          # the line being built
    depth = 0         # blocks opened on this line and still open
    parens = [0]      # paren/bracket depth per open local block (index 0: outside any)
    changed = False
    i = 0
    n = len(stripped)

    def flush():
        nonlocal cur
        if cur.strip():
            out.append((depth, cur.strip()))
        cur = ""

    def rest_is_code(j):
        k = j
        while k < n and stripped[k] == " ":
            k += 1
        return k < n and stripped[k] != "#"

    while i < n:
        c = stripped[i]
        if c == '"':
            j = i + 1
            while j < n and stripped[j] != '"':
                j += 2 if stripped[j] == "\\" else 1
            cur += stripped[i:j + 1]
            i = j + 1
            continue
        if c == "#":
            cur = cur.rstrip() + " " + stripped[i:] if cur.strip() else stripped[i:]
            i = n
            continue
        if c in "([":
            parens[-1] += 1
            cur += c
            i += 1
            continue
        if c in ")]":
            parens[-1] -= 1
            cur += c
            i += 1
            continue
        if c == "{":
            k = i + 1
            while k < n and stripped[k] == " ":
                k += 1
            if k < n and stripped[k] == "}":
                cur += stripped[i:k + 1]        # empty block stays
                i = k + 1
                continue
            if not rest_is_code(i + 1):
                cur += c                        # block continues on the next lines
                i += 1
                continue
            cur += "{"
            flush()
            depth += 1
            parens.append(0)
            changed = True
            i += 1
            continue
        if c == "}" and depth > 0:
            flush()
            depth -= 1
            parens.pop()
            cur = "}"
            i += 1
            k = i
            while k < n and stripped[k] == " ":
                k += 1
            if k < n and (stripped.startswith("else", k) or stripped[k] in "),;"):
                cur += " " if stripped.startswith("else", k) else ""
                i = k
                continue
            if rest_is_code(i):
                flush()
                i = k
            continue
        if c == ";" and parens[-1] == 0:
            cur += ";"
            i += 1
            if rest_is_code(i):
                flush()
                changed = True
                while i < n and stripped[i] == " ":
                    i += 1
            continue
        cur += c
        i += 1
    flush()
    if not changed or len(out) < 2:
        return None
    res = [" " * (base + 4 * d) + t + "\n" for (d, t) in out]
    if "".join(body.split()) != "".join("".join(r.split()) for r in res):
        raise SystemExit("text changed: " + body)
    return res


def main():
    args = sys.argv[1:]
    check = False
    only = {}
    files = []
    while args:
        a = args.pop(0)
        if a == "--check":
            check = True
        elif a == "--lines":
            f, ns = args.pop(0).rsplit(":", 1)
            only[f] = set(int(x) for x in ns.split(",") if x)
        else:
            files.append(a)
    total = 0
    for f in files:
        lines = open(f).read().splitlines(keepends=True)
        new = []
        count = 0
        for no, line in enumerate(lines, 1):
            r = None
            if f not in only or no in only[f]:
                r = split_line(line)
            if r is None:
                new.append(line)
            else:
                new.extend(r)
                count += 1
        if count:
            total += count
            print(f"{f}: {count} lines split")
            if not check:
                open(f, "w").write("".join(new))
    print(f"total {total}")
    return 1 if (check and total) else 0


if __name__ == "__main__":
    sys.exit(main())
