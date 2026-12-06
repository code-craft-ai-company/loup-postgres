#!/usr/bin/env python3
"""
Differential corpus for the regular-expression functions (regexp.c, with replace_text_regexp of varlena.c), SIMILAR
TO's escape conversion and LIKE / ILIKE (like.c, like_match.c): roadmap E09.6. Every case calls one built-in, named
by its SQL signature, on literal arguments through a reference PostgreSQL 19.0 server and records the result's
output text (all rows for a set-returning function) or the error's SQLSTATE, upstream location, message, DETAIL and
HINT. The reference cluster must be `initdb -A trust -U postgres --no-locale -E UTF8` (the default collation is C,
which is the only regex locale here):

    python3 -I tests/harness/tools/diff_regex.py --port 55210 [--quiet]

writes tests/unit/regex/data/regexp_<group>.txt and the runners tests/unit/regex/generated_regexp_<group>_test.lpscr;
tools/regex/check.sh runs the same files natively. Data lines (format of source/test/modules/test_regex/fmgr_cases.loup):

    prosrc <TAB> kind <TAB> arg... <TAB> = <TAB> expected

The cases include the table-free regex / LIKE / SIMILAR expressions of the regress tests regex.sql and strings.sql.
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diff_types import Conn, error_fields  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUTDIR = os.path.join(ROOT, "tests", "unit", "regex")
RS = "\x1e"

# ---------------------------------------------------------------- values

SUBJECTS = ["", "abc", "ABC", "aBc dEf", "foo bar baz", "foobarbequebaz", "a\nb\nc", "hello world hello",
            "Ünïcödé straße ÄÖÜ", "the quick brown fox jumps over the lazy dog", "123-456-7890 x 42", "a.b*c+d?",
            "aaa", "tab\there", "😀 emoji 😀"]
PATTERNS = ["", "a", "^a", "c$", "b+", "[a-c]+", "(a)(b)?", "\\w+", "\\s", "(?i)ABC", "[[:upper:]]+", "a|b|c",
            "(foo|bar)+", "(.)\\1", "\\d+", "é", ".", "^$", "\\y\\w", "(?=b)", "a{2,}", "[^a ]+", "(\\w+) (\\w+)",
            "o(?!x)", "(?<=o)\\w", "\\Ma", "(?:ab|a)(c|bcd)?", "(?n)(a)(b)", "***=a.b", "***:(?x) a b c",
            "[[:<:]]b", "\\mfox\\M", "ä|Ü", "[[.hyphen.]]", "[[=a=]]", "\\u00e9", "\\x41", "(?b)a\\{2\\}", "(?e)a+?",
            "(?q)a.b", "😀", "[😀-😂]", "x*", "(a*)*b",
            # errors
            "(", ")", "a**", "[z-a]", "\\", "a{3,2}", "\\8", "(?z)", "[[:foo:]]", "[a", "a{1", "*a", "a{256}",
            "(?<=a(b))", "\\p", "[[.foo.]]", "\\x7fffffff", "(a)\\2"]
FLAGS = ["", "i", "g", "gi", "c", "n", "m", "p", "w", "s", "x", "b", "e", "q", "t", "ig", "z", "é", "1"]
NAMES = ["", "abc", "pg_catalog", "Ünïcödé"]

REPLACEMENTS = ["X", "", "\\&", "<\\1>", "\\\\", "\\2\\1", "a\\b", "\\", "\\9", "[\\0]", "é"]

SIMILAR = ["", "%", "_bcd%", "a%g", "a#\"%#\"g", "a#\"(b_d)#\"%", "a|b#\"%#\"g", "a*#\"%#\"g*#\"x", "[a-c]%", "(ab)+",
           "a.b", "a\\.b", "^a$", "a{2}", "[^x]%", "a%[]]", "[[:alpha:]]%", "\\%", "a\\_b", "é%", "#\"%",
           "[\\]%", "x[^]a]y", "(a|b)*c", "?+", "a\"b"]
ESCAPES = [None, "", "#", "\\", "##", "é", "%", "_"]

LIKE_SUBJECTS = ["", "hawkeye", "indio", "h%", "h%wkeye", "h%awkeye", "i_dio", "maca", "ma%a", "bear", "be_r",
                 "ABC", "abc", "Ünï", "ünï", "a\\b", "%", "_", "a\nb", "straße", "😀x", "aaaaaaaaaaaaaaaaaaab"]
LIKE_PATTERNS = ["", "%", "_", "h%", "H%", "indio%", "h%eye", "_ndio", "in__o", "in_o", "h#%", "h#%%", "h#%a%k%e",
                 "i$_d_o", "i$_nd_o", "i$_d%o", "m%aca", "m%a%%a", "b_ear", "b_e__r", "__e__r", "abc", "ABC",
                 "a%", "%c", "%b%", "a\\%", "a\\\\b", "a\\", "%\\", "ü%", "Ü%", "_nï", "%ß%", "😀_", "%%%%a%%%%b",
                 "a%a%a%a%b", "\\_", "\\x", "a%\\"]
LIKE_ESCAPES = ["", "#", "$", "%", "_", "\\", "##", "é"]


def case(sig, args, kind=None):
    return {"sig": sig, "args": args, "kind": kind}


def regexp_ops():
    out = []
    for p in PATTERNS:
        for s in SUBJECTS:
            out.append(case("textregexeq(text,text)", [s, p]))
            out.append(case("texticregexeq(text,text)", [s, p]))
        for s in SUBJECTS[:5]:
            out.append(case("textregexne(text,text)", [s, p]))
            out.append(case("texticregexne(text,text)", [s, p]))
        for n in NAMES:
            out.append(case("nameregexeq(name,text)", [n, p]))
            out.append(case("nameregexne(name,text)", [n, p]))
            out.append(case("nameicregexeq(name,text)", [n, p]))
            out.append(case("nameicregexne(name,text)", [n, p]))
        out.append(case("bpcharregexeq(bpchar,text)", ["abc  ", p]))
        out.append(case("bpcharicregexne(bpchar,text)", ["ABC", p]))
    return out


def regexp_match():
    out = []
    for p in PATTERNS:
        for s in SUBJECTS:
            out.append(case("substring(text,text)", [s, p]))
            out.append(case("regexp_match(text,text)", [s, p]))
            out.append(case("regexp_matches(text,text,text)", [s, p, "g"], "set:a"))
        for f in FLAGS:
            out.append(case("regexp_match(text,text,text)", ["foo Bar baz\nBAR", p, f]))
            out.append(case("regexp_matches(text,text,text)", ["foo Bar baz\nBAR", p, f], "set:a"))
        out.append(case("regexp_matches(text,text)", ["foobarbequebaz", p], "set:a"))
    return out


def regexp_replace():
    out = []
    for p in PATTERNS:
        for r in REPLACEMENTS:
            out.append(case("regexp_replace(text,text,text)", ["foobarbaz abc", p, r]))
            out.append(case("regexp_replace(text,text,text,text)", ["foobarbaz Abc", p, r, "gi"]))
        for f in FLAGS:
            out.append(case("regexp_replace(text,text,text,text)", ["a.b*c ABC\nabc", p, "<\\&>", f]))
        for start in (-1, 0, 1, 3, 100):
            for n in (-1, 0, 1, 2, 5):
                out.append(case("regexp_replace(text,text,text,int4,int4,text)", ["abcabcABC", p, "#", start, n, "i"]))
            out.append(case("regexp_replace(text,text,text,int4)", ["abcabcABC", p, "#", start]))
        out.append(case("regexp_replace(text,text,text,int4,int4)", ["abcabcABC", p, "#", 2, 2]))
    return out


def regexp_misc():
    out = []
    for p in PATTERNS:
        for s in SUBJECTS[::2]:
            out.append(case("regexp_count(text,text)", [s, p]))
            out.append(case("regexp_instr(text,text)", [s, p]))
            out.append(case("regexp_substr(text,text)", [s, p]))
            out.append(case("regexp_like(text,text)", [s, p]))
            out.append(case("regexp_split_to_array(text,text)", [s, p]))
            out.append(case("regexp_split_to_table(text,text)", [s, p], "set:s"))
        for f in FLAGS:
            out.append(case("regexp_count(text,text,int4,text)", ["abcABCabc", p, 2, f]))
            out.append(case("regexp_like(text,text,text)", ["abc\nABC", p, f]))
            out.append(case("regexp_split_to_array(text,text,text)", ["aBc abc\nABC", p, f]))
            out.append(case("regexp_split_to_table(text,text,text)", ["aBc abc\nABC", p, f], "set:s"))
        for start in (-1, 0, 1, 4, 50):
            out.append(case("regexp_count(text,text,int4)", ["abcabcabc", p, start]))
            out.append(case("regexp_instr(text,text,int4)", ["abcabcabc", p, start]))
            out.append(case("regexp_substr(text,text,int4)", ["abcabcabc", p, start]))
        for n in (-1, 0, 1, 2, 3):
            out.append(case("regexp_instr(text,text,int4,int4)", ["abcabcabc", p, 1, n]))
            out.append(case("regexp_substr(text,text,int4,int4)", ["abcabcabc", p, 1, n]))
            for endopt in (-1, 0, 1, 2):
                out.append(case("regexp_instr(text,text,int4,int4,int4)", ["abcabcabc", p, 1, n, endopt]))
        for sub in (-1, 0, 1, 2, 3):
            out.append(case("regexp_instr(text,text,int4,int4,int4,text,int4)", ["abcabcabc", p, 1, 1, 1, "i", sub]))
            out.append(case("regexp_substr(text,text,int4,int4,text,int4)", ["abcabcabc", p, 1, 2, "", sub]))
        out.append(case("regexp_instr(text,text,int4,int4,int4,text)", ["abcABC", p, 1, 2, 0, "ig"]))
        out.append(case("regexp_substr(text,text,int4,int4,text)", ["abcABC", p, 1, 1, "c"]))
    return out


def similar():
    out = []
    for p in SIMILAR:
        out.append(case("similar_to_escape(text)", [p]))
        for e in ESCAPES:
            if e is None:
                out.append(case("similar_escape(text,text)", [p, None]))
            else:
                out.append(case("similar_to_escape(text,text)", [p, e]))
                out.append(case("similar_escape(text,text)", [p, e]))
    out.append(case("similar_escape(text,text)", [None, "#"]))
    return out


def like():
    out = []
    for p in LIKE_PATTERNS:
        for s in LIKE_SUBJECTS:
            out.append(case("textlike(text,text)", [s, p]))
            out.append(case("texticlike(text,text)", [s, p]))
        for s in LIKE_SUBJECTS[::3]:
            out.append(case("textnlike(text,text)", [s, p]))
            out.append(case("texticnlike(text,text)", [s, p]))
            out.append(case("bytealike(bytea,bytea)", [s.encode().hex(), p.encode().hex()]))
            out.append(case("byteanlike(bytea,bytea)", [s.encode().hex(), p.encode().hex()]))
        for n in NAMES + ["hawkeye"]:
            out.append(case("namelike(name,text)", [n, p]))
            out.append(case("namenlike(name,text)", [n, p]))
            out.append(case("nameiclike(name,text)", [n, p]))
            out.append(case("nameicnlike(name,text)", [n, p]))
        out.append(case("bpcharlike(bpchar,text)", ["abc  ", p]))
        out.append(case("bpchariclike(bpchar,text)", ["ABC", p]))
        for e in LIKE_ESCAPES:
            out.append(case("like_escape(text,text)", [p, e]))
            out.append(case("like_escape(bytea,bytea)", [p.encode().hex(), e.encode().hex()]))
    return out


# The table-free regex / SIMILAR / LIKE expressions of the regress tests (regex.sql, strings.sql).
def regress():
    re_ = "textregexeq(text,text)"
    out = []
    for s, p in [("bbbbb", "^([bc])\\1*$"), ("ccc", "^([bc])\\1*$"), ("xxx", "^([bc])\\1*$"), ("bbc", "^([bc])\\1*$"),
                 ("b", "^([bc])\\1*$"), ("abc abc abc", "^(\\w+)( \\1)+$"), ("abc abd abc", "^(\\w+)( \\1)+$"),
                 ("abc abc abd", "^(\\w+)( \\1)+$"), ("abc abc abc", "^(.+)( \\1)+$"), ("abc abd abc", "^(.+)( \\1)+$"),
                 ("abc abc abd", "^(.+)( \\1)+$"), ("xz", "x(?=[xy])"), ("xy", "x(?=[xy])"), ("xz", "x(?![xy])"),
                 ("xy", "x(?![xy])"), ("x", "x(?![xy])"), ("xyy", "(?<=[xy])yy+"), ("zyy", "(?<=[xy])yy+"),
                 ("xyy", "(?<![xy])yy+"), ("zyy", "(?<![xy])yy+"), ("a", "($|^)*"), ("a", "(^)+^"), ("a", "$($$)+"),
                 ("a", "($^)+"), ("a", "(^$)*"), ("aa bb cc", "(^(?!aa))+"), ("aa x", "(^(?!aa)(?!bb)(?!cc))+"),
                 ("bb x", "(^(?!aa)(?!bb)(?!cc))+"), ("cc x", "(^(?!aa)(?!bb)(?!cc))+"),
                 ("dd x", "(^(?!aa)(?!bb)(?!cc))+"), ("a", "((((((a)*)*)*)*)*)*"), ("a", "((((((a+|)+|)+|)+|)+|)+|)"),
                 ("x", "abcd(\\m)+xyz"), ("a", "^abcd*(((((^(a c(e?d)a+|)+|)+|)+|)+|a)+|)"),
                 ("x", "a^(^)bcd*xy(((((($a+|)+|)+|)+$|)+|)+|)^$"), ("x", "xyz(\\Y\\Y)+"), ("x", "x|(?:\\M)+"),
                 ("Programmer", "(\\w).*?\\1"), ("a", "$()|^\\1"), ("a", ".. ()|\\1"), ("a", "()*\\1"), ("a", "()+\\1"),
                 ("xxx", "(.){0}(\\1)"), ("xxx", "((.)){0}(\\2)"), ("xyz", "((.)){0}(\\2){0}"),
                 ("abcdef", "^(.)\\1|\\1."), ("abadef", "^((.)\\2|..)\\2"), ("xyz", "x(\\w)(?=\\1)"),
                 ("xyz", "x(\\w)(?=(\\1))"), ("a", "\\x7fffffff"), ("x", "x" * 1 + "*y*z*" * 0)]:
        out.append(case(re_, [s, p]))
    for s, p in [("asd TO foo", " TO (([a-z0-9._]+|\"([^\"]+|\"\")+\")+)"), ("a", "((a))+"), ("a", "((a)+)")]:
        out.append(case("substring(text,text)", [s, p]))
    for args in [("abc", ""), ("abc", "bc"), ("abc", "d"), ("xy", ".|..."), ("xyz", ".|..."), ("xy", ".*"),
                 ("fooba", "(?:..)*"), ("xyz", "." * 260), ("foo", "(?:.|){99}")]:
        out.append(case("regexp_match(text,text)", list(args)))
    for args in [("abc", "(B)(c)", "i"), ("abc", "Bd", "ig")]:
        out.append(case("regexp_match(text,text,text)", list(args)))
    for s, p in [("ab", "a(?=b)b*"), ("a", "a(?=b)b*"), ("abc", "a(?=b)b*(?=c)c*"), ("ab", "a(?=b)b*(?=c)c*"),
                 ("ab", "a(?!b)b*"), ("a", "a(?!b)b*"), ("b", "(?=b)b"), ("a", "(?=b)b"), ("abb", "(?<=a)b*"),
                 ("a", "a(?<=a)b*"), ("abc", "a(?<=a)b*(?<=b)c*"), ("ab", "a(?<=a)b*(?<=b)c*"), ("ab", "a*(?<!a)b*"),
                 ("ab", "a*(?<!a)b+"), ("b", "a*(?<!a)b+"), ("a", "a(?<!a)b*"), ("b", "(?<=b)b"),
                 ("foobar", "(?<=f)b+"), ("foobar", "(?<=foo)b+"), ("foobar", "(?<=oo)b+"),
                 ("foo/bar/baz", "^([^/]+?)(?:/([^/]+?))(?:/([^/]+?))?$"), ("llmmmfff", "^(l*)(.*)(f*)$"),
                 ("llmmmfff", "^(l*){1,1}(.*)(f*)$"), ("llmmmfff", "^(l*){1,1}?(.*)(f*)$"),
                 ("llmmmfff", "^(l*){1,1}?(.*){1,1}?(f*)$"), ("llmmmfff", "^(l*?)(.*)(f*)$"),
                 ("llmmmfff", "^(l*?){1,1}(.*)(f*)$"), ("llmmmfff", "^(l*?){1,1}?(.*)(f*)$"),
                 ("llmmmfff", "^(l*?){1,1}?(.*){1,1}?(f*)$"), ("foobarbequebaz", "(bar)(beque)"),
                 ("foobarbequebaz", "(bar)(.*)(beque)"), ("foobarbequebaz", "(bar)(.+)(beque)"),
                 ("foobarbequebaz", "(bar)(.+)?(beque)"), ("foobarbequebaz", "barbeque"),
                 ("foobarbequebaz", "(barbeque"), ("foobarbequebaz", "(bar)(beque){2,1}")]:
        out.append(case("regexp_matches(text,text)", [s, p], "set:a"))
    nl = "\n"
    for args in [("Programmer", "(\\w)(.*?\\1)", "g"), ("foObARbEqUEbAz", "(bar)(beque)", "i"),
                 ("foobarbequebazilbarfbonk", "(b[^b]+)(b[^b]+)", "g"),
                 ("foo" + nl + "bar" + nl + "bequq" + nl + "baz", "^", "mg"),
                 ("foo" + nl + "bar" + nl + "bequq" + nl + "baz", "$", "mg"),
                 ("1" + nl + "2" + nl + "3" + nl + "4" + nl, "^.?", "mg"),
                 (nl + "1" + nl + "2" + nl + "3" + nl + "4" + nl, ".?$", "mg"),
                 (nl + "1" + nl + "2" + nl + "3" + nl + "4", ".?$", "mg"), ("foobarbequebaz", "(bar)(beque)", "gz")]:
        out.append(case("regexp_matches(text,text,text)", list(args), "set:a"))
    fox = "the quick brown fox jumps over the lazy dog"
    for p in ["\\s+", "\\s*", "", "nomatch"]:
        out.append(case("regexp_split_to_table(text,text)", [fox, p], "set:s"))
        out.append(case("regexp_split_to_array(text,text)", [fox, p]))
    for s, p in [("123456", "1"), ("123456", "6"), ("123456", "."), ("123456", ""), ("123456", "(?:)"), ("1", "")]:
        out.append(case("regexp_split_to_array(text,text)", [s, p]))
    fox2 = "thE QUick bROWn FOx jUMPs ovEr The lazy dOG"
    for f in ["i", "zippy", "iz", "g"]:
        out.append(case("regexp_split_to_table(text,text,text)", [fox2, "e", f], "set:s"))
        out.append(case("regexp_split_to_array(text,text,text)", [fox2, "e", f]))
    for args in [("1112223333", "(\\d{3})(\\d{3})(\\d{4})", "(\\1) \\2-\\3"), ("foobarrbazz", "(.)\\1", "X\\Y\\1Z\\")]:
        out.append(case("regexp_replace(text,text,text)", list(args)))
    for args in [("foobarrbazz", "(.)\\1", "X\\&Y", "g"), ("foobarrbazz", "(.)\\1", "X\\\\Y", "g"),
                 ("AAA   BBB   CCC   ", "\\s+", " ", "g"), ("AAA", "^|$", "Z", "g"), ("AAA aaa", "A+", "Z", "gi"),
                 ("AAA aaa", "A+", "Z", "z"), ("A PostgreSQL function", "a|e|i|o|u", "X", "1")]:
        out.append(case("regexp_replace(text,text,text,text)", list(args)))
    pg = "A PostgreSQL function"
    out.append(case("regexp_replace(text,text,text,int4)", [pg, "A|e|i|o|u", "X", 1]))
    out.append(case("regexp_replace(text,text,text,int4,int4)", [pg, "A|e|i|o|u", "X", 1, 2]))
    for start, n, f in [(1, 0, "i"), (1, 1, "i"), (1, 2, "i"), (1, 3, "i"), (1, 9, "i"), (7, 0, "i"), (1, 1, "g"),
                        (-1, 0, "i"), (1, -1, "i")]:
        out.append(case("regexp_replace(text,text,text,int4,int4,text)",
                        [pg, "A|e|i|o|u" if start == 7 else "a|e|i|o|u", "X", start, n, f]))
    out.append(case("regexp_count(text,text)", ["123123123123123", "(12)3"]))
    for st in (1, 3, 33, 0, -3):
        out.append(case("regexp_count(text,text,int4)", ["123123123123", "123", st]))
    for f in ("", "i"):
        out.append(case("regexp_count(text,text,int4,text)", ["ABCABCABCABC", "Abc", 1, f]))
    out.append(case("regexp_like(text,text)", ["Steven", "^Ste(v|ph)en$"]))
    for args in [("a\nd", "a.d", "n"), ("a\nd", "a.d", "s"), ("abc", " a . c ", "x"), ("abc", "a.c", "g")]:
        out.append(case("regexp_like(text,text,text)", list(args)))
    return out


GROUPS = [("ops", regexp_ops), ("match", regexp_match), ("replace", regexp_replace), ("misc", regexp_misc),
          ("similar", similar), ("like", like), ("regress", regress)]

# ---------------------------------------------------------------- running


def query_all(conn, sql):
    """("ok", [first column of each row]) or ("err", fields)."""
    body = sql.encode() + b"\0"
    conn.sock.sendall(b"Q" + struct.pack("!i", len(body) + 4) + body)
    rows = []
    err = None
    for kind, payload in conn.messages():
        if kind == "D":
            (n,) = struct.unpack("!i", payload[2:6])
            rows.append(None if n < 0 else payload[6:6 + n].decode())
        elif kind == "E":
            err = error_fields(payload)
        elif kind == "Z":
            return ("err", err) if err is not None else ("ok", rows)


def sql_literal(s):
    return "'" + s.replace("'", "''") + "'"


def arg_sql(v, t):
    if v is None:
        return "NULL::" + t
    if t == "bytea":
        return "'\\x{}'::bytea".format(v)
    if t == "int4":
        return "({})::int4".format(v)
    return sql_literal(v) + "::" + t


def signature_info(conn, sig, cache):
    if sig not in cache:
        st, rows = query_all(conn, "SELECT p.prosrc || '|' || p.proname || '|' || t.typname || '|' || p.proretset "
                                   "FROM pg_proc p JOIN pg_type t ON t.oid = p.prorettype WHERE p.oid = "
                                   + sql_literal(sig) + "::regprocedure")
        assert st == "ok" and len(rows) == 1, (sig, rows)
        prosrc, name, ret, retset = rows[0].split("|")
        cache[sig] = (prosrc, name, ret, retset == "true")
    return cache[sig]


def argtypes(sig):
    inner = sig[sig.index("(") + 1:-1]
    return inner.split(",") if inner else []


def result_kind(ret):
    if ret in ("text", "name", "bpchar"):
        return "s"
    if ret == "bool":
        return "b"
    if ret == "_text":
        return "a"
    if ret == "bytea":
        return "x"
    return "i"


def run_case(conn, c, cache):
    prosrc, name, ret, retset = signature_info(conn, c["sig"], cache)
    c["prosrc"] = prosrc
    types = argtypes(c["sig"])
    call = "pg_catalog.\"{}\"({})".format(name, ", ".join(arg_sql(v, t) for v, t in zip(c["args"], types)))
    if c["kind"] is None:
        c["kind"] = result_kind(ret)
    if retset:
        st, rows = query_all(conn, "SELECT x::text FROM {} x".format(call))
        if st == "ok":
            return "ok", RS.join("NULL" if r is None else r for r in rows)
        return st, rows
    st, rows = query_all(conn, "SELECT {}".format(call))
    if st == "ok":
        return "ok", rows[0]
    return st, rows


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def expected(status, value):
    if status == "ok":
        if value is None:
            return "null"
        return "ok|" + value
    e = value
    return "err|" + "|".join(e.get(k, "") for k in ("C", "F", "L", "R", "M", "D", "H"))


def arg_data(v, t):
    if v is None:
        return "N"
    if t == "bytea":
        return "x:" + v
    if t == "int4":
        return "w:" + str(v)
    return "s:" + esc(v)


def data_line(c, status, value):
    parts = [c["prosrc"], c["kind"]] + [arg_data(v, t) for v, t in zip(c["args"], argtypes(c["sig"]))]
    return "\t".join(parts + ["=", esc(expected(status, value))])


RUNNER_HEAD = """@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_regex.py: runs a sample of each data/regexp_<group>.txt (cases from a
# PostgreSQL 19.0 reference server) through the function manager: every case of the small groups, every STRIDE-th
# of the large ones (interpreted runs are slow). The native runner tools/regex/check (tools/regex/check.sh) runs
# every case. Regenerate; do not edit. Data format: source/test/modules/test_regex/fmgr_cases.loup.

from debug.assert import (expectEq, expect);
from test.modules.test_regex.fmgr_cases import (runFmgrCase, unescCase);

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

## Run every `stride`-th case of data file `name`.
func runSample(name: string, stride: int): void {
    let text = dataText(name);
    expect(text != "", "data/" + name + " not found");
    var n = 0;
    var lineno = 0;
    for (line in text.split("\\n")) {
        lineno = lineno + 1;
        if (line == "" or line.startsWith("#") or lineno % stride != 0) { continue; }
        let p = line.split("\\t");
        var args: list[string] = [];
        var j = 2;
        while (p[j] != "=") {
            args.push(p[j]);
            j = j + 1;
        }
        expectEq(runFmgrCase(p[0], p[1], args), unescCase(p[j + 1]), name + ":" + lineno.to_string() + " " + p[0]);
        n = n + 1;
    }
    expect(n > 0, "no cases");
}
"""

RUNNER_GROUP = """
func test_regexp_{group}() {{
    runSample("regexp_{group}.txt", {stride});
}}
"""

# Cases run by the interpreted unit test per group (about).
UNIT_SAMPLE = 80


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=55210)
    ap.add_argument("--user", default="postgres")
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--groups", help="comma-separated subset of " + ",".join(g for g, _ in GROUPS))
    opts = ap.parse_args()
    conn = Conn(opts.host, opts.port, opts.user, opts.database)
    query_all(conn, "SET client_min_messages = warning")
    cache = {}
    wanted = set(opts.groups.split(",")) if opts.groups else None
    total = 0
    runners = []
    for group, build in GROUPS:
        if wanted and group not in wanted:
            continue
        lines = []
        for c in build():
            status, value = run_case(conn, c, cache)
            lines.append(data_line(c, status, value))
            if not opts.quiet:
                print(lines[-1])
        os.makedirs(os.path.join(OUTDIR, "data"), exist_ok=True)
        with open(os.path.join(OUTDIR, "data", "regexp_" + group + ".txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        stride = max(1, len(lines) // UNIT_SAMPLE)
        runners.append(RUNNER_GROUP.format(group=group, stride=stride))
        print("regexp_{}: {} cases".format(group, len(lines)), file=sys.stderr)
        total += len(lines)
    if not wanted:
        with open(os.path.join(OUTDIR, "generated_regexp_test.lpscr"), "w", encoding="utf-8") as fh:
            fh.write(RUNNER_HEAD + "".join(runners))
    print("{} cases".format(total), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
