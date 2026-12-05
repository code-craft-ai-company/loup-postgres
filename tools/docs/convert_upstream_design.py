#!/usr/bin/env python3
"""
convert_upstream_design.py — PostgreSQL's in-tree design documents as markdown.

Usage (python3 -I, from outside the source tree):
    convert_upstream_design.py --pg third_party/postgresql-19.0 --out specs/upstream-design

Converts every README* under src/ and contrib/ (the internal design notes: nbtree, MVCC,
locking, WAL, planner, ...) to <out>/<same path>.md, and src/backend/utils/errcodes.txt to
<out>/errcodes.md. The text is not rewritten: plain-text READMEs become markdown by blocks —
a block (lines between blank lines) with indented lines or ASCII-diagram characters becomes a
fenced code block, any other block stays prose with '<' escaped. READMEs already in markdown
are copied with a provenance header.
"""

import argparse
import os
import re
import sys

DIAGRAM = re.compile(r'(\+-{2,}|-{2,}\+|\|.*\||-->|<--|^\s*\||[┌┐└┘│─])')


def blocks(lines):
    block = []
    for line in lines:
        if line.strip():
            block.append(line)
        elif block:
            yield block
            block = []
    if block:
        yield block


def is_code(block):
    for line in block:
        if line.startswith(("\t", "  ")) or DIAGRAM.search(line):
            return True
    return False


def escape(line):
    line = line.replace("&", "&amp;").replace("<", "&lt;")
    if re.match(r'\s*#', line):          # not a markdown heading
        line = line.replace("#", "\\#", 1)
    return line


def text_to_markdown(text):
    out = []
    lines = text.expandtabs(8).splitlines()
    for block in blocks(lines):
        if is_code(block):
            fence = "````" if any("```" in line for line in block) else "```"
            out.append(fence + "text\n" + "\n".join(block) + "\n" + fence)
        else:
            out.append("\n".join(escape(line) for line in block))
    return "\n\n".join(out) + "\n"


def header(rel, title):
    return "# %s\n\n> Upstream PostgreSQL 19.0 design document `%s`, converted to markdown " \
           "without rewording (code and diagrams in fenced blocks).\n\n" % (title, rel)


def errcodes(path):
    rows = ["# SQLSTATE error codes (errcodes.txt)\n\n",
            "> Upstream PostgreSQL 19.0 `src/backend/utils/errcodes.txt` as tables. Kind: E error, W warning, "
            "S success. The condition name is the PL/pgSQL name, present only when upstream defines one.\n\n"]
    comment = []
    in_table = False
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("#"):
            comment.append(line)
            continue
        if not line.strip():
            continue
        if comment and not in_table:
            rows.append("```text\n" + "\n".join(comment) + "\n```\n\n")
        comment = []
        if line.startswith("Section:"):
            rows.append("\n## %s\n\n| SQLSTATE | Kind | Macro | Condition name |\n|---|---|---|---|\n"
                        % line[len("Section:"):].strip())
            in_table = True
            continue
        fields = line.split()
        sqlstate, kind, macro = fields[0], fields[1], fields[2]
        name = fields[3] if len(fields) > 3 else ""
        rows.append("| `%s` | %s | `%s` | %s |\n" % (sqlstate, kind, macro, "`%s`" % name if name else ""))
    return "".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pg", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    pg, out = os.path.abspath(args.pg), os.path.abspath(args.out)

    found = []
    for top in ("src", "contrib"):
        for d, dirs, files in os.walk(os.path.join(pg, top)):
            dirs.sort()
            for f in sorted(files):
                if f.startswith("README"):
                    found.append(os.path.relpath(os.path.join(d, f), pg))

    index = []
    for rel in found:
        text = open(os.path.join(pg, rel), encoding="utf-8", errors="replace").read()
        dest_rel = rel if rel.endswith(".md") else rel + ".md"
        title = os.path.dirname(rel) + "/" + os.path.basename(rel)
        if rel.endswith(".md"):
            body = header(rel, title) + text
        else:
            body = header(rel, title) + text_to_markdown(text)
        dest = os.path.join(out, dest_rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write(body)
        first = next((line.strip() for line in text.splitlines()
                      if line.strip() and not set(line.strip()) <= set("=-#*") and not line.startswith("src/")), "")
        index.append((dest_rel, rel, first[:100]))

    with open(os.path.join(out, "errcodes.md"), "w", encoding="utf-8") as fh:
        fh.write(errcodes(os.path.join(pg, "src/backend/utils/errcodes.txt")))

    lines = ["# Upstream PostgreSQL 19.0 design documents\n\n",
             "PostgreSQL keeps its internal design notes as README files next to the code they describe.\n",
             "These are those files, converted to markdown by `tools/docs/convert_upstream_design.py`\n",
             "(text unchanged). Read the one for a subsystem before implementing it in `source/`.\n",
             "License: [COPYRIGHT.md](COPYRIGHT.md).\n\n",
             "- [errcodes.md](errcodes.md) — every SQLSTATE, from `src/backend/utils/errcodes.txt`\n"]
    section = None
    for dest_rel, rel, first in index:
        area = "/".join(rel.split("/")[:2])
        if area != section:
            lines.append("\n## %s\n\n" % area)
            section = area
        lines.append("- [%s](%s)%s\n" % (rel, dest_rel, " — " + first.replace("|", "\\|") if first else ""))
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as fh:
        fh.write("".join(lines))
    print("design documents %d (+ errcodes.md, README.md)" % len(index))
    return 0


if __name__ == "__main__":
    sys.exit(main())
