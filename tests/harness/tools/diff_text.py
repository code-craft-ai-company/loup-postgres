#!/usr/bin/env python3
"""
Differential corpus for the character-string types text, varchar, bpchar, name and "char" and the string
functions (roadmap E09.4). Run through diff_types.py --text, which owns the connection options:

    python3 -I tests/harness/tools/diff_types.py --port 55080 --text --quiet --emit-loup tests/unit/adt

Every case calls one built-in function, named by its pg_proc.prosrc, on literal arguments through the
reference PostgreSQL 19.0 server, and records the result's output text or the error's SQLSTATE, message,
hint and upstream location. Collation-aware functions run under an explicit collation ("C", "POSIX" or
the database default, which is C in a --no-locale cluster). The generated unit tests
(tests/unit/adt/generated_text_*_test.lpscr) call the same function through the function manager
(fmgr_info by the prosrc's pg_proc OID) and compare.

Input functions with a type modifier (varchar(n), char(n)) cannot be called with one from SQL; their
cases use pg_input_error_info() for the error (SQLSTATE and message; the location is upstream's
varchar_input / bpchar_input, which the test supplies) and the equivalent cast for the value.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ADT = os.path.join(ROOT, "source", "backend", "utils", "adt")
MODULES = ["varlena", "varchar", "name", "char", "oracle_compat", "quote", "cryptohashfuncs"]

INT32_MIN, INT32_MAX = -2147483648, 2147483647
COLLATIONS = {100: '"default"', 950: '"C"', 951: '"POSIX"'}
STRING_TYPES = ("text", "varchar", "bpchar", "name", "cstring", "unknown")

# ---------------------------------------------------------------- values

LONG = "x" * 70
NAME_LONG = "1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZ"
TEXTS = ["", "a", "ab", "abc", "abd", "ABC", "abc ", " abc ", "a b  c", "é", "héllo", "ä€😀x", "it's",
         "back\\slash", "Hi THOMAS é-àb x1y ÉCOLE", "1234567890", LONG, "\t tab\n"]
PAIRS = ["", "a", "ab", "abc", "abd", "abc ", "B", "é", "e", "ée", "😀"]
SUBSTR_STRINGS = ["", "abc", "héllo wörld", "1234567890", "😀é"]
SUBSTR_STARTS = [INT32_MIN, -10, -1, 0, 1, 2, 4, 11, INT32_MAX]
SUBSTR_LENGTHS = [-1, 0, 1, 3, 9, 2147483646, INT32_MAX]
BPCHARS = ["", " ", "a", "a ", "a  ", "ab", "ab  ", "abc", "é ", "éé", "b"]
NAMES = ["", "a", "abc", "ab", "abc ", "ABC", "é", "e", "x" * 63, "ée"]


def case(prosrc, argtypes, args, collid=0):
    return {"prosrc": prosrc, "argtypes": argtypes, "args": args, "collid": collid}


def corpus():
    cases = []
    add = cases.append
    for t in TEXTS:
        for p in ("textlen", "textoctetlen", "text_reverse", "btrim1", "ltrim1", "rtrim1", "quote_ident",
                  "quote_literal", "md5_text", "text_name", "ascii", "text_char", "textin", "textout",
                  "namein", "name_text", "charin"):
            if p in ("name_text",) and len(t.encode()) > 63:
                continue
            argtype = {"textin": "cstring", "textout": "text", "unknownin": "cstring", "unknownout": "unknown",
                       "namein": "cstring", "name_text": "name", "charin": "cstring"}.get(p, "text")
            add(case(p, [argtype], [t]))
        for p in ("lower", "upper", "initcap", "casefold"):
            for c in (100, 950, 951):
                add(case(p, ["text"], [t], c))
    for a in PAIRS:
        for b in PAIRS:
            add(case("textcat", ["text", "text"], [a, b]))
            for p in ("text_pattern_lt", "text_pattern_le", "text_pattern_ge", "text_pattern_gt", "bttext_pattern_cmp",
                      "btrim", "ltrim", "rtrim"):
                add(case(p, ["text", "text"], [a, b]))
            for p in ("texteq", "textne", "text_lt", "text_le", "text_gt", "text_ge", "bttextcmp", "text_larger",
                      "text_smaller", "text_starts_with", "textpos"):
                add(case(p, ["text", "text"], [a, b], 100))
            for p in ("texteq", "text_lt", "bttextcmp", "textpos"):
                add(case(p, ["text", "text"], [a, b], 950))
            for p in ("nameeqtext", "namenetext", "btnametextcmp", "namelttext", "nameletext", "namegttext",
                      "namegetext"):
                add(case(p, ["name", "text"], [a, b], 950))
            for p in ("texteqname", "textnename", "bttextnamecmp", "textltname", "textlename", "textgtname",
                      "textgename"):
                add(case(p, ["text", "name"], [a, b], 100))
    for s in SUBSTR_STRINGS:
        for st in SUBSTR_STARTS:
            add(case("text_substr_no_len", ["text", "int4"], [s, st]))
            for ln in SUBSTR_LENGTHS:
                add(case("text_substr", ["text", "int4", "int4"], [s, st, ln]))
        for n in (INT32_MIN, -6, -5, -4, -2, -1, 0, 1, 2, 4, 5, 6, INT32_MAX):
            add(case("text_left", ["text", "int4"], [s, n]))
            add(case("text_right", ["text", "int4"], [s, n]))
        for pl in ("", "XY", "ñ"):
            for sp in (INT32_MIN, -1, 0, 1, 2, 4, 20, INT32_MAX):
                add(case("textoverlay_no_len", ["text", "text", "int4"], [s, pl, sp]))
                for sl in (INT32_MIN, -1, 0, 1, 3, INT32_MAX):
                    add(case("textoverlay", ["text", "text", "int4", "int4"], [s, pl, sp, sl]))
    for s in ("", "hi", "hello", "héllo"):
        for n in (-5, 0, 1, 2, 3, 5, 8, 268435454, 268435455):
            for f in ("", " ", "xy", "é€"):
                if n >= 268435454 and f not in ("",):
                    # the length check comes first; a huge valid pad would only be slow
                    if n == 268435454:
                        continue
                add(case("lpad", ["text", "int4", "text"], [s, n, f]))
                add(case("rpad", ["text", "int4", "text"], [s, n, f]))
    for s in ("", "Pg", "é😀"):
        for n in (INT32_MIN, -4, 0, 1, 3):
            add(case("repeat", ["text", "int4"], [s, n]))
    add(case("repeat", ["text", "int4"], ["Pg", INT32_MAX]))
    add(case("repeat", ["text", "int4"], ["", INT32_MAX]))
    for src, frm, to in (("abcdef", "de", "45"), ("yabadabadoo", "ba", "123"), ("yabadoo", "bad", ""),
                         ("", "a", "b"), ("abc", "", "x"), ("aaa", "aa", "b"), ("héllo", "l", "L"),
                         ("ééé", "é", "e"), ("abc", "abcd", "x"), ("abc", "abc", "")):
        add(case("replace_text", ["text", "text", "text"], [src, frm, to], 100))
    for s, sep in (("", "@"), ("joeuser@mydatabase", ""), ("joeuser@mydatabase", "@"), ("joeuser@mydatabase", "@@"),
                   ("@joeuser@mydatabase@", "@"), ("a,b,,c", ","), ("aéaéa", "é"), ("xxx", "xx"), ("abc", "abc")):
        for n in (INT32_MIN, -4, -3, -2, -1, 0, 1, 2, 3, 4, INT32_MAX):
            add(case("split_part", ["text", "text", "int4"], [s, sep, n], 100))
    for s, frm, to in (("", "14", "ax"), ("12345", "14", "ax"), ("12345", "134", "a"), ("héllo", "él", "E"),
                       ("abc", "", "x"), ("aaa", "aa", "xy"), ("😀b", "😀", "é")):
        add(case("translate", ["text", "text", "text"], [s, frm, to]))
    for n in (INT32_MIN, -1, 0, 1, 65, 127, 128, 233, 2047, 2048, 55295, 55296, 57343, 57344, 65535, 65536,
              1114111, 1114112, INT32_MAX):
        add(case("chr", ["int4"], [n]))
    for n in (INT32_MIN, -1234, -1, 0, 1, 255, 256 ** 3 - 1, INT32_MAX):
        for p in ("to_bin32", "to_oct32", "to_hex32"):
            add(case(p, ["int4"], [n]))
    for n in (-9223372036854775808, -1234, -1, 0, 1, 4294967295, 9223372036854775807):
        for p in ("to_bin64", "to_oct64", "to_hex64"):
            add(case(p, ["int8"], [n]))
    for s in ("\\0064at\\+0000610", "d\\u0061t\\U000000610", "a\\\\b", "wrong: \\db99", "wrong: \\db99\\0061",
              "wrong: \\+00db99\\+000061", "wrong: \\+2FFFFF", "wrong: \\udb99\\u0061", "wrong: \\U0000db99\\U00000061",
              "wrong: \\U002FFFFF", "wrong: \\xyz", "\\0000", "\\d83d\\de00", "\\d83d", "\\de00x", "plain", "\\",
              "\\FFFFFFFF", "\\U0010FFFF", "\\+110000"):
        add(case("unistr", ["text"], [s]))
    # format(): text arguments (the implementation takes the arguments' output texts)
    for fmt, args in FORMAT_CASES:
        add(case("text_format", ["text"] + ["text"] * len(args), [fmt] + args))
    add(case("text_format_nv", ["text"], ["Hello %%"]))
    add(case("text_format_nv", ["text"], [None]))
    add(case("text_format_nv", ["text"], ["%s"]))
    for args in (["one"], ["1", "2", "3", "hello", "t", "f"], [None], ["a", None, "b"], ["é", ""]):
        add(case("text_concat", ["text"] * len(args), args))
    for args in (["#", "one"], ["#", "1", "2", "3"], [",", "10", "20", None, "30"], ["", "10", "20", None, "30"],
                 [None, "10", "20"], [",", None], ["é", "a", "b"]):
        add(case("text_concat_ws", ["text"] * len(args), args))
    for v in ("", "abc'", "\\", None, "it's \\ ok"):
        add(case("quote_nullable", ["text"], [v]))
    # bpchar
    for a in BPCHARS:
        add(case("bpcharlen", ["bpchar"], [a]))
        add(case("bpcharoctetlen", ["bpchar"], [a]))
        add(case("bpchar_name", ["bpchar"], [a]))
        add(case("rtrim1", ["bpchar"], [a]))
        add(case("bpcharout", ["bpchar"], [a]))
        for b in BPCHARS:
            for p in ("bpchareq", "bpcharne", "bpcharlt", "bpcharle", "bpchargt", "bpcharge", "bpcharcmp",
                      "bpchar_larger", "bpchar_smaller"):
                add(case(p, ["bpchar", "bpchar"], [a, b], 100))
            for p in ("bpchar_pattern_lt", "bpchar_pattern_le", "bpchar_pattern_ge", "bpchar_pattern_gt",
                      "btbpchar_pattern_cmp"):
                add(case(p, ["bpchar", "bpchar"], [a, b]))
    add(case("bpchar_name", ["bpchar"], ["é" * 40]))
    add(case("bpchar_name", ["bpchar"], ["a" * 62 + "  b"]))
    for s in ("", "a", "abc", "abc  ", "abcde", "abcd ", "ééé", "éééé ", "ab  c"):
        for typmod in (-1, 0, 4, 5, 7, 8, 9):
            for explicit in (False, True):
                add(case("bpchar", ["bpchar", "int4", "bool"], [s, typmod, explicit]))
                add(case("varchar", ["varchar", "int4", "bool"], [s, typmod, explicit]))
        for n in (1, 3, 4, 5):
            add({"prosrc": "bpcharin", "typmod": n + 4, "args": [s]})
            add({"prosrc": "varcharin", "typmod": n + 4, "args": [s]})
        add(case("bpcharin", ["cstring", "oid", "int4"], [s, 0, -1]))
        add(case("varcharin", ["cstring", "oid", "int4"], [s, 0, -1]))
        add(case("varcharout", ["varchar"], [s]))
    for t in (-1, 0, 4, 5, 9, 10485764):
        add(case("bpchartypmodout", ["int4"], [t]))
        add(case("varchartypmodout", ["int4"], [t]))
    # name
    add(case("namein", ["cstring"], [NAME_LONG]))
    add(case("namein", ["cstring"], ["é" * 40]))
    add(case("namein", ["cstring"], ["a" * 62 + "é"]))
    add(case("text_name", ["text"], ["a" * 62 + "é"]))
    for a in NAMES:
        add(case("nameout", ["name"], [a]))
        add(case("name_bpchar", ["name"], [a]))
        for b in NAMES:
            for c in (950, 100):
                for p in ("nameeq", "namene", "namelt", "namele", "namegt", "namege", "btnamecmp"):
                    add(case(p, ["name", "name"], [a, b], c))
        for oid in (0, 1, 4294967295):
            add(case("nameconcatoid", ["name", "oid"], [a, oid]))
    # "char"
    for s in ("a", "\\101", "\\377", "\\000", "", "ab", "\\400", "\\777", "é", "\\12", "\\1234", "\\"):
        add(case("charin", ["cstring"], [s]))
        add(case("text_char", ["text"], [s]))
    for b in (0, 1, 65, 97, 127, 128, 200, 255):
        add(case("charout", ["char"], [b]))
        add(case("char_text", ["char"], [b]))
        add(case("chartoi4", ["char"], [b]))
        if b < 128 and b != 0:
            add(case("char_bpchar", ["char"], [b]))
        for b2 in (0, 65, 97, 128, 255):
            for p in ("chareq", "charne", "charlt", "charle", "chargt", "charge"):
                add(case(p, ["char", "char"], [b, b2]))
    for n in (INT32_MIN, -129, -128, -1, 0, 65, 127, 128, INT32_MAX):
        add(case("i4tochar", ["int4"], [n]))
    return cases


FORMAT_CASES = [
    ("Hello", []), ("Hello %s", ["World"]), ("Hello %%", []), ("Hello %%%%", []), ("Hello %s %s", ["World"]),
    ("Hello %s", []), ("Hello %x", ["20"]), ("INSERT INTO %I VALUES(%L,%L)", ["mytab", "10", "Hello"]),
    ("%s%s%s", ["Hello", None, "World"]), ("INSERT INTO %I VALUES(%L,%L)", ["mytab", "10", None]),
    ("INSERT INTO %I VALUES(%L,%L)", [None, "10", "Hello"]), ("%1$s %3$s", ["1", "2", "3"]),
    ("%1$s %12$s", [str(i) for i in range(1, 13)]), ("%1$s %4$s", ["1", "2", "3"]),
    ("%1$s %13$s", [str(i) for i in range(1, 13)]), ("%0$s", ["Hello"]), ("%*0$s", ["Hello"]), ("%1$", ["1"]),
    ("%1$1", ["1"]), ("Hello %s %1$s %s", ["World", "Hello again"]),
    ("Hello %s %s, %2$s %2$s", ["World", "Hello again"]), (">>%10s<<", ["Hello"]), (">>%10s<<", [None]),
    (">>%10s<<", [""]), (">>%-10s<<", [""]), (">>%-10s<<", ["Hello"]), (">>%-10s<<", [None]),
    (">>%1$10s<<", ["Hello"]), (">>%1$-10I<<", ["Hello"]), (">>%2$*1$L<<", ["10", "Hello"]),
    (">>%2$*1$L<<", ["10", None]), (">>%2$*1$L<<", ["-10", None]), (">>%*s<<", ["10", "Hello"]),
    (">>%*1$s<<", ["10", "Hello"]), (">>%-s<<", ["Hello"]), (">>%10L<<", [None]), (">>%2$*1$L<<", [None, "Hello"]),
    (">>%2$*1$L<<", ["0", "Hello"]), ("%", []), ("abc%", ["x"]), ("%-", ["x"]), ("%5", ["x"]), ("%*", ["x"]),
    ("%*2", ["x"]), ("%*2$", ["x", "5"]), ("%*2x", ["x"]), ("%99999999999s", ["x"]), ("%2147483647$s", ["x"]),
    ("%2147483648$s", ["x"]), ("%*s", ["abc", "x"]), ("%*s", ["-2147483648", "x"]), ("%*s", ["2147483648", "x"]),
    ("%3s|%-3s|%3s", ["é", "é", "abcd"]), ("%I", ["select"]), ("%I", ["Foo\"Bar"]), ("%I", ["foo_1"]),
    ("%L", ["it's \\"]), ("%é", ["x"]), ("%1$s %1$I %1$L", ["a b"]), ("%s %s", ["a"]), ("%--5s|", ["a"]),
    ("%-*s|", ["4", "a"]), ("%-*s|", ["-4", "a"]), ("%*1$s|", ["3"]), ("ünï %s", ["cödé"]),
]

# ---------------------------------------------------------------- running


def sql_literal(s):
    return "'" + s.replace("'", "''") + "'"


def char_literal(b):
    return "'\\{:03o}'::\"char\"".format(b)


def proc_lookup(conn, prosrc, argtypes):
    """(qualified function name, result type name) of the internal pg_proc entry with this prosrc."""
    variadic = prosrc in ("text_concat", "text_concat_ws", "text_format")
    q = ("SELECT proname || '|' || prorettype::regtype::text || '|' || "
         "array_to_string(proargtypes::regtype[]::text[], ',') FROM pg_proc WHERE prolang = 12 AND prosrc = {}"
         .format(sql_literal(prosrc)))
    status, rows = conn_all(conn, q)
    assert status == "ok", (prosrc, rows)
    want = [canon(t) for t in argtypes]
    for row in rows:
        name, ret, args = row.split("|")
        types = [canon(t) for t in args.split(",")] if args else []
        if variadic or types == want:
            return name, canon(ret)
    raise SystemExit("diff_text.py: no pg_proc entry for {} {}".format(prosrc, argtypes))


def canon(t):
    return {"character": "bpchar", "character varying": "varchar", "integer": "int4", "bigint": "int8",
            "boolean": "bool", '"char"': "char", "\"any\"": "any"}.get(t, t)


def conn_all(conn, sql):
    """All first-column values of a query (the simple Conn returns only the first row: aggregate)."""
    status, value = conn.query("SELECT string_agg(x, '\n') FROM ({}) s(x)".format(sql))
    if status != "ok":
        return status, value
    return status, value.split("\n") if value else []


def arg_sql(value, typ, collid, first_collatable):
    if value is None:
        return "NULL::" + {"char": '"char"'}.get(typ, typ)
    if typ == "char":
        return char_literal(value)
    if typ in ("int4", "int8", "oid"):
        return "({})::{}".format(value, typ)
    if typ == "bool":
        return "true" if value else "false"
    lit = sql_literal(value) + "::" + typ
    if first_collatable and collid:
        lit = "({} COLLATE {})".format(lit, COLLATIONS[collid])
    return lit


def run_case(conn, c, procs):
    if "typmod" in c:
        return run_typmod_input(conn, c)
    key = (c["prosrc"], tuple(c["argtypes"]))
    if key not in procs:
        procs[key] = proc_lookup(conn, c["prosrc"], c["argtypes"])
    name, ret = procs[key]
    parts = []
    first = True
    for v, t in zip(c["args"], c["argtypes"]):
        collatable = t in ("text", "varchar", "bpchar", "name")
        parts.append(arg_sql(v, t, c["collid"], first and collatable))
        if collatable:
            first = False
    sql = "SELECT pg_catalog.{}({})".format(quote_name(name), ", ".join(parts))
    if ret == "char":
        # the "char" result as a (signed) integer, so a high-bit byte survives the trip
        sql = "SELECT (pg_catalog.{}({}))::int4".format(quote_name(name), ", ".join(parts))
    c["ret"] = ret
    return send(conn, sql)


def quote_name(n):
    return n if re.fullmatch(r"[a-z_][a-z0-9_]*", n) and n not in ("char", "varchar", "bpchar", "text", "left",
                                                                     "right", "overlay", "position", "substring",
                                                                     "trim") else '"' + n + '"'


def send(conn, sql):
    return conn.query(sql)


def run_typmod_input(conn, c):
    typ = "varchar" if c["prosrc"] == "varcharin" else "char"
    s, typmod = c["args"][0], c["typmod"]
    tname = "{}({})".format(typ, typmod - 4)
    c["ret"] = "varchar" if typ == "varchar" else "bpchar"
    status, valid = conn.query("SELECT pg_input_is_valid({}, {})::text".format(sql_literal(s), sql_literal(tname)))
    assert status == "ok", valid
    if valid == "true":
        # the cast gives the input function's value for a valid input (only spaces are cut)
        return conn.query("SELECT {}::{}".format(sql_literal(s), tname))
    status, row = conn.query("SELECT sql_error_code || '|' || message FROM pg_input_error_info({}, {})".format(
        sql_literal(s), sql_literal(tname)))
    code, msg = row.split("|", 1)
    line, routine = (476, "varchar_input") if typ == "varchar" else (159, "bpchar_input")
    return "err", {"C": code, "M": msg, "F": "varchar.c", "L": str(line), "R": routine}


def run_text(conn):
    cases = corpus()
    procs = {}
    conn.query("SET client_min_messages = warning")
    results = []
    for c in cases:
        status, value = run_case(conn, c, procs)
        results.append((c, status, value))
    return results


# ---------------------------------------------------------------- Loup emission


def loup_string(s):
    out = []
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 32 or ord(ch) == 127:
            out.append("\\u{:04X}".format(ord(ch)))
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def kind_of(ret):
    if ret in STRING_TYPES:
        return "s"
    if ret == "bool":
        return "b"
    if ret == "char":
        return "c"
    return "i"


def expected(c, status, value):
    if status == "ok":
        if value is None:
            return "null"
        return "ok|" + value
    e = value
    return "err|{}|{}|{}|{}|{}|{}".format(e.get("C", ""), e.get("F", ""), e.get("L", ""), e.get("R", ""),
                                          e.get("M", ""), e.get("H", ""))


def datum_loup(v, t):
    if v is None:
        return "VarDatum.Null"
    if t in ("int4", "int8", "oid", "char"):
        return "VarDatum.Word({})".format(v)
    if t == "bool":
        return "VarDatum.Word({})".format(1 if v else 0)
    return "VarDatum.Str({})".format(loup_string(v))


def case_line(c, status, value):
    exp = loup_string(expected(c, status, value))
    if "typmod" in c:
        args = "[VarDatum.Str({}), VarDatum.Word(0), VarDatum.Word({})]".format(loup_string(c["args"][0]), c["typmod"])
        return '    chk("{}", "s", {}, 0, {});'.format(c["prosrc"], args, exp)
    args = "[" + ", ".join(datum_loup(v, t) for v, t in zip(c["args"], c["argtypes"])) + "]"
    return '    chk("{}", "{}", {}, {}, {});'.format(c["prosrc"], kind_of(c["ret"]), args, c["collid"], exp)


HEADER = """@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_text.py (diff_types.py --text) from a PostgreSQL 19.0 reference
# server: results of the character-string functions (roadmap E09.4), called by prosrc through the
# function manager (fmgr_info by the prosrc's pg_proc OID, FunctionCallInvoke). Regenerate; do not edit.
# Expected: ok|<output text>, null, or err|sqlstate|file|line|routine|message|hint.

from debug.assert import (expectEq);
from backend.utils.error.elog import (ErrorData, PgError);
from backend.utils.fmgr.datum import (Datum, datumText);
from backend.utils.fmgr.fmgrapi import (FmgrInfo, FunctionCallInfo, InitFunctionCallInfoData, FunctionCallInvoke,
    setArg, setArgRef, setArgNull);
from backend.utils.fmgr.fmgr import (fmgr_info, fmgr_internal_function);

## An argument as the corpus writes it: NULL, a by-value word, or a string (a text-like by-reference value).
enum VarDatum {
    Null,
    Word(v: int),
    Str(v: string),
}

func render(fc: FunctionCallInfo, word: int, kind: string): string {
    if (fc.isnull) { return "null"; }
    if (kind == "s") { return "ok|" + datumText(fc.result); }
    if (kind == "c" and word >= 128) { return "ok|" + (word - 256).to_string(); }
    if (kind == "b") {
        if (word != 0) { return "ok|t"; }
        return "ok|f";
    }
    return "ok|" + word.to_string();
}

## Call the built-in with prosrc `prosrc` on `args` under collation `collid`; a strict function given a
## NULL argument is not called (the caller's job, as the executor's).
func chk(prosrc: string, kind: string, args: list[VarDatum], collid: int, want: string) {
    let f = fmgr_info(fmgr_internal_function(prosrc));
    var fc = InitFunctionCallInfoData(f, args.length(), collid, None, None);
    var anyNull = false;
    for (var i = 0; i < args.length(); i = i + 1) {
        match args[i] {
            VarDatum.Null => {
                setArgNull(edits: fc, i);
                anyNull = true;
            }
            VarDatum.Word(v) => { setArg(edits: fc, i, v); }
            VarDatum.Str(v) => { setArgRef(edits: fc, i, Datum.Text(v)); }
        }
    }
    var got = "null";
    if (not (anyNull and f.fn_strict)) {
        try {
            let w = FunctionCallInvoke(edits: fc);
            got = render(fc, w, kind);
        } catch (PgError as ex) {
            let e = ex.edata;
            got = "err|" + e.sqlstate + "|" + e.file + "|" + e.line.to_string() + "|" + e.routine + "|" + e.message
                + "|" + e.hint;
        }
    }
    expectEq(got, want, prosrc);
}
"""


def emit_text_loup(results, outdir, per_file=1500, per_func=250):
    written = []
    chunks = [results[i:i + per_file] for i in range(0, len(results), per_file)]
    for n, chunk in enumerate(chunks):
        lines = [HEADER]
        for k in range(0, len(chunk), per_func):
            lines.append("func test_text_{}_{}() {{".format(n, k // per_func))
            for c, status, value in chunk[k:k + per_func]:
                lines.append(case_line(c, status, value))
            lines.append("}")
            lines.append("")
        path = os.path.join(outdir, "generated_text_{}_test.lpscr".format(n))
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        written.append((path, len(chunk)))
    return written


def describe(c, status, value):
    return "{} {} {} -> {}".format(c["prosrc"], c.get("collid", ""), c["args"], expected(c, status, value))
