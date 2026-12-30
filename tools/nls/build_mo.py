#!/usr/bin/env python3
"""Compile upstream's message translations: every po/LANG.po of third_party/postgresql-19.0 becomes
OUT/LANG/LC_MESSAGES/DOMAIN-19.mo, the files `make install` of an --enable-nls build puts into share/locale (nls.mk).

    tools/nls/build_mo.py [OUT] [--lang=LANG ...]

OUT defaults to third_party/pg-ref/share/locale, where a server run from a checkout looks (port/sharedir.loup).
OUT/DOMAIN-19.mo is the one file upstream does not have: every format in the C sources, those of elog() and errmsg_internal()
included, as its own translation. The server finds a message's format by it when the language has no translation (specs/nls.md).

OUT/places-19.mo has the formats of the server's reports by place: "file:line" of the ereport() or elog() -> the formats in
the call, separated by CR, each after a letter: T for one that upstream translates, I for the internal ones.

The .mo format is the public one of the GNU gettext manual ("The Format of GNU MO Files"). Fuzzy, obsolete and
untranslated entries are left out, as msgfmt does. The macros of <inttypes.h> (%<PRId64>) are written out for a 64-bit
platform.
"""
import os, re, struct, sys

MAJOR = "19"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ESC = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "a": "\a", "b": "\b", "f": "\f", "v": "\v", "'": "'", "?": "?"}
INTTYPES = {"32": "", "64": "l", "MAX": "l", "PTR": "l"}


def third_party():
    d = ROOT
    while True:
        if os.path.isdir(d + "/third_party/postgresql-19.0/src"):
            return d + "/third_party"
        up = os.path.dirname(d)
        if up == d:
            sys.exit("build_mo.py: third_party/postgresql-19.0 is missing (tools/fetch-upstream.sh)")
        d = up


def unquote(s):
    assert s[0] == '"' and s[-1] == '"', s
    s = s[1:-1]
    s = re.sub(r"\\x([0-9a-fA-F]{1,2})", lambda m: chr(int(m.group(1), 16)), s)
    return re.sub(r"\\([0-7]{1,3}|.)", lambda m: ESC.get(m.group(1)) or
                  (chr(int(m.group(1), 8)) if m.group(1)[0] in "01234567" else m.group(1)), s)


def write_out_macros(s):
    return re.sub(r"<PRI([diouxX])(32|64|MAX|PTR)>", lambda m: INTTYPES[m.group(2)] + m.group(1), s)


def read_po(path, known=None):
    """[(msgid, msgid_plural or None, [msgstr, ...])], the entries msgfmt would put into the catalog. All others that
    are not obsolete go into the dictionary `known`, too."""
    out = []
    entry, field, fuzzy = {}, None, False

    def finish():
        if "msgid" in entry:
            strs = [entry[k] for k in sorted((k for k in entry if k.startswith("msgstr")),
                                             key=lambda k: int(k[7:-1] or 0) if "[" in k else 0)]
            if known is not None and entry["msgid"] != "":
                plural = entry.get("msgid_plural")
                known[entry["msgid"]] = (entry["msgid"], plural, [entry["msgid"]] + ([plural] if plural else []))
            # the header entry is kept even when it is fuzzy
            if (not fuzzy or entry["msgid"] == "") and strs and all(strs):
                assert "msgctxt" not in entry
                out.append((entry["msgid"], entry.get("msgid_plural"), strs))
        entry.clear()

    raw = open(path, "rb").read()
    # every catalog is written in UTF-8 (gettext converts what is not)
    charset = re.search(rb"charset=([\w-]+)", raw).group(1).decode()
    text = raw.decode(charset).replace("charset=" + charset, "charset=UTF-8", 1)
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("#~") or line == "":
            continue
        if line.startswith("#"):
            if "msgid" in entry:
                finish()
                fuzzy = False
            if line.startswith("#,") and "fuzzy" in line:
                fuzzy = True
            continue
        if line[0] == '"':
            entry[field] += unquote(line)
            continue
        word, rest = line.split(" ", 1)
        if word in ("msgid", "msgctxt") and "msgid" in entry:
            finish()
            fuzzy = False
        field = word
        entry[field] = unquote(rest.strip())
    finish()
    return out


STRING = r'"(?:[^"\\\n]|\\.)*"'
# an argument that is string literals and <inttypes.h> macros, and the calls whose first one it can be
LITERAL = re.compile(r"(?:%s|PRI[diouxX](?:32|64|MAX|PTR))(?:\s+(?:%s|PRI[diouxX](?:32|64|MAX|PTR)))*" % (STRING, STRING))
INTERNAL = re.compile(r"(?:\belog\s*\(\s*\w+\s*,|\berr(?:msg|detail|hint|context|detail_log|context_msg)(?:_internal)?\s*\()\s*$")


CALL = re.compile(r"\b(?:ereport(?:_domain)?|errsave(?:_domain)?|ereturn(?:_domain)?|elog)\s*\(")
TOKEN = re.compile(STRING + r"|'(?:[^'\\\n]|\\.)+'|/\*.*?\*/|[()]", re.S)


def call_end(text, at):
    """The end of the call whose "(" is before `at`."""
    depth = 1
    for m in TOKEN.finditer(text, at):
        if m.group(0) == "(":
            depth += 1
        elif m.group(0) == ")":
            depth -= 1
            if depth == 0:
                return m.start()
    return len(text)


def source_formats(tp):
    """(all string literals of upstream's sources, those that are the format of a report, the server's formats by place);
    macros written out."""
    every, reports, places = set(), set(), {}
    for top in ("/postgresql-19.0/src", "/postgresql-19.0/contrib"):
        for d, dirs, files in os.walk(tp + top):
            dirs[:] = [x for x in dirs if x not in ("pgbench", "ecpg")]
            for f in files:
                if not f.endswith((".c", ".h", ".y", ".l", ".dat")):
                    continue
                text = open(d + "/" + f, encoding="utf-8", errors="replace").read()
                if f.endswith(".dat"):
                    every.update(s.replace("\\'", "'") for s in re.findall(r"'((?:[^'\\]|\\.)*)'", text))
                    continue
                found = []
                for m in LITERAL.finditer(text):
                    if '"' not in m.group(0):
                        continue
                    s = ""
                    for part in re.findall(STRING + r"|PRI\w+", m.group(0)):
                        s += unquote(part) if part[0] == '"' else INTTYPES[part[4:]] + part[3]
                    every.add(s)
                    call = INTERNAL.search(text, max(0, m.start() - 80), m.start())
                    if call:
                        reports.add(s)
                    found.append((m.start(), s, call and (call.group(0).startswith("elog") or "_internal" in call.group(0))))
                if "/bin/" in d + "/" or "/interfaces/" in d + "/":
                    continue
                for m in CALL.finditer(text):
                    end = call_end(text, m.end())
                    here = places.setdefault("%s:%d" % (f, text.count("\n", 0, m.start()) + 1), [])
                    for at, s, inside in found:
                        if m.end() <= at < end and s not in ("", "%s"):
                            here.append(("I" if inside else "T") + s)
    return every, reports, places


def write_mo(entries, path):
    rows = []
    for msgid, plural, strs in entries:
        key = write_out_macros(msgid) + ("" if plural is None else "\0" + write_out_macros(plural))
        rows.append((key.encode(), "\0".join(write_out_macros(s) for s in strs).encode()))
    rows.sort()
    n = len(rows)
    at = 28 + 16 * n
    ids, strs, data = [], [], b""
    for table, col in ((ids, 0), (strs, 1)):
        for r in rows:
            table.append(struct.pack("<II", len(r[col]), at + len(data)))
            data += r[col] + b"\0"
    head = struct.pack("<7I", 0x950412DE, 0, n, 28, 28 + 8 * n, 0, 28 + 16 * n)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(head + b"".join(ids) + b"".join(strs) + data)


def main():
    tp = third_party()
    langs = [a[7:] for a in sys.argv[1:] if a.startswith("--lang=")]
    rest = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = rest[0] if rest else tp + "/pg-ref/share/locale"
    count = 0
    every, reports, places = source_formats(tp)
    for d, _, files in sorted(os.walk(tp + "/postgresql-19.0/src")):
        if "nls.mk" not in files:
            continue
        name = re.search(r"^CATALOG_NAME\s*[:?]?=\s*(\S+)", open(d + "/nls.mk").read(), re.M).group(1)
        so = os.path.exists(d + "/Makefile") and re.search(r"^SO_MAJOR_VERSION\s*=\s*(\S+)",
                                                           open(d + "/Makefile").read(), re.M)
        # Makefile.global: a library's catalog has its major version in its name
        stem = name + (so.group(1).replace("$(MAJORVERSION)", MAJOR) if so else "")
        known = {"": ("", None, ["Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=2; plural=n != 1;\n"])}
        for lang in open(d + "/po/LINGUAS").read().split():
            entries = read_po(d + "/po/" + lang + ".po", known)
            if langs and lang not in langs:
                continue
            write_mo(entries, "%s/%s/LC_MESSAGES/%s-%s.mo" % (out, lang, stem, MAJOR))
            count += 1
        known = {k: v for k, v in known.items() if k == "" or write_out_macros(k) in every}
        if name in ("postgres", "plpgsql"):
            for s in reports:
                if s != "" and s not in known:
                    known[s] = (s, None, [s])
        write_mo(list(known.values()), "%s/%s-%s.mo" % (out, stem, MAJOR))
    rows = [("", None, ["Content-Type: text/plain; charset=UTF-8\n"])]
    write_mo(rows + [(k, None, ["\r".join(v)]) for k, v in places.items() if v], out + "/places-%s.mo" % MAJOR)
    print("build_mo.py: %d catalogs in %s" % (count, out))


if __name__ == "__main__":
    main()
