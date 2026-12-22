#!/usr/bin/env python3
"""Generate source/backend/utils/mb/conv_tables.loup from upstream's conversion maps
(src/backend/utils/mb/Unicode/*.map, the single-byte tables of conversion_procs/cyrillic and latin2_and_win1250,
sjis.map and the range tables of euc_tw_and_big5/big5.c).

usage: python3 -I tools/mb/gen_conv_tables.py [--check]

A character set's map is a list of lines of words. A word =B, =T or =F starts the pairs that hold both ways, only from
the character set to Unicode, or only from Unicode to it; =C starts the pairs with a combined (two code point)
character. Any other word is
  <code, hexadecimal>:<cp><cp>...       consecutive codes and their code points
  <code, hexadecimal>+<n, hexadecimal>:<cp>   n consecutive codes and as many consecutive code points
where a code point is three digits of base 64 (0-9A-Za-z-_). ASCII codes are left out: they map to themselves. The
generator reads its own output back and compares it with the radix trees, both ways.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MB = os.path.join(ROOT, "third_party", "postgresql-19.0", "src", "backend", "utils", "mb")
OUT = os.path.join(ROOT, "source", "backend", "utils", "mb", "conv_tables.loup")
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"


def read(path):
    with open(path, encoding="latin-1") as f:
        return re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)


def numbers(text):
    return [int(x, 0) for x in re.findall(r"0[xX][0-9a-fA-F]+|\b\d+\b", text)]


def body(text, name):
    m = re.search(r"\b" + re.escape(name) + r"\[\d*\](?:\[2\])?\s*=\s*\{(.*?)\};", text, re.S)
    return numbers(m.group(1))


class Tree:
    """pg_mb_radix_tree as a dictionary code -> value."""

    def __init__(self, path):
        text = read(path)
        name = re.search(r"static const pg_mb_radix_tree (\w+) =", text).group(1)
        t = body(text, name + "_table")
        h = numbers(re.search(r"pg_mb_radix_tree \w+ =\s*\{(.*?)\};", text, re.S).group(1).split("table,", 1)[1]
                    .replace("NULL,", ""))
        self.map = {}
        pos = 0
        for n in (1, 2, 3, 4):
            root, bounds = h[pos], h[pos + 1:pos + 1 + 2 * n]
            pos += 1 + 2 * n
            if root:
                self.walk(t, root, bounds, 0, n)

    def walk(self, t, base, bounds, prefix, left):
        lo, hi = bounds[0], bounds[1]
        for b in range(lo, hi + 1):
            v = t[base + b - lo]
            if not v:
                continue
            if left == 1:
                self.map[prefix << 8 | b] = v
            else:
                self.walk(t, v, bounds[2:], prefix << 8 | b, left - 1)


def cp_of(word):
    b = word.to_bytes((word.bit_length() + 7) // 8, "big")
    s = b.decode("utf-8")
    assert len(s) == 1
    return ord(s)


def enc(cp):
    assert cp < 1 << 18
    return DIGITS[cp >> 12] + DIGITS[cp >> 6 & 63] + DIGITS[cp & 63]


def words_of(pairs):
    out, items, i = [], sorted(pairs), 0
    while i < len(items):
        j = i
        while j + 1 < len(items) and items[j + 1][0] == items[j][0] + 1 and items[j + 1][1] == items[j][1] + 1:
            j += 1
        if j - i >= 3:
            out.append("%x+%x:%s" % (items[i][0], j - i + 1, enc(items[i][1])))
            i = j + 1
            continue
        k = i
        s = ""
        while k < len(items) and items[k][0] == items[i][0] + k - i and k - i < 32:
            r = k
            while r + 1 < len(items) and items[r + 1][0] == items[r][0] + 1 and items[r + 1][1] == items[r][1] + 1:
                r += 1
            if r - k >= 3:
                break
            s += enc(items[k][1])
            k += 1
        out.append("%x:%s" % (items[i][0], s))
        i = k
    return out


def decode(words):
    to, frm, comb, sec = {}, {}, {}, ""
    val = lambda s: DIGITS.index(s[0]) << 12 | DIGITS.index(s[1]) << 6 | DIGITS.index(s[2])
    for w in words:
        if w[0] == "=":
            sec = w[1]
            continue
        k, v = w.split(":")
        if sec == "C":
            comb[int(k, 16)] = (val(v[:3]), val(v[3:]))
            continue
        if "+" in k:
            k, n = k.split("+")
            seq = [(int(k, 16) + i, val(v) + i) for i in range(int(n, 16))]
        else:
            seq = [(int(k, 16) + i, val(v[3 * i:3 * i + 3])) for i in range(len(v) // 3)]
        for c, u in seq:
            if sec in "BT":
                to[c] = u
            if sec in "BF":
                frm[u] = c
    return to, frm, comb


def lines_of(words, width=106):
    out, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w) if cur else w
    if cur:
        out.append(cur)
    return out


def func(name, doc, lines):
    return "## %s\npub func %s(): list[string] {\n    return [\n%s\n    ];\n}\n" % (
        doc, name, ",\n".join('        "%s"' % l for l in lines))


def charset(name):
    base = os.path.join(MB, "Unicode")
    to = {c: cp_of(u) for c, u in Tree(os.path.join(base, name + "_to_utf8.map")).map.items() if c >= 0x80}
    frm = {cp_of(u): c for u, c in Tree(os.path.join(base, "utf8_to_" + name + ".map")).map.items() if u >= 0x80}
    both = [(c, u) for c, u in to.items() if frm.get(u) == c]
    tonly = [(c, u) for c, u in to.items() if frm.get(u) != c]
    fonly = [(c, u) for u, c in frm.items() if to.get(c) != u]
    words = ["=B"] + words_of(both)
    if tonly:
        words += ["=T"] + words_of(tonly)
    # several code points may go to one code: words of one pair each where the code repeats
    if fonly:
        words.append("=F")
        seen = {}
        for c, u in sorted(fonly):
            seen.setdefault(c, []).append(u)
        words += words_of([(c, us[0]) for c, us in seen.items()])
        words += ["%x:%s" % (c, enc(u)) for c, us in sorted(seen.items()) for u in us[1:]]
    comb = {}
    lt = read(os.path.join(base, name + "_to_utf8.map"))
    if "combined" in lt:
        up = name.upper()
        l2u = body(lt, "LUmap%s_combined" % up)
        u2l = body(read(os.path.join(base, "utf8_to_" + name + ".map")), "ULmap%s_combined" % up)
        comb = {l2u[i]: (cp_of(l2u[i + 1]), cp_of(l2u[i + 2])) for i in range(0, len(l2u), 3)}
        back = {(cp_of(u2l[i]), cp_of(u2l[i + 1])): u2l[i + 2] for i in range(0, len(u2l), 3)}
        assert {v: k for k, v in comb.items()} == back
        words += ["=C"] + ["%x:%s%s" % (c, enc(a), enc(b)) for c, (a, b) in sorted(comb.items())]
    assert decode(words) == (to, frm, comb), name
    return words


def generate():
    names = sorted(os.path.basename(p)[:-len("_to_utf8.map")]
                   for p in glob.glob(os.path.join(MB, "Unicode", "*_to_utf8.map")))
    out = ["@mode(host.dual)\n\n"
           "# GENERATED by tools/mb/gen_conv_tables.py from PostgreSQL 19.0's src/backend/utils/mb (Unicode/*.map and\n"
           "# conversion_procs). DO NOT EDIT. Regenerate: python3 -I tools/mb/gen_conv_tables.py   (stale check: --check)\n"
           "# The format is described there; backend.utils.mb.conv reads it.\n\n"]
    for n in names:
        out.append(func("convMap_" + n, "Unicode/%s_to_utf8.map and utf8_to_%s.map." % (n, n),
                        lines_of(charset(n))) + "\n")
    out.append("## The map of the character set `name` (the stem of its .map files), an empty list for none.\n"
               "pub func convMapLines(name: string): list[string] {\n")
    for n in names:
        out.append('    if (name == "%s") { return convMap_%s(); }\n' % (n, n))
    out.append("    return [];\n}\n\n")
    tabs = []
    for f in ("cyrillic/cyrillic.c", "latin2_and_win1250/latin2_and_win1250.c"):
        text = read(os.path.join(MB, "conversion_procs", f))
        for name in re.findall(r"static const unsigned char (\w+)\[\]", text):
            v = body(text, name)
            assert len(v) == 128, (name, len(v))
            tabs.append((name, "".join("%02x" % x for x in v)))
    out.append("## The table of a conversion between two single-byte encodings (local2local): the target of bytes 80 to ff, two\n"
               "## hexadecimal digits each, 00 for none.\npub func singleByteTable(name: string): string {\n")
    for name, h in tabs:
        out.append('    if (name == "%s") {\n        return "%s" +\n            "%s" +\n            "%s";\n    }\n' % (
            name, h[:88], h[88:176], h[176:]))
    out.append('    return "";\n}\n\n')
    v = body(read(os.path.join(MB, "conversion_procs", "euc_jp_and_sjis", "sjis.map")), "ibmkanji")
    assert v[-3:-1] == [0xffff, 0xffff] or v[-3] == 0xffff
    out.append(func("ibmKanji", "sjis.map: nec, sjis and euc codes of the IBM kanji (the end marker left out).",
                    lines_of(["%x:%x:%x" % tuple(v[i:i + 3]) for i in range(0, len(v) - 3, 3)])) + "\n")
    big5 = read(os.path.join(MB, "conversion_procs", "euc_tw_and_big5", "big5.c"))
    big5 = re.sub(r"sizeof\(", "", big5)
    for name in ("big5Level1ToCnsPlane1", "cnsPlane1ToBig5Level1", "big5Level2ToCnsPlane2", "cnsPlane2ToBig5Level2"):
        t = body(big5, name)
        out.append(func(name, "big5.c: ranges, first code and its counterpart (0: no mapping).",
                        lines_of(["%x:%x" % (t[i], t[i + 1]) for i in range(0, len(t), 2)])) + "\n")
    return "".join(out).rstrip("\n") + "\n"


def main():
    text = generate()
    if "--check" in sys.argv[1:]:
        with open(OUT, encoding="utf-8") as f:
            if f.read() != text:
                sys.exit("source/backend/utils/mb/conv_tables.loup is stale: run tools/mb/gen_conv_tables.py")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print("%s: %d bytes" % (os.path.relpath(OUT, ROOT), len(text)))


main()
