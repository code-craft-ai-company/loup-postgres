#!/usr/bin/env python3
"""
The upstream test_regex corpus (src/test/modules/test_regex: 742 cases) as data for the regex engine
(roadmap E09.6). test_regex() is a C test module the server does not install, so its expected outputs are the
ground truth: every `select * from test_regex(pattern, string, flags)` of test_regex.sql / test_regex_utf8.sql
is paired with the rows (or the ERROR) that expected/test_regex.out / test_regex_utf8.out record for it.

    python3 -I tests/harness/tools/gen_test_regex.py            # rewrite the data files and the runner
    python3 -I tests/harness/tools/gen_test_regex.py --check    # exit 1 if they are out of date

Output: tests/unit/regex/data/test_regex.txt, test_regex_utf8.txt, and the runner
tests/unit/regex/generated_test_regex_test.lpscr (the native runner tools/regex/check reads the same files).
Data lines, fields separated by TAB, with backslash, TAB, CR and newline escaped as \\\\, \\t, \\r, \\n:

    pattern  string  flags  rows  <row>...      (one field per result row: its psql cell text, lines joined by \\n)
    pattern  string  flags  error  <message>

A cell is compared line by line with trailing blanks dropped (psql pads multi-line cells). Statements with a
COLLATE clause need a collation this server does not have (E09.20) and are left out; the other statements of the
files (substring(), regexp_split_to_array()) are in the SQL-level corpus (diff_regex.py).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
UPSTREAM = os.path.join(ROOT, "tests", "upstream", "src", "test", "modules", "test_regex")
OUTDIR = os.path.join(ROOT, "tests", "unit", "regex")


def split_statements(sql):
    """The statements of a SQL script: (text, start offset, end offset), comments and psql meta lines skipped."""
    out = []
    i = 0
    n = len(sql)
    start = None
    while i < n:
        c = sql[i]
        if start is None:
            if c.isspace():
                i += 1
                continue
            if sql.startswith("--", i):
                j = sql.find("\n", i)
                i = n if j < 0 else j + 1
                continue
            if sql.startswith("/*", i):
                i = sql.find("*/", i) + 2
                continue
            if c == "\\":
                j = sql.find("\n", i)
                i = n if j < 0 else j + 1
                continue
            start = i
        if sql.startswith("--", i):
            j = sql.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if c == "'":
            j = i + 1
            while True:
                if sql[j] == "'" and j + 1 < n and sql[j + 1] == "'":
                    j += 2
                    continue
                if sql[j] == "\\" and i > 0 and sql[i - 1] in "eE":
                    j += 2
                    continue
                if sql[j] == "'":
                    break
                j += 1
            i = j + 1
            continue
        if sql.startswith("$$", i):
            i = sql.find("$$", i + 2) + 2
            continue
        if c == "\\":
            # a psql meta-command (\gset) ends the statement; skip to the end of its line
            out.append((sql[start:i], start, i))
            start = None
            j = sql.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if c == ";":
            out.append((sql[start:i + 1], start, i + 1))
            start = None
        i += 1
    return out


def parse_literal(s, i):
    """A SQL string literal at s[i:] ('...', E'...', $$...$$): (value, next offset)."""
    if s.startswith("$$", i):
        j = s.find("$$", i + 2)
        return s[i + 2:j], j + 2
    esc = False
    if s[i] in "eE" and s[i + 1] == "'":
        esc = True
        i += 1
    assert s[i] == "'", s[i:i + 20]
    i += 1
    buf = []
    while True:
        c = s[i]
        if c == "'":
            if i + 1 < len(s) and s[i + 1] == "'":
                buf.append("'")
                i += 2
                continue
            return "".join(buf), i + 1
        if esc and c == "\\":
            d = s[i + 1]
            simple = {"b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
            if d in simple:
                buf.append(simple[d])
                i += 2
            elif d in "01234567":
                j = i + 1
                while j < i + 4 and s[j] in "01234567":
                    j += 1
                buf.append(chr(int(s[i + 1:j], 8)))
                i = j
            elif d == "x":
                j = i + 2
                while j < i + 4 and s[j] in "0123456789abcdefABCDEF":
                    j += 1
                buf.append(chr(int(s[i + 2:j], 16)))
                i = j
            elif d == "u":
                buf.append(chr(int(s[i + 2:i + 6], 16)))
                i += 6
            elif d == "U":
                buf.append(chr(int(s[i + 2:i + 10], 16)))
                i += 10
            else:
                buf.append(d)
                i += 2
            continue
        buf.append(c)
        i += 1


def parse_args(text):
    """The literal arguments of `select * from test_regex(a, b, c);`, or None for another form."""
    head = "select * from test_regex("
    if not text.startswith(head) or "COLLATE" in text:
        return None
    i = len(head)
    args = []
    while True:
        while text[i].isspace():
            i += 1
        if text.startswith("repeat(", i):
            v, i = parse_literal(text, i + len("repeat("))
            j = text.index(")", i)
            v = v * int(text[i:j].strip(" ,"))
            i = j + 1
        else:
            v, i = parse_literal(text, i)
        args.append(v)
        while text[i].isspace():
            i += 1
        if text[i] == ",":
            i += 1
            continue
        if text[i] == ")":
            break
        return None
    return args if len(args) == 3 else None


def parse_output(block):
    """The result of one statement from its expected-output text: ("rows", [cell...]) or ("error", message)."""
    lines = block.split("\n")
    for k, line in enumerate(lines):
        if line.startswith("ERROR:  "):
            return ("error", line[len("ERROR:  "):])
        if line.strip() == "test_regex" and k + 1 < len(lines) and set(lines[k + 1]) == {"-"}:
            width = len(lines[k + 1])
            cells = []
            cur = []
            j = k + 2
            while not lines[j].startswith("("):
                row = lines[j]
                if row.endswith("+") and len(row) == width:
                    cur.append(row[1:width - 1].rstrip())
                else:
                    cur.append(row[1:].rstrip())
                    cells.append("\n".join(cur))
                    cur = []
                j += 1
            return ("rows", cells)
    raise ValueError("no result in block: " + block[:200])


# The cases that take tens of milliseconds natively (seconds interpreted): data/test_regex_heavy.txt, which only the
# native runner (tools/regex/check.sh) runs. Matched on the start of the pattern.
HEAVY = ["x*y*z*x*y*z*", "\n\t^TETRA_MODE_CMD", "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789(\\Y\\Y)+",
         "^MRK:client1:", "^abcd*(((((^(a c(e?d)a+|)+|)+|)+|)+|a)+|)", "a^(^)bcd*xy(((((($a+|)+|)+|)+$|)+|)+|)^$"]


def is_heavy(pattern):
    return any(pattern.startswith(h) for h in HEAVY)


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def corpus(name):
    sql = open(os.path.join(UPSTREAM, "sql", name + ".sql"), encoding="utf-8").read()
    out = open(os.path.join(UPSTREAM, "expected", name + ".out"), encoding="utf-8").read()
    stmts = split_statements(sql)
    pos = 0
    located = []
    for text, _s, _e in stmts:
        if "test_regex(" not in text:
            continue
        at = out.find(text, pos)
        if at < 0:
            raise ValueError("statement not echoed: " + text[:80])
        located.append((text, at, at + len(text)))
        pos = at + len(text)
    lines = []
    heavy = []
    skipped = 0
    for k, (text, _at, end) in enumerate(located):
        nxt = located[k + 1][1] if k + 1 < len(located) else len(out)
        args = parse_args(text)
        if args is None:
            if "test_regex(" in text:
                skipped += 1
            continue
        kind, payload = parse_output(out[end:nxt])
        fields = [esc(a) for a in args] + [kind]
        if kind == "rows":
            fields += [esc(c) for c in payload]
        else:
            fields.append(esc(payload))
        (heavy if is_heavy(args[0]) else lines).append("\t".join(fields))
    return lines, heavy, skipped


RUNNER = r'''@mode(host.scripted)

# GENERATED by tests/harness/tools/gen_test_regex.py: runs data/test_regex.txt and data/test_regex_utf8.txt (the
# cases of upstream's src/test/modules/test_regex with their expected outputs) through the test_regex() port.
# Regenerate; do not edit. The native runner tools/regex/check runs the same files (tools/regex/check.sh).

from debug.assert import (expectEq, expect);
from test.modules.test_regex.test_regex import (test_regex_outcome);

# The test runs from a temporary copy, so find the data through LOUPPATH (<repo>/source, tools/env.sh).
func dataText(name: string): string {
    let lp = runtime.env("LOUPPATH") ?? "";
    for (root in lp.split(":")) {
        try {
            return runtime.fs().readText(root + "/../tests/unit/regex/data/" + name);
        } catch (Exception as e) {
            continue;
        }
    }
    return "";
}

func unesc(s: string): string {
    if (s.indexOf("\\") < 0) { return s; }
    var out: list[int] = [];
    var i = 0;
    let n = s.byteLength();
    while (i < n) {
        let c = s.byteAt(i);
        if (c == 92 and i + 1 < n) {
            let d = s.byteAt(i + 1);
            if (d == 116) {
                out.push(9);
            } else if (d == 110) {
                out.push(10);
            } else if (d == 114) {
                out.push(13);
            } else {
                out.push(d);
            }
            i = i + 2;
        } else {
            out.push(c);
            i = i + 1;
        }
    }
    return bytesFromInts(out).toString();
}

func runFile(name: string): int {
    let text = dataText(name);
    expect(text != "", "data/" + name + " not found");
    var failures = 0;
    var n = 0;
    var lineno = 0;
    for (line in text.split("\n")) {
        lineno = lineno + 1;
        if (line == "") { continue; }
        let f = line.split("\t");
        n = n + 1;
        let got = test_regex_outcome(unesc(f[0]), unesc(f[1]), unesc(f[2]));
        var want: list[string] = [f[3]];
        for (var k = 4; k < f.length(); k = k + 1) { want.push(unesc(f[k])); }
        if (got != want.join("\t")) {
            failures = failures + 1;
            if (failures <= 20) { println(name + ":" + lineno.to_string() + " want " + want.join("\t") + "\n   got " + got); }
        }
    }
    expect(n > 0, "no cases in " + name);
    return failures;
}

func test_test_regex() {
    expectEq(runFile("test_regex.txt"), 0, "test_regex.txt mismatches");
}

func test_test_regex_utf8() {
    expectEq(runFile("test_regex_utf8.txt"), 0, "test_regex_utf8.txt mismatches");
}
'''


def main():
    check = "--check" in sys.argv
    outputs = {}
    total = 0
    allheavy = []
    for name in ("test_regex", "test_regex_utf8"):
        lines, heavy, skipped = corpus(name)
        total += len(lines) + len(heavy)
        allheavy += heavy
        outputs[os.path.join(OUTDIR, "data", name + ".txt")] = "\n".join(lines) + "\n"
        print("%s: %d cases, %d heavy ones (%d with COLLATE left out)" % (name, len(lines), len(heavy), skipped),
              file=sys.stderr)
    outputs[os.path.join(OUTDIR, "data", "test_regex_heavy.txt")] = "\n".join(allheavy) + "\n"
    outputs[os.path.join(OUTDIR, "generated_test_regex_test.lpscr")] = RUNNER
    stale = []
    for path, text in outputs.items():
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if old != text:
            stale.append(path)
            if not check:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
    if check and stale:
        print("out of date: " + ", ".join(stale), file=sys.stderr)
        sys.exit(1)
    print("%d cases" % total, file=sys.stderr)


if __name__ == "__main__":
    main()
