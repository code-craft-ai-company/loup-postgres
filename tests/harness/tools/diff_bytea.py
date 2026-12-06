#!/usr/bin/env python3
"""
Differential corpus for bytea (with encode / decode and the hash digests), bit / bit varying, uuid (roadmap E09.5)
and the OID alias types regproc .. regdatabase (E09.14). Run through diff_types.py --bytea, which owns the
connection options:

    python3 -I tests/harness/tools/diff_types.py --port 55180 --bytea --quiet --emit-loup tests/unit/adt

Every case calls one built-in function, named by its pg_proc.prosrc, on literal arguments through the reference
PostgreSQL 19.0 server and records the result's output text or the error's SQLSTATE, upstream location, message,
DETAIL and HINT. The reference cluster must be a fresh `initdb -U postgres --no-locale -E UTF8` one: the reg* cases
use objects of the bootstrap catalog, which the Loup side builds with defaultBootstrapParams("postgres").

Output (--emit-loup DIR): data files DIR/data/bytea_<group>.txt and runners DIR/generated_bytea_<group>_test.lpscr
(same case logic as the native runner tools/bytea/check, run by tools/bytea/check.sh). Data lines:

    prosrc <TAB> kind <TAB> arg... <TAB> = <TAB> expected

kind is how the result is shown: s text, x bytea (byteaout, hex), v bit string (varbit_out), u uuid (uuid_out),
b bool, i a by-value word (integers, OIDs, timestamptz microseconds); "s@escape" runs with bytea_output = escape.
Arguments: N (NULL), w:<int>, s:<text>, x:<hex> (bytea), v:<0/1 digits> (bit string), u:<uuid text>,
iv:<time>,<day>,<month> (interval), ta:<a,b,...> (cstring[]). Expected: ok|<text>, null, or
err|sqlstate|file|line|routine|message|detail|hint. Backslash, tab and newline are escaped as \\, \\t, \\n.
Files starting with the line "#session" need the catalogs (the reg* group).
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

INT32_MIN, INT32_MAX = -2147483648, 2147483647
INT64_MIN, INT64_MAX = -9223372036854775808, 9223372036854775807

# ---------------------------------------------------------------- values

BYTEAS = ["", "00", "61", "616263", "00ff5c41", "deadbeef", "0102030405060708", "010203040506070809", "5c", "ff",
          "7f80", "1f207e7f", "e282ac", "48656c6c6f2c20776f726c64", "ff" * 20]
BYTEA_PAIRS = ["", "00", "01", "05", "0100", "61", "616263", "616264", "6162", "ff", "ff00"]
BYTEA_INPUTS = ["", "abc", "\\x", "\\x0", "\\x00", "\\xDEADbeef", "\\x 01 02\n03\t04\r", "\\x0g", "\\xg0", "\\x€",
                "\\xé0", "ab\\\\c", "\\101\\102", "\\400", "\\3777", "a\\", "\\1", "\\12", "\\x12 3", "é", "\\\\",
                "\\0000", "x\\x41", "\\X41", "\\x4", " \\x41"]
SUBSTR_STARTS = [INT32_MIN, -10, -1, 0, 1, 2, 4, 11, INT32_MAX]
SUBSTR_LENGTHS = [-1, 0, 1, 3, 9, INT32_MAX]
ENCODINGS = ["hex", "base64", "base64url", "base32hex", "escape", "HEX", "Base64", "nope", ""]
DECODE_INPUTS = {
    "hex": ["", "00ff", "DEADbeef", "de ad\nbe\tef", "0", "0g", "g0", "é0", "0é", "abc"],
    "base64": ["", "SGVsbG8=", "SGVsbG8", "SGVsbA==", "SGVsbA=", "SGVs", "S===", "SG=x", "SGVsbG8sIHdvcmxk",
               "SGV sbG8=", "SGVs*G8=", "SGVsé", "QQ==QQ==", "-_-_", "SG\nVs"],
    "base64url": ["", "SGVsbG8", "SGVsbA", "SGVsbG8=", "-_-_", "S", "+/+/", "SGVs*"],
    "base32hex": ["", "91IMOR3F5GG7ERRIDHI0====", "91IMOR3F", "91imor3f", "9=======", "91======", "91I=====",
                  "91IM====", "91IMO===", "91IMOR==", "91IMOR3=", "91==AB", "W1", "91IMé", "C4======C4======"],
    "escape": ["", "abc", "a\\\\b", "\\000\\377", "\\400", "\\", "a\\b", "\\12", "\\123x", "é"],
}
ENCODE_DATA = ["", "00", "616263", "00ff5c41", "48656c6c6f2c20776f726c64", "ff" * 20, "e282ac", "5c5c",
               "".join("{:02x}".format(i) for i in range(60))]
INDEXES = [-1, 0, 1, 7, 8, 15, 16, 31, 32, 100]

BITS = ["", "0", "1", "101", "0101", "11110000", "111100001", "1010101010101010", "0" * 33, "1" * 33, "1" * 64,
        "1" * 65, "1" + "0" * 31, "0110" * 5]
BIT_PAIRS = ["", "0", "1", "00", "01", "10", "101", "1010", "11110000", "111100001", "0110" * 5]
BIT_INPUTS = ["", "101", "B101", "b101", "X1F", "xAbC", "x", "X1G", "102", "1é", "B", " 101", "b", "X",
              "0" * 12, "Xé"]
SHIFTS = [INT32_MIN, -9, -3, -1, 0, 1, 3, 8, 9, 100, INT32_MAX]
INTS4 = [INT32_MIN, -3, -1, 0, 1, 5, 255, INT32_MAX]
INTS8 = [INT64_MIN, -3, -1, 0, 1, 5, 4294967296, INT64_MAX]

UUIDS = ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "00000000-0000-0000-0000-000000000000",
         "ffffffff-ffff-ffff-ffff-ffffffffffff", "017f22e2-79b0-7cc3-98c4-dc0c0c07398f",
         "c232ab00-9414-11ec-b3c8-9f6bdeced846", "11111111-1111-1111-1111-111111111111",
         "a0eebc99-9c0b-4ef8-3b6d-6bb9bd380a11", "a0eebc99-9c0b-4ef8-fb6d-6bb9bd380a11"]
UUID_INPUTS = ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "A0EEBC99-9C0B-4EF8-BB6D-6BB9BD380A11",
               "{a0eebc99-9c0b4ef8-bb6d6bb9-bd380a11}", "a0eebc999c0b4ef8bb6d6bb9bd380a11",
               "a0ee-bc99-9c0b-4ef8-bb6d-6bb9-bd38-0a11", "{a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
               "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11}", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a1",
               "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a111", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a1g", "",
               "a0eebc9-99c0b-4ef8-bb6d-6bb9bd380a11", "a0eebc99--9c0b-4ef8-bb6d-6bb9bd380a11",
               " a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11 ",
               "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11-", "-a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "{}", "é"]
INTERVALS = [("infinity", (INT64_MAX, INT32_MAX, INT32_MAX)), ("-infinity", (INT64_MIN, INT32_MIN, INT32_MIN)),
             ("-100 years", (0, 0, -1200)), ("10000 years", (0, 0, 120000))]


def case(prosrc, argtypes, args, kind=None):
    return {"prosrc": prosrc, "argtypes": argtypes, "args": args, "kind": kind}


def bytea_corpus():
    cases = []
    add = cases.append
    for s in BYTEA_INPUTS:
        add(case("byteain", ["cstring"], [s]))
    for v in BYTEAS:
        add(case("byteaout", ["bytea"], [v]))
        add(case("byteaout", ["bytea"], [v], "s@escape"))
        for p in ("byteaoctetlen", "bytea_bit_count", "bytea_reverse", "md5_bytea", "sha224_bytea", "sha256_bytea",
                  "sha384_bytea", "sha512_bytea", "crc32_bytea", "crc32c_bytea", "hashbytea", "bytea_int2",
                  "bytea_int4", "bytea_int8", "bytea_uuid"):
            add(case(p, ["bytea"], [v]))
        for seed in (0, 1, -1):
            add(case("hashbyteaextended", ["bytea", "int8"], [v, seed]))
    for a in BYTEA_PAIRS:
        for b in BYTEA_PAIRS:
            for p in ("byteacat", "byteaeq", "byteane", "bytealt", "byteale", "byteagt", "byteage", "byteacmp",
                      "bytea_larger", "bytea_smaller", "byteapos", "byteatrim", "bytealtrim", "byteartrim"):
                add(case(p, ["bytea", "bytea"], [a, b]))
    for s in ("", "616263", "68656c6c6f20776f726c64", "0102030405060708090a"):
        for st in SUBSTR_STARTS:
            add(case("bytea_substr_no_len", ["bytea", "int4"], [s, st]))
            for ln in SUBSTR_LENGTHS:
                add(case("bytea_substr", ["bytea", "int4", "int4"], [s, st, ln]))
        for pl in ("", "5859"):
            for sp in (INT32_MIN, -1, 0, 1, 2, 4, 20, INT32_MAX):
                add(case("byteaoverlay_no_len", ["bytea", "bytea", "int4"], [s, pl, sp]))
                for sl in (INT32_MIN, -1, 0, 1, 3, INT32_MAX):
                    add(case("byteaoverlay", ["bytea", "bytea", "int4", "int4"], [s, pl, sp, sl]))
    for v in ("", "0f", "f00f", "0102030405"):
        for n in INDEXES:
            add(case("byteaGetByte", ["bytea", "int4"], [v, n]))
            add(case("byteaGetBit", ["bytea", "int8"], [v, n]))
            for nb in (-1, 0, 1, 2):
                add(case("byteaSetBit", ["bytea", "int8", "int4"], [v, n, nb]))
            for nb in (0, 65, 255, 256, -1):
                add(case("byteaSetByte", ["bytea", "int4", "int4"], [v, n, nb]))
    for n in (INT64_MIN, -9, 0, 7, 39, 40, INT64_MAX):
        add(case("byteaGetBit", ["bytea", "int8"], ["0102030405", n]))
    for s, p in ((b"abcdef", b"a%"), (b"abcdef", b"%f"), (b"abcdef", b"%cd%"), (b"abcdef", b"a_c%"),
                 (b"abcdef", b"__"), (b"", b""), (b"", b"%"), (b"a", b"\\"), (b"_", b"\\_"), (b"a", b"\\a"),
                 (b"abc", b"%\\"), (b"abc", b"\\\\"), (b"a%", b"a\\%"), (b"abc", b"%%%"), (b"abc", b"%_%_%_%_"),
                 (b"\x00\xff", b"%\xff"), (b"abc", b"a%\\"), (b"abc", b"a%c"), (b"aXbXc", b"%X_X%"),
                 (b"ab", b"ab%%"), (b"ab", b"_b_")):
        add(case("bytealike", ["bytea", "bytea"], [s.hex(), p.hex()]))
        add(case("byteanlike", ["bytea", "bytea"], [s.hex(), p.hex()]))
    for n in (-32768, -1, 0, 1, 256, 32767):
        add(case("int2_bytea", ["int2"], [n]))
    for n in INTS4:
        add(case("int4_bytea", ["int4"], [n]))
    for n in INTS8:
        add(case("int8_bytea", ["int8"], [n]))
    for v in ENCODE_DATA:
        for e in ENCODINGS:
            add(case("binary_encode", ["bytea", "text"], [v, e]))
    for e, inputs in DECODE_INPUTS.items():
        for s in inputs:
            add(case("binary_decode", ["text", "text"], [s, e]))
    for s in ("00", "x"):
        for e in ("nope", "BASE32HEX", "Escape"):
            add(case("binary_decode", ["text", "text"], [s, e]))
    return cases


def varbit_corpus():
    cases = []
    add = cases.append
    for s in BIT_INPUTS:
        for tm in (-1, 3, 4, 12):
            add(case("bit_in", ["cstring", "oid", "int4"], [s, 0, tm]))
        for tm in (-1, 2, 3, 12):
            add(case("varbit_in", ["cstring", "oid", "int4"], [s, 0, tm]))
    for v in BITS:
        add(case("bit_out", ["bit"], [v]))
        add(case("varbit_out", ["varbit"], [v]))
        for p in ("bit_bit_count", "bitlength", "bitoctetlength", "bitnot", "bittoint4", "bittoint8"):
            add(case(p, ["bit"], [v]))
        for ln in (-1, 0, 2, 3, 8, 64):
            for ex in (False, True):
                add(case("bit", ["bit", "int4", "bool"], [v, ln, ex]))
                add(case("varbit", ["varbit", "int4", "bool"], [v, ln, ex]))
        for sh in SHIFTS:
            add(case("bitshiftleft", ["bit", "int4"], [v, sh]))
            add(case("bitshiftright", ["bit", "int4"], [v, sh]))
        for n in (-1, 0, 1, 3, 8, 32, 64):
            add(case("bitgetbit", ["bit", "int4"], [v, n]))
            for nb in (0, 1, 2):
                add(case("bitsetbit", ["bit", "int4", "int4"], [v, n, nb]))
    for a in BIT_PAIRS:
        for b in BIT_PAIRS:
            for p in ("biteq", "bitne", "bitlt", "bitle", "bitgt", "bitge", "bitcmp", "bit_and", "bit_or", "bitxor",
                      "bitposition"):
                add(case(p, ["bit", "bit"], [a, b]))
            for p in ("biteq", "bitcmp"):
                add(case(p, ["varbit", "varbit"], [a, b]))
            add(case("bitcat", ["varbit", "varbit"], [a, b]))
    for s in ("", "1011001", "0110" * 5):
        for st in SUBSTR_STARTS:
            add(case("bitsubstr_no_len", ["bit", "int4"], [s, st]))
            for ln in SUBSTR_LENGTHS:
                add(case("bitsubstr", ["bit", "int4", "int4"], [s, st, ln]))
        for pl in ("", "00", "111"):
            for sp in (INT32_MIN, -1, 0, 1, 2, 4, 20, INT32_MAX):
                add(case("bitoverlay_no_len", ["bit", "bit", "int4"], [s, pl, sp]))
                for sl in (INT32_MIN, -1, 0, 1, 3, INT32_MAX):
                    add(case("bitoverlay", ["bit", "bit", "int4", "int4"], [s, pl, sp, sl]))
    for a in INTS4:
        for tm in (-1, 0, 1, 3, 8, 31, 32, 33, 40, 64, 70):
            add(case("bitfromint4", ["int4", "int4"], [a, tm]))
    for a in INTS8:
        for tm in (-1, 0, 1, 3, 8, 32, 63, 64, 65, 72):
            add(case("bitfromint8", ["int8", "int4"], [a, tm]))
    for ta in (["5"], ["1"], ["0"], ["-1"], ["83886080"], ["83886081"], ["5", "6"], [], ["x"]):
        add(case("bittypmodin", ["_cstring"], [ta]))
        add(case("varbittypmodin", ["_cstring"], [ta]))
    for tm in (-1, 0, 5, 83886080):
        add(case("bittypmodout", ["int4"], [tm]))
        add(case("varbittypmodout", ["int4"], [tm]))
    return cases


def uuid_corpus():
    cases = []
    add = cases.append
    for s in UUID_INPUTS:
        add(case("uuid_in", ["cstring"], [s]))
    for u in UUIDS:
        for p in ("uuid_out", "uuid_hash", "uuid_extract_version", "uuid_extract_timestamp", "uuid_bytea"):
            add(case(p, ["uuid"], [u]))
        for seed in (0, 1, -1):
            add(case("uuid_hash_extended", ["uuid", "int8"], [u, seed]))
        for u2 in UUIDS:
            for p in ("uuid_eq", "uuid_ne", "uuid_lt", "uuid_le", "uuid_gt", "uuid_ge", "uuid_cmp"):
                add(case(p, ["uuid", "uuid"], [u, u2]))
    for name, fields in INTERVALS:
        add(case("uuidv7_interval", ["interval"], [(name, fields)]))
    return cases


# reg* cases: (prosrc, argtype, values)
REG_INPUTS = {
    "regprocin": ["abs", "now", "pg_catalog.now", "nofunc", "nosch.abs", "-", "0", "1299", "99999999999", "Now",
                  "\"now\"", "\"Now\"", "pg_catalog.\"now\"", "a.b.c.d", "\"unterminated", "", "x.y.z",
                  "postgres.pg_catalog.now", "int4pl", "  now  ", "now.", ".now", "now()"],
    "regprocedurein": ["abs(int4)", "abs(integer)", "abs", "abs(int4", "abs(int4,)", "abs(\"int4)", "nofunc(int4)",
                       "nosch.abs(int4)", "abs(nosuchtype)", "now()", "pg_catalog.now( )", "-", "1397",
                       "int4pl(int4, int4)", "int4pl(int4,int4,int4)", "abs(int4) ", "abs (int4)",
                       "\"abs\"(int4)", "abs(int4[])", "abs(numeric(10,2))", "abs(none)", "abs(setof int4)",
                       "nosch.int4pl(int4,int4)", "abs(nosch.int4)", "abs(int4 int4)", "abs()"],
    "regoperin": ["+", "!!!", "nosch.+", "pg_catalog.+", "0", "551", "-", "~~", "!~~", "||/", "@@@"],
    "regoperatorin": ["+(int4,int4)", "+(int4)", "+(int4,int4,int4)", "+(int4,text)", "-(NONE,int4)",
                      "-(none,int4)", "||/(NONE,float8)", "nosch.+(int4,int4)", "+(nosuch,int4)", "0", "551",
                      "+", "pg_catalog.+(int4, int4)", "+(int4,NONE)"],
    "regclassin": ["pg_class", "nosuch", "pg_catalog.pg_class", "\"pg_class\"", "PG_CLASS", "\"PG_CLASS\"",
                   "a.b.c.d", "x.y.z", "postgres.pg_catalog.pg_class", "\"unterminated", "", "99999999999", "-",
                   "1259", "nosch.pg_class", "pg_catalog.nosuch", "public.pg_class", "pg_type_oid_index",
                   "pg_toast.pg_toast_1255"],
    "regcollationin": ["default", "\"default\"", "C", "\"C\"", "POSIX", "nocoll", "pg_catalog.\"C\"", "-", "100",
                       "nosch.\"C\"", "ucs_basic", "unicode", "x.y.z"],
    "regtypein": ["int4", "integer", "int4[]", "_int4", "varchar(10)", "character varying", "pg_catalog.int4",
                  "notype", "nosch.int4", "int4 int4", "setof int4", "", "-", "23", "double precision",
                  "timestamp(3) with time zone", "\"int4\"", "bit varying", "INT4", "int4[][]", "public.int4",
                  "anyelement", "pg_catalog.text[]", "x.y.z.w", "  int4  "],
    "regconfigin": ["simple", "pg_catalog.simple", "nocfg", "-", "3748", "nosch.simple", "\"simple\""],
    "regdictionaryin": ["simple", "pg_catalog.simple", "nodict", "-", "3765", "nosch.simple"],
    "regrolein": ["postgres", "\"postgres\"", "POSTGRES", "norole", "a.b", "-", "10", "pg_read_all_data",
                  "public", "", "\"\""],
    "regnamespacein": ["pg_catalog", "public", "nonsp", "a.b", "-", "11", "PG_CATALOG", "\"pg_catalog\"",
                       "pg_toast", ""],
    "regdatabasein": ["template1", "nodb", "a.b", "-", "1", "\"template1\"", "TEMPLATE1"],
}
REG_TO = {"to_regproc": "regprocin", "to_regprocedure": "regprocedurein", "to_regoper": "regoperin",
          "to_regoperator": "regoperatorin", "to_regclass": "regclassin", "to_regcollation": "regcollationin",
          "to_regtype": "regtypein", "to_regrole": "regrolein", "to_regnamespace": "regnamespacein",
          "to_regdatabase": "regdatabasein", "to_regtypemod": "regtypein"}
REG_OUTPUTS = {
    "regprocout": ("regproc", [0, 1299, 1397, 177, 1242, 2147483648, 4294967295, 99999]),
    "regprocedureout": ("regprocedure", [0, 1299, 1397, 177, 1242, 2014, 99999]),
    "regoperout": ("regoper", [0, 96, 551, 1209, 99999]),
    "regoperatorout": ("regoperator", [0, 96, 551, 1209, 484, 99999]),
    "regclassout": ("regclass", [0, 1259, 1247, 2662, 99999]),
    "regcollationout": ("regcollation", [0, 100, 950, 951, 99999]),
    "regtypeout": ("regtype", [0, 23, 1007, 1043, 1184, 2283, 16, 99999]),
    "regconfigout": ("regconfig", [0, 3748, 99999]),
    "regdictionaryout": ("regdictionary", [0, 3765, 99999]),
    "regroleout": ("regrole", [0, 10, 6171, 99999]),
    "regnamespaceout": ("regnamespace", [0, 11, 2200, 99, 99999]),
    "regdatabaseout": ("regdatabase", [0, 1, 99999]),
}


def reg_corpus():
    cases = []
    add = cases.append
    for prosrc, inputs in REG_INPUTS.items():
        for s in inputs:
            add(case(prosrc, ["cstring"], [s]))
    for to, base in REG_TO.items():
        for s in REG_INPUTS[base]:
            add(case(to, ["text"], [s]))
    for prosrc, (typ, oids) in REG_OUTPUTS.items():
        for o in oids:
            add(case(prosrc, [typ], [o]))
    for s in ("pg_class", "nosuch", "nosch.nosuch", "pg_catalog.nosuch", "a.b.c.d", "\"x", "pg_catalog.pg_class",
              "x.y.z", "", "PG_CLASS"):
        add(case("text_regclass", ["text"], [s]))
    return cases


# group, corpus, the session its runner needs: "catalog" (the reg* functions), "plain" (bytea_output), "none"
GROUPS = [("bytea", bytea_corpus, "plain"), ("varbit", varbit_corpus, "none"), ("uuid", uuid_corpus, "none"),
          ("reg", reg_corpus, "catalog")]

# ---------------------------------------------------------------- running

REG_TYPES = {"regproc", "regprocedure", "regoper", "regoperator", "regclass", "regcollation", "regtype",
             "regconfig", "regdictionary", "regrole", "regnamespace", "regdatabase"}


def sql_literal(s):
    return "'" + s.replace("'", "''") + "'"


def proc_table(conn):
    """(prosrc, argtype names) -> (proname, result type name) of every internal pg_proc entry."""
    q = ("SELECT string_agg(p.prosrc || '|' || p.proname || '|' || r.typname || '|' || coalesce((SELECT "
         "string_agg(t.typname, ',' ORDER BY u.ord) FROM unnest(p.proargtypes::oid[]) WITH ORDINALITY u(o, ord) "
         "JOIN pg_type t ON t.oid = u.o), ''), E'\\n') FROM pg_proc p JOIN pg_type r ON r.oid = p.prorettype "
         "WHERE p.prolang = 12")
    status, value = conn.query(q)
    assert status == "ok", value
    table = {}
    for row in value.split("\n"):
        prosrc, name, ret, args = row.split("|")
        table.setdefault((prosrc, tuple(args.split(",") if args else [])), (name, ret))
    return table


def arg_sql(v, t):
    if v is None:
        return "NULL::" + t
    if t == "bytea":
        return "'\\x{}'::bytea".format(v)
    if t == "bit":
        # the literal is a bit string of its own length (a cast to bit would mean bit(1))
        return "B'{}'".format(v)
    if t == "varbit":
        return "B'{}'::varbit".format(v)
    if t in ("int2", "int4", "int8", "oid"):
        return "({})::{}".format(v, t)
    if t in REG_TYPES:
        return "({})::oid::{}".format(v, t)
    if t == "bool":
        return "true" if v else "false"
    if t == "interval":
        return sql_literal(v[0]) + "::interval"
    if t == "_cstring":
        return sql_literal("{" + ",".join(v) + "}") + "::cstring[]"
    return sql_literal(v) + "::" + t


def quote_name(n):
    return '"' + n + '"'


def result_kind(ret):
    if ret in ("text", "cstring", "varchar", "name"):
        return "s"
    if ret == "bytea":
        return "x"
    if ret in ("bit", "varbit"):
        return "v"
    if ret == "uuid":
        return "u"
    if ret == "bool":
        return "b"
    return "i"


def run_case(conn, c, procs):
    key = (c["prosrc"], tuple(c["argtypes"]))
    if key not in procs:
        raise SystemExit("diff_bytea.py: no pg_proc entry for {} {}".format(*key))
    name, ret = procs[key]
    call = "pg_catalog.{}({})".format(quote_name(name), ", ".join(arg_sql(v, t) for v, t in zip(c["args"],
                                                                                                 c["argtypes"])))
    if ret in REG_TYPES:
        call = "({})::oid".format(call)
    elif ret == "timestamptz":
        call = "((extract(epoch FROM {}) * 1000000)::int8 - 946684800000000)".format(call)
    if c["kind"] is None:
        c["kind"] = result_kind(ret)
    if c["kind"] == "s@escape":
        conn.query("SET bytea_output = escape")
        r = conn.query("SELECT " + call)
        conn.query("SET bytea_output = hex")
        return r
    return conn.query("SELECT " + call)


def run_bytea(conn):
    procs = proc_table(conn)
    conn.query("SET client_min_messages = warning")
    out = []
    for group, build, session in GROUPS:
        results = []
        for c in build():
            status, value = run_case(conn, c, procs)
            results.append((c, status, value))
        out.append((group, session, results))
    return out


# ---------------------------------------------------------------- emission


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
    if t in ("bit", "varbit"):
        return "v:" + v
    if t == "uuid":
        return "u:" + v
    if t == "bool":
        return "w:" + ("1" if v else "0")
    if t in ("int2", "int4", "int8", "oid") or t in REG_TYPES:
        return "w:" + str(v)
    if t == "interval":
        return "iv:" + ",".join(str(x) for x in v[1])
    if t == "_cstring":
        return "ta:" + ",".join(v)
    return "s:" + esc(v)


def data_line(c, status, value):
    parts = [c["prosrc"], c["kind"]] + [arg_data(v, t) for v, t in zip(c["args"], c["argtypes"])]
    return "\t".join(parts + ["=", esc(expected(status, value))])


RUNNER = """@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_bytea.py: runs data/bytea_{group}.txt (cases from a PostgreSQL 19.0 reference
# server) through the function manager. Regenerate; do not edit. The native runner (tools/bytea/check) runs the
# same data files. Data format: tests/harness/tools/diff_bytea.py.

from debug.assert import (expectEq);
from backend.utils.error.elog import (PgError);
from backend.utils.fmgr.datum import (Datum, datumText, datumBytes, cstringArrayDatum);
from backend.utils.fmgr.fmgrapi import (FunctionCallInfo, InitFunctionCallInfoData, FunctionCallInvoke, setArg,
    setArgRef, setArgNull);
from backend.utils.fmgr.fmgr import (fmgr_info, fmgr_internal_function);
from backend.utils.fmgr.fmgrsession import (FmgrSession, BYTEA_OUTPUT_HEX, BYTEA_OUTPUT_ESCAPE);
from backend.utils.adt.datetypes import (Interval);
from backend.utils.adt.datetime_settings import (DateTimeSettings);
from backend.commands.variable import (datetimeSettings);
from backend.utils.adt.bytea import (byteain, byteaout);
from backend.utils.adt.varbit import (vbPack, varbit_out);
from backend.utils.adt.uuid import (uuid_in, uuid_out);
from backend.utils.adt.encode import (intsToBytes);
{session_imports}
# The test runs from a temporary copy, so find the data through LOUPPATH (<repo>/source, tools/env.sh).
func dataText(name: string): string {{
    let lp = runtime.env("LOUPPATH") ?? "";
    for (root in lp.split(":")) {{
        try {{
            return runtime.fs().readText(root + "/../tests/unit/adt/data/" + name);
        }} catch (Exception as e) {{
            continue;
        }}
    }}
    return "";
}}
{common}
{session_fn}
func test_bytea_{group}() {{
    let text = dataText("bytea_{group}.txt");
    expect(text != "", "data/bytea_{group}.txt not found");
    let sess = {session_expr};
    let dts = datetimeSettings("ISO, MDY", "postgres", "UTC");
    var n = 0;
    var lineno = 0;
    for (line in text.split("\\n")) {{
        lineno = lineno + 1;
        if (line == "" or line.startsWith("#")) {{ continue; }}
        let p = line.split("\\t");
        var args: list[string] = [];
        var j = 2;
        while (p[j] != "=") {{
            args.push(p[j]);
            j = j + 1;
        }}
        let got = runCase(sess, dts, p[0], p[1], args);
        expectEq(got, unesc(p[j + 1]), "bytea_{group}.txt:" + lineno.to_string() + " " + p[0]);
        n = n + 1;
    }}
    expect(n > 0, "no cases");
}}
"""

# The case logic shared by the generated runners and tools/bytea/check/main.loup (keep the two in step).
COMMON = """
func unesc(s: string): string {
    if (s.indexOf("\\\\") < 0) { return s; }
    var out: list[string] = [];
    var i = 0;
    let n = s.length();
    while (i < n) {
        let c = s.substring(i, i + 1);
        if (c == "\\\\" and i + 1 < n) {
            let d = s.substring(i + 1, i + 2);
            if (d == "t") {
                out.push("\\t");
            } else if (d == "n") {
                out.push("\\n");
            } else if (d == "r") {
                out.push("\\r");
            } else {
                out.push(d);
            }
            i = i + 2;
        } else {
            out.push(c);
            i = i + 1;
        }
    }
    return out.join("");
}

func hexBytes(h: string): bytes {
    var out: list[int] = [];
    let digits = "0123456789abcdef";
    var i = 0;
    while (i + 1 < h.length()) {
        out.push(digits.indexOf(h.substring(i, i + 1)) * 16 + digits.indexOf(h.substring(i + 1, i + 2)));
        i = i + 2;
    }
    return intsToBytes(out);
}

func bitList(s: string): list[int] {
    var out: list[int] = [];
    for (var i = 0; i < s.length(); i = i + 1) {
        if (s.substring(i, i + 1) == "1") {
            out.push(1);
        } else {
            out.push(0);
        }
    }
    return out;
}

func ints(s: string): list[int] {
    var out: list[int] = [];
    for (p in s.split(",")) { out.push(p.toInt()); }
    return out;
}

## Fill argument i from its encoding; returns false for NULL.
func setOne(edits fc: FunctionCallInfo, i: int, a: string): bool {
    if (a == "N") {
        setArgNull(edits: fc, i);
        return false;
    }
    let colon = a.indexOf(":");
    let tag = a.substring(0, colon);
    let v = a.substring(colon + 1, a.length());
    if (tag == "w") {
        setArg(edits: fc, i, v.toInt());
    } else if (tag == "x") {
        setArgRef(edits: fc, i, Datum.Bytes(hexBytes(v)));
    } else if (tag == "v") {
        setArgRef(edits: fc, i, Datum.Bytes(vbPack(bitList(v))));
    } else if (tag == "u") {
        match uuid_in(v) {
            Ok(u) => { setArgRef(edits: fc, i, Datum.Bytes(u)); }
            Err(e) => { throw PgError(e); }
        }
    } else if (tag == "iv") {
        let f = ints(v);
        setArgRef(edits: fc, i, Datum.Interval(Interval(time = f[0], day = f[1], month = f[2])));
    } else if (tag == "ta") {
        var elems: list[string] = [];
        if (v != "") { elems = v.split(","); }
        setArgRef(edits: fc, i, cstringArrayDatum(elems));
    } else {
        setArgRef(edits: fc, i, Datum.Text(unesc(v)));
    }
    return true;
}

func render(fc: FunctionCallInfo, w: int, kind: string): string {
    if (kind == "b") {
        if (w != 0) { return "t"; }
        return "f";
    }
    if (kind == "s" or kind == "s@escape") { return datumText(fc.result); }
    if (kind == "x") { return byteaout(datumBytes(fc.result), BYTEA_OUTPUT_HEX); }
    if (kind == "v") { return varbit_out(datumBytes(fc.result)); }
    if (kind == "u") { return uuid_out(datumBytes(fc.result)); }
    return w.to_string();
}

## One case's outcome in the data file's encoding.
func runCase(sess: Option[FmgrSession], dts: DateTimeSettings, prosrc: string, kind: string, args: list[string]):
        string {
    try {
        let f = fmgr_info(fmgr_internal_function(prosrc));
        var fc = InitFunctionCallInfoData(f, args.length(), 0, None, None);
        safe { fc.setDateTimeSettings(Some(dts)); }
        match sess {
            Some(s) => {
                if (kind == "s@escape") {
                    safe { s.setByteaOutput(BYTEA_OUTPUT_ESCAPE); }
                } else {
                    safe { s.setByteaOutput(BYTEA_OUTPUT_HEX); }
                }
                safe { fc.setSession(Some(s)); }
            }
            None => {}
        }
        var anyNull = false;
        for (var i = 0; i < args.length(); i = i + 1) {
            if (not setOne(edits: fc, i, args[i])) { anyNull = true; }
        }
        if (anyNull and f.fn_strict) { return "null"; }
        let w = FunctionCallInvoke(edits: fc);
        if (fc.isnull) { return "null"; }
        return "ok|" + render(fc, w, kind);
    } catch (PgError as ex) {
        let e = ex.edata;
        return "err|" + e.sqlstate + "|" + e.file + "|" + e.line.to_string() + "|" + e.routine + "|" + e.message
            + "|" + e.detail + "|" + e.hint;
    } catch (Exception as ex) {
        return "exception|" + ex.message;
    }
}
"""

SESSION_IMPORTS = """from backend.catalog.catboot import (bootstrapCatalog, defaultBootstrapParams);
from backend.utils.cache.syscache import (sysCacheFor);
from backend.parser.analyze import (analysisEnv);
from backend.parser.parse_type import (parserFmgrSession);
"""

SESSION_FN = """
## The reg* cases' session: the bootstrap catalog (superuser "postgres"), search path pg_catalog, public.
func catalogSession(): Option[FmgrSession] {
    let boot = bootstrapCatalog(defaultBootstrapParams("postgres"));
    let env = analysisEnv(sysCacheFor(boot.version), [11, 2200]);
    let s: FmgrSession = parserFmgrSession(env);
    return Some(s);
}
"""

PLAIN_IMPORTS = """from backend.catalog.catboot import (bootstrapCatalog, defaultBootstrapParams);
from backend.utils.cache.syscache import (sysCacheFor);
"""

PLAIN_SESSION_FN = """
## A session without catalog lookups (for bytea_output): the bootstrap catalog's cache, no search path.
func plainSession(): Option[FmgrSession] {
    let boot = bootstrapCatalog(defaultBootstrapParams("postgres"));
    let s: FmgrSession = FmgrSession(sysCacheFor(boot.version), []);
    return Some(s);
}
"""

NO_SESSION_FN = """
func noSession(): Option[FmgrSession] { return None; }
"""


def emit_bytea_loup(groups, outdir):
    datadir = os.path.join(outdir, "data")
    os.makedirs(datadir, exist_ok=True)
    written = []
    for group, session, results in groups:
        path = os.path.join(datadir, "bytea_{}.txt".format(group))
        with open(path, "w", encoding="utf-8") as f:
            f.write("# GENERATED by tests/harness/tools/diff_bytea.py from a PostgreSQL 19.0 reference server; "
                    "regenerate, do not edit.\n")
            if session == "catalog":
                f.write("#session\n")
            for c, status, value in results:
                f.write(data_line(c, status, value) + "\n")
        written.append((path, len(results)))
        imports, fn, expr = {"catalog": (SESSION_IMPORTS, SESSION_FN, "catalogSession()"),
                             "plain": (PLAIN_IMPORTS, PLAIN_SESSION_FN, "plainSession()"),
                             "none": ("", NO_SESSION_FN, "noSession()")}[session]
        runner = RUNNER.format(group=group, common=COMMON, session_imports=imports, session_fn=fn, session_expr=expr)
        runner = runner.replace("from debug.assert import (expectEq);", "from debug.assert import (expectEq, expect);")
        rpath = os.path.join(outdir, "generated_bytea_{}_test.lpscr".format(group))
        with open(rpath, "w", encoding="utf-8") as f:
            f.write(runner)
        written.append((rpath, len(results)))
    return written


def describe(c, status, value):
    return "{} {} -> {}".format(c["prosrc"], c["args"], expected(status, value))
