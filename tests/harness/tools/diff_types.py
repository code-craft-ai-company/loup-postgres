#!/usr/bin/env python3
"""
Differential corpus for the built-in types bool, int2, int4, int8, oid (roadmap E09.1) and, with
--float, float4 and float8 (E09.2), and with --numeric, numeric and money (E09.3).

Runs every case of a corpus -- type input strings, and calls of the types' built-in functions on
boundary values -- through a reference PostgreSQL 19.0 server over the wire protocol, and prints the
expected result per case: the output text, or the error's SQLSTATE, message and upstream source
location (file, line, routine).

    python3 -I tests/harness/tools/diff_types.py --port 55020                 # print the expectations
    python3 -I tests/harness/tools/diff_types.py --port 55020 --emit-loup tests/unit/adt
                                                     # also write tests/unit/adt/generated_*_test.lpscr
    python3 -I tests/harness/tools/diff_types.py --port 55040 --float --quiet --emit-loup tests/unit/adt
    python3 -I tests/harness/tools/diff_types.py --port 55100 --numeric --quiet --emit-loup tests/unit/adt \
        --emit-native tests/native/numeric

The generated unit tests call the Loup functions through the function manager (fmgr_info by the pg_proc
OID of the prosrc; source/backend/utils/fmgr/fmgr.loup), and compare value, SQLSTATE, message, file, line
and routine. The server must trust the connecting user (initdb -A trust).
"""
import argparse
import getpass
import os
import re
import socket
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# ---------------------------------------------------------------- wire protocol (simple query only)


class Conn:
    def __init__(self, host, port, user, database):
        self.sock = socket.create_connection((host, port))
        params = b"user\0" + user.encode() + b"\0database\0" + database.encode() + b"\0\0"
        body = struct.pack("!i", 196608) + params
        self.sock.sendall(struct.pack("!i", len(body) + 4) + body)
        for kind, payload in self.messages():
            if kind == "R" and struct.unpack("!i", payload[:4])[0] != 0:
                raise SystemExit("diff_types.py: the server asks for a password; use a trust cluster")
            if kind == "E":
                raise SystemExit("diff_types.py: connection refused: " + repr(error_fields(payload)))
            if kind == "Z":
                break

    def recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise EOFError("server closed the connection")
            buf += chunk
        return buf

    def messages(self):
        while True:
            kind = self.recv_exact(1).decode()
            (length,) = struct.unpack("!i", self.recv_exact(4))
            yield kind, self.recv_exact(length - 4)

    def query(self, sql):
        """Returns ("ok", first column of the first row) or ("err", fields dict)."""
        body = sql.encode() + b"\0"
        self.sock.sendall(b"Q" + struct.pack("!i", len(body) + 4) + body)
        result = None
        for kind, payload in self.messages():
            if kind == "D" and result is None:
                (n,) = struct.unpack("!i", payload[2:6])
                result = ("ok", None if n < 0 else payload[6:6 + n].decode())
            elif kind == "E":
                result = ("err", error_fields(payload))
            elif kind == "Z":
                return result


def error_fields(payload):
    return {chr(f[0]): f[1:].decode() for f in payload.split(b"\0") if f}


# ---------------------------------------------------------------- corpus

INPUT_STRINGS = {
    "int2": ["0", "1", "-1", "34", "  34  ", "+34", "-0", "32767", "-32768", "32768", "-32769", "100000",
             "34.5", "asdf", "    ", "", "- 1234", "4 444", "123 dt", "1_000", "1_2_3", "_100", "100_",
             "10__000", "0b100101", "0o273", "0x42F", "0X42f", "0B11", "0O17", "0b", "0o", "0x", "0x_1",
             "0b_10_0101", "0xE_FF", "0o2_73", "0b111111111111111", "0b1000000000000000", "0o77777",
             "0o100000", "0x7FFF", "0x8000", "-0b1000000000000000", "-0b1000000000000001", "-0o100000",
             "-0o100001", "-0x8000", "-0x8001", "99999abc", "\t\n 12 \r\x0b\x0c", "1 ", "0x1G",
             "00000000000000000000000000000000000000123", "--1", "+-1", "1e3", "0_1", "08", "0d10",
             "é", "1 _", "1_", " - 1"],
    "int4": ["0", "1", "-1", "2147483647", "-2147483648", "2147483648", "-2147483649", "1000000000000",
             "34.5", "asdf", "     ", "   asdf   ", "- 1234", "123       5", "", "1_000_000", "1_2_3",
             "0x1EEE_FFFF", "0o2_73", "0b_10_0101", "_100", "100_", "100__000", "0b100101", "0o273",
             "0x42F", "0b", "0o", "0x", "0b1111111111111111111111111111111", "0b10000000000000000000000000000000",
             "0o17777777777", "0o20000000000", "0x7FFFFFFF", "0x80000000", "-0b10000000000000000000000000000000",
             "-0b10000000000000000000000000000001", "-0o20000000000", "-0o20000000001", "-0x80000000",
             "-0x80000001", "99999999999abc", "999999999999999999999999999999 x", "éé 1",
             "214748364_7", "21474836_48", " +2147483647 "],
    "int8": ["0", "1", "-1", "      ", "xxx", "3908203590239580293850293850329485",
             "-1204982019841029840928340329840934", "- 123", "  345     5", "", "9223372036854775807",
             "-9223372036854775808", "9223372036854775808", "-9223372036854775809", "10000000000000000000",
             "9223372036854775809abc", "92233720368547758070", "18446744073709551615", "18446744073709551616",
             "+4567890123456789", "1_000_000", "1_2_3", "0x1EEE_FFFF", "0o2_73", "0b_10_0101", "_100", "100_",
             "100__000", "0b100101", "0o273", "0x42F", "0b", "0o", "0x",
             "0b111111111111111111111111111111111111111111111111111111111111111",
             "0b1000000000000000000000000000000000000000000000000000000000000000",
             "0o777777777777777777777", "0o1000000000000000000000", "0x7FFFFFFFFFFFFFFF", "0x8000000000000000",
             "0x8000000000000001", "0xFFFFFFFFFFFFFFFF", "0x10000000000000000", "0x7FFFFFFFFFFFFFFFx",
             "-0b1000000000000000000000000000000000000000000000000000000000000000",
             "-0b1000000000000000000000000000000000000000000000000000000000000001",
             "-0o1000000000000000000000", "-0o1000000000000000000001", "-0x8000000000000000",
             "-0x8000000000000001", "-0x8000000000000000 ", "-0x8000000000000000_0"],
    "oid": ["1234", "1235", "987", "-1040", "99999999", "5     ", "   10  ", "\t  15 \t  ", "", "    ",
            "asdfasd", "99asdfasd", "5    d", "    5d", "5    5", " - 500", "32958209582039852935",
            "-23582358720398502385", "01XYZ", "9999999999", "0", "-0", "+7", "4294967295", "4294967296",
            "-1", "-2147483648", "-2147483649", "-4294967295", "-4294967296", "18446744073709551615",
            "18446744073709551614", "18446744071562067968", "18446744071562067967", "18446744073709551616",
            "0x1F", "0X1f", " 0x1F", "0x", "0xg", "0b101", "0B2", "0b", "017", "08", "0o17", "1_000", "-0x10",
            "0xFFFFFFFF", "0x100000000", "00000000000000000000000000000000000000000000000000017", "1e3"],
    "bool": ["t", "   f           ", "true", "test", "false", "foo", "y", "yes", "yeah", "n", "no", "nay", "on",
             "off", "of", "o", "on_", "off_", "1", "11", "0", "000", "", "TrUe", "fAlse", "    true   ",
             "     FALSE", "  tru e ", "T", "F", "YES", "No", "ON", "OFF", "oN", "Of", "tr", "fa", "ye", "\ttrue\n",
             "truee", "true x", "on ", " o", "é", "1 ", " 0"],
    "int2vector": [" 1 3  5 ", "1 asdf", "50000", "", "   ", "1", "-1 -32768 32767", "1x", "1\t2", "1 2\t",
                   "+5", "- 5", "32768", "99999999999999999999999", "0x10", "1_000", "1 \u00e92", "\u00e9 1"],
    "oidvector": [" 1 2  4 ", "01 01XYZ", "01 9999999999", "", "08", "0x1F 0b11 017", "1x", "0x 5", "-1 2",
                  "1\t2", "4294967295 4294967296", "18446744073709551615", "1 \u00e9", "\u00e9 1", " 01  0x2 "],
}

VALUES = {
    "int2": ["0", "1", "-1", "7", "-3", "181", "182", "32767", "-32768"],
    "int4": ["0", "1", "-1", "7", "-3", "46341", "2147483647", "-2147483648"],
    "int8": ["0", "1", "-1", "7", "-3", "3037000500", "9223372036854775807", "-9223372036854775808"],
    "oid": ["0", "1", "2147483648", "4294967295"],
    "bool": ["t", "f"],
}
SHIFTS = ["0", "1", "3", "15", "16", "31", "32", "33", "63", "64", "-1", "-33"]
IN_RANGE = {"val": ["0", "-5", "{max}"], "base": ["-5", "{max}", "{min}"], "offset": ["0", "3", "-1", "{max}"]}
LIMITS = {"int2": ("-32768", "32767"), "int4": ("-2147483648", "2147483647"),
          "int8": ("-9223372036854775808", "9223372036854775807")}
# Extra SQL arguments that the C function ignores (pseudo-types and aggregate-only arguments).
FILLER = {"any": "0::int4", "float8": "0::float8"}

IO = {"int2": ("int2in", "int2out"), "int4": ("int4in", "int4out"), "int8": ("int8in", "int8out"),
      "oid": ("oidin", "oidout"), "bool": ("boolin", "boolout"),
      "int2vector": ("int2vectorin", "int2vectorout"), "oidvector": ("oidvectorin", "oidvectorout")}


def upstream_dir():
    here = os.path.join(ROOT, "third_party", "postgresql-19.0")
    if os.path.isdir(here):
        return here
    common = subprocess.run(["git", "-C", ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            capture_output=True, text=True).stdout.strip()
    return os.path.join(os.path.dirname(common), "third_party", "postgresql-19.0")


def fmgrtab_prosrcs(family):
    """The prosrcs the generated fmgrtab_<family>.loup implements, in table order, without the
    set-returning, input/output and vector functions (which have their own cases)."""
    text = open(os.path.join(ROOT, "source", "backend", "utils", "fmgr", "fmgrtab_{}.loup".format(family)),
                encoding="utf-8").read()
    skip = re.compile(r"^generate_series|^(bool|int2|int4|int8|oid|float4|float8)(in|out)$|vector|text$")
    return [p for p in re.findall(r'FmgrAdapter\(prosrc = "(\w+)"', text) if not skip.search(p)]


# int8.c's float casts are tested with the float functions (their results are float bit patterns).
INT8_FLOAT_CASTS = ("dtoi8", "ftoi8", "i8tod", "i8tof")


def table_prosrcs():
    """The scalar int functions (bool, int2/int4/int8, oid) the function manager implements."""
    return [p for p in fmgrtab_prosrcs("int") if p not in INT8_FLOAT_CASTS]


def pg_proc_entries():
    src = open(os.path.join(upstream_dir(), "src", "include", "catalog", "pg_proc.dat"), encoding="utf-8").read()
    by_prosrc = {}
    for m in re.finditer(r"\{(.*?)\}", src, re.S):
        kv = dict(re.findall(r"(\w+) => '((?:[^'\\]|\\.)*)'", m.group(1)))
        if "proname" not in kv:
            continue
        prosrc = kv.get("prosrc", kv["proname"])
        entry = (kv["proname"], kv.get("proargtypes", "").split(), kv["prorettype"])
        # prefer the entry whose SQL name is the C name
        if prosrc not in by_prosrc or kv["proname"] == prosrc:
            by_prosrc[prosrc] = entry
    return by_prosrc


def sql_literal(s):
    return "'" + s.replace("'", "''") + "'"


def arg_values(prosrc, argtypes):
    """Lists of argument values (strings) to try for a function."""
    if prosrc.startswith("in_range_"):
        t_val, t_off = argtypes[0], argtypes[2]
        lo, hi = LIMITS[t_val]
        olo, ohi = LIMITS[t_off]
        out = []
        for v in IN_RANGE["val"]:
            for b in IN_RANGE["base"]:
                for o in IN_RANGE["offset"]:
                    for sub in ["t", "f"]:
                        for less in ["t", "f"]:
                            out.append([v.format(max=hi, min=lo), b.format(max=hi, min=lo),
                                        o.format(max=ohi, min=olo), sub, less])
        return out
    real = [t for t in argtypes if t not in FILLER]
    if prosrc.endswith("shl") or prosrc.endswith("shr"):
        return [[a, s] for a in VALUES[real[0]] for s in SHIFTS]
    if len(real) == 1:
        return [[a] for a in VALUES[real[0]]]
    return [[a, b] for a in VALUES[real[0]] for b in VALUES[real[1]]]


def datum(value, typ):
    if typ == "bool":
        return {"t": "1", "f": "0"}[value]
    return value


def build_cases():
    procs = pg_proc_entries()
    cases = []  # (kind, name, args (list of str), sql, family, argtypes, rettype)
    for typ, strings in INPUT_STRINGS.items():
        for s in strings:
            assert "|" not in s
            kind = "vin" if typ.endswith("vector") else "in"
            cases.append((kind, typ, [s], "SELECT {}::{}".format(sql_literal(s), typ), "input", [typ], typ))
    for prosrc in table_prosrcs():
        proname, argtypes, rettype = procs[prosrc]
        family = family_of(prosrc, argtypes)
        for args in arg_values(prosrc, argtypes):
            sqlargs, it = [], iter(args)
            for t in argtypes:
                sqlargs.append(FILLER[t] if t in FILLER else "{}::{}".format(sql_literal(next(it)), t))
            sql = "SELECT {}({})".format(quote_ident(proname), ", ".join(sqlargs))
            cases.append(("fn", prosrc, args, sql, family, [t for t in argtypes if t not in FILLER], rettype))
    return cases


def quote_ident(name):
    return '"' + name + '"' if name in ("int2", "int4", "int8", "oid", "bool", "mod", "abs") else name


def family_of(prosrc, argtypes):
    real = [t for t in argtypes if t not in FILLER]
    if prosrc.startswith("in_range_"):
        return "in_range"
    if all(t == "bool" for t in real):
        return "bool"
    if "oid" in real or prosrc in ("i8tooid", "oidtoi8"):
        return "oid"
    if len(set(real)) > 1:
        return "cross"
    return real[0]


def run(conn, cases):
    results = []
    for case in cases:
        status, value = conn.query(case[3])
        results.append((case, status, value))
    return results


def describe(case, status, value):
    kind, name, args = case[0], case[1], case[2]
    head = "{} {}({})".format(kind, name, ", ".join(repr(a) for a in args))
    if status == "ok":
        return "{} => {}".format(head, value)
    return "{} => ERROR {} {} [{}:{} {}]".format(head, value["C"], value["M"], value.get("F"), value.get("L"),
                                                  value.get("R"))


# ---------------------------------------------------------------- Loup unit-test emission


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


def case_line(case, status, value):
    kind, name, args, _sql, _family, argtypes, rettype = case
    if kind in ("in", "vin"):
        fields = [kind, name, args[0]]
        if status == "ok":
            fields += ["ok", value]
        else:
            fields += ["err", value["C"], value["F"], value["L"], value["R"], value["M"]]
        return fields
    fields = ["fn", name, ",".join(datum(a, t) for a, t in zip(args, argtypes))]
    if status == "ok":
        fields += ["ok", datum(value, rettype)]
    else:
        fields += ["err", value["C"], value["F"], value["L"], value["R"], value["M"]]
    return fields


LOUP_HEADER = """@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_types.py from a PostgreSQL 19.0 reference server: expected
# results of {what}. Regenerate; do not edit.
# Case: kind|name|args|ok|value  or  kind|name|args|err|sqlstate|file|line|routine|message, with kind
# `in` (input then output function of type `name`), `vin` (vector input/output) or `fn` (the function
# with prosrc `name` on comma-separated int Datums). Every call goes through the function manager:
# fmgr_info by the pg_proc OID of the prosrc, a FunctionCallInfo, FunctionCallInvoke.

from debug.assert import (expectEq);
from backend.utils.error.elog import (ErrorData, PgError);
from backend.utils.fmgr.fmgrapi import (FmgrInfo, FunctionCallInfo, InitFunctionCallInfoData, FunctionCallInvoke,
    setArg, InputFunctionCall, OutputFunctionCallDatum);
from backend.utils.fmgr.fmgr import (fmgr_info, fmgr_internal_function);

func ioNames(typ: string): list[string] {{
    if (typ == "bool") {{ return ["boolin", "boolout"]; }}
    if (typ == "oid") {{ return ["oidin", "oidout"]; }}
    return [typ + "in", typ + "out"];
}}

func errText(e: ErrorData): string {{
    return e.sqlstate + "|" + e.file + "|" + e.line.to_string() + "|" + e.routine + "|" + e.message;
}}

func joinFrom(parts: list[string], start: int): string {{
    var out = "";
    for (var i = start; i < parts.length(); i = i + 1) {{
        if (i > start) {{ out = out + "|"; }}
        out = out + parts[i];
    }}
    return out;
}}

func builtin(prosrc: string): FmgrInfo {{
    return fmgr_info(fmgr_internal_function(prosrc));
}}

## The input function of `names[0]` on `s`, then the output function `names[1]` on its result.
func ioText(names: list[string], s: string): string {{
    let inF = builtin(names[0]);
    let outF = builtin(names[1]);
    try {{
        let v = InputFunctionCall(inF, Some(s), 0, -1);
        return "ok|" + OutputFunctionCallDatum(outF, v.value);
    }} catch (PgError as e) {{
        return "err|" + errText(e.edata);
    }}
}}

## The function with prosrc `name` on the int Datums `args` (comma-separated; missing ones are 0).
func callText(name: string, args: string): string {{
    let f = builtin(name);
    var fc = InitFunctionCallInfoData(f, f.fn_nargs, 0, None, None);
    var given: list[string] = [];
    if (args != "") {{ given = args.split(","); }}
    for (var i = 0; i < f.fn_nargs; i = i + 1) {{
        if (i < given.length()) {{ setArg(edits: fc, i, int.parse(given[i])); }} else {{ setArg(edits: fc, i, 0); }}
    }}
    try {{
        let d = FunctionCallInvoke(edits: fc);
        return "ok|" + d.to_string();
    }} catch (PgError as e) {{
        return "err|" + errText(e.edata);
    }}
}}

func actualFor(parts: list[string]): string {{
    let kind = parts[0];
    let name = parts[1];
    if (kind == "vin" or kind == "in") {{ return ioText(ioNames(name), parts[2]); }}
    return callText(name, parts[2]);
}}

func checkCases(cases: list[string]) {{
    for (c in cases) {{
        let parts = c.split("|");
        expectEq(actualFor(parts), joinFrom(parts, 3), c);
    }}
}}
"""


def emit_loup(results, outdir):
    groups = {}
    for case, status, value in results:
        groups.setdefault(case[4], []).append("|".join(case_line(case, status, value)))
    written = []
    for family, lines in sorted(groups.items()):
        what = {"input": "the input/output functions on a corpus of input strings",
                "cross": "the cross-type int2/int4/int8 functions on boundary values",
                "in_range": "the in_range window support functions"}.get(
            family, "the {} functions on boundary values".format(family))
        out = [LOUP_HEADER.format(what=what)]
        chunk = 400
        for i in range(0, len(lines), chunk):
            n = i // chunk
            out.append("func cases{}(): list[string] {{".format(n))
            out.append("    return [")
            part = lines[i:i + chunk]
            for j, line in enumerate(part):
                out.append("        " + loup_string(line) + ("," if j < len(part) - 1 else ""))
            out.append("    ];")
            out.append("}")
            out.append("")
            out.append("func test_{}_{}() {{".format(family, n))
            out.append("    checkCases(cases{}());".format(n))
            out.append("}")
            out.append("")
        path = os.path.join(outdir, "generated_{}_test.lpscr".format(family))
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(out))
        written.append((path, len(lines)))
    return written



# ---------------------------------------------------------------- float4 / float8 (roadmap E09.2)
#
# Datums of the generated float tests are bit patterns (see source/backend/utils/fmgr/datum.loup); every float argument
# and result is fetched from the server as float4send/float8send bytes, never converted in Python.

FLOAT8_VALUES = ["0", "-0", "1", "-1", "0.5", "-0.5", "2", "3", "10", "27", "144", "-2.5", "0.1", "0.45", "1.1",
                 "-34.84", "1004.3", "1.2345678901234e+200", "1.2345678901234e-200", "1e308",
                 "1.7976931348623157e308", "2.2250738585072014e-308", "5e-324", "-5e-324", "3.141592653589793",
                 "1e-10", "1e10", "123456.789", "30", "45", "60", "90", "120", "135", "150", "180", "210", "225",
                 "240", "270", "300", "315", "330", "360", "-90", "-1000", "720.5", "1e17", "Infinity",
                 "-Infinity", "NaN", "0.999999", "1.5", "2.5", "-1.5", "4503599627370497", "1e15", "1e16", "1e22",
                 "1e23", "700", "710", "-740", "-745.2", "-1000.5", "0.5e-308", "171.6", "171.7", "-170.5",
                 "-184.5", "1000", "1e-300", "-28", "6", "28", "1.2e-9", "-2.1", "2147483647.4",
                 "2147483647.6", "-2147483648.5", "-2147483648.6", "32767.4", "32767.6", "-32768.4",
                 "-32768.6", "9223372036854773760", "9223372036854775807", "-9223372036854775808.5",
                 "-9223372036854780000"]
FLOAT8_BINARY = ["0", "-0", "1", "-1", "0.5", "2", "3", "-2.5", "0.1", "1004.3", "1e308", "1e-308", "5e-324",
                 "1e200", "-1e-200", "Infinity", "-Infinity", "NaN", "1.5", "-3"]
FLOAT4_VALUES = ["0", "-0", "1", "-1", "0.5", "2", "-2.5", "0.1", "1004.3", "-34.84", "1.2345679e+20",
                 "1.2345679e-20", "3.4028235e+38", "-3.4028235e+38", "1.1754944e-38", "1e-45", "Infinity",
                 "-Infinity", "NaN", "32767.4", "32767.6", "-32768.4", "-32768.6", "2147483520", "2147483647",
                 "-2147483648.5", "-2147483900", "9223369837831520256", "9223372036854775807",
                 "-9.223372e+18", "-9223380000000000000", "16777217", "3", "1e10"]
FLOAT4_BINARY = ["0", "-0", "1", "-1", "0.5", "3", "0.1", "1004.3", "3.4028235e+38", "1e-38", "1e-45", "1e20",
                 "Infinity", "-Infinity", "NaN", "-2.5"]
FLOAT_INT_VALUES = {"int2": ["0", "1", "-1", "32767", "-32768"],
                    "int4": ["0", "1", "-1", "16777217", "16777219", "2147483647", "-2147483648"],
                    "int8": ["0", "-1", "16777217", "9007199254740993", "9007199791611905", "9223372036854775807",
                             "-9223372036854775808", "4611686018427388416"]}
WIDTH_BUCKET = [["5.5", "0", "10", "7"], ["-1", "0", "10", "7"], ["10", "0", "10", "7"], ["NaN", "0", "10", "7"],
                ["0", "0", "10", "7"], ["9.999999999999998", "0", "10", "10"], ["5", "10", "0", "4"],
                ["10", "10", "0", "4"], ["0", "10", "0", "4"], ["11", "10", "0", "4"], ["NaN", "10", "0", "4"],
                ["1", "0", "10", "0"], ["1", "0", "10", "-1"], ["1", "NaN", "10", "3"], ["1", "0", "Infinity", "3"],
                ["1", "5", "5", "3"], ["10", "0", "10", "2147483647"], ["0", "10", "0", "2147483647"],
                ["1e308", "-1.7e308", "1.7e308", "100"], ["-1e308", "1.7e308", "-1.7e308", "100"],
                ["Infinity", "0", "10", "5"], ["-Infinity", "0", "10", "5"], ["3.3", "1.1", "5.5", "4"]]
IN_RANGE_FLOAT = {"val": ["0", "-5", "NaN", "Infinity"], "base": ["-5", "NaN", "Infinity", "-Infinity", "1e308"],
                  "offset": ["0", "3", "-1", "NaN", "Infinity", "1e308"]}
FLOAT_INPUTS = {
    "float8": ["    0.0   ", "1004.30  ", "   -34.84", "1.2345678901234e+200", "1.2345678901234e-200", "10e400",
               "-10e400", "10e-400", "-10e-400", "2.2250738585072014E-308", "", "     ", "xyz", "5.0.0", "5 . 0",
               "5.   0", "    - 3", "123           5", "34.5", "1e4000", "NaN", "nan", "   NAN  ", "infinity",
               "          -INFINiTY   ", "N A N", "NaN x", " INFINITY    x", "Infinity", "-Infinity", "inf",
               "-inf", "+inf", "+Infinity", "INF x", "infinit", "nan(123)", "-nan", "nan(", "0x1p-1074",
               "0x1.8p1", "0X1P3", "0x", "0x.p1", "1e", "1e+", ".5", "5.", "-.5e1", ".", "-", "+", "1_000",
               "1,5", "1e23", "0.1", "-0", "-0.0", "5e-324", "4.9e-324", "2e-324", "3e-324",
               "2.4703282292062328e-324", "1.7976931348623157e308", "1.7976931348623158e308",
               "1.7976931348623159e308", "9007199254740993", "123456789012345678901234567890",
               "0.000000000000000000000000000000000000000000001", "1" + "0" * 330, "1" + "0" * 400 + "e-400",
               "2.2250738585072011e-308", "\t\n 1.5 \r\x0b\x0c", "1.5é", "é1", "1e999999999999",
               "0e999999999999", "1e-999999999999", "4.35", "0.30000000000000004", "1e-5", "100000000000000",
               "1e15", "123456789012345.6", "8.98846567431158e307"],
    "float4": ["    0.0", "1004.30   ", "     -34.84    ", "1.2345678901234e+20", "1.2345678901234e-20", "10e70",
               "-10e70", "10e-70", "-10e-70", "10e400", "-10e400", "10e-400", "-10e-400", "", "       ", "xyz",
               "5.0.0", "5 . 0", "5.   0", "     - 3.0", "123            5", "34.5", "1e400", "NaN", "nan",
               "   NAN  ", "infinity", "          -INFINiTY   ", "N A N", "NaN x", " INFINITY    x",
               "7.038531e-26", "1.00000005960464477539062499", "1.000000059604644775390625",
               "1.00000005960464477539062501", "3.4028235e38", "3.4028236e38", "3.40282356779733661637539395458142568448e38",
               "3.40282356779733661637539395458142568449e38", "1.4e-45", "7e-46", "7.1e-46", "1e-45",
               "1.17549435e-38", "0x1p-149", "0x1.fffffep127", "0x1.ffffffp127", "16777217", "8.589973e9",
               "1.18e-38", "5e-39", "-0", "0.1", "2147483647", "9223372036854775807", "1e-5", "100000",
               "1000000", "1.5e", "inf", "-inf", "1e39", "é", "1" + "0" * 50]}
FLOAT_OUT_EFD = ["1", "0", "-15", "3", "-1", "-5"]
FLOAT8_OUT_VALUES = FLOAT8_VALUES + ["1e-4", "9.99999e-5", "0.0001234", "999999.5", "9999995", "123456.5",
                                     "0.30000000000000004", "1e100", "1152921504606846976", "4.35", "2.675",
                                     "1.0000000000000002", "0.9999999999999999", "8.98846567431158e307"]
FLOAT4_OUT_VALUES = FLOAT4_VALUES + ["1e-4", "9.99999e-5", "0.0001234", "999999.5", "1234567", "123456.5", "4.35",
                                     "1.0000001", "0.99999994", "7.038531e-26", "1e-40", "100000", "1000000"]
# Functions whose expected result may differ in the last places: glibc 2.43's cbrt is its own code (up to 3 ulp
# from the correctly rounded result, which source/port/libm.loup returns). Every other math function is exact.
APPROX_ULPS = {"dcbrt": 3}
FLOAT_QUOTE = ("float4", "float8", "abs", "mod", "int2", "int4", "int8")


def float_table_prosrcs():
    return fmgrtab_prosrcs("float") + [p for p in fmgrtab_prosrcs("int") if p in INT8_FLOAT_CASTS]


def send_bits(conn, typ, text):
    """The Datum (bit pattern) of `text` read as float4/float8, from the server."""
    status, value = conn.query("SELECT {}send({}::{})".format(typ, sql_literal(text), typ))
    assert status == "ok", (typ, text, value)
    v = int(value[2:], 16)
    if typ == "float8" and v >= 1 << 63:
        v -= 1 << 64
    return str(v)


def float_arg_lists(prosrc, argtypes):
    if prosrc == "width_bucket_float8":
        return WIDTH_BUCKET
    if prosrc.startswith("in_range_"):
        out = []
        for v in IN_RANGE_FLOAT["val"]:
            for b in IN_RANGE_FLOAT["base"]:
                if argtypes[1] == "float4" and b == "1e308":
                    continue
                for o in IN_RANGE_FLOAT["offset"]:
                    for sub in ["t", "f"]:
                        for less in ["t", "f"]:
                            out.append([v, b, o, sub, less])
        return out
    if len(argtypes) == 0:
        return [[]]

    def pool(t, binary):
        if t == "float8":
            return FLOAT8_BINARY if binary else FLOAT8_VALUES
        if t == "float4":
            return FLOAT4_BINARY if binary else FLOAT4_VALUES
        return FLOAT_INT_VALUES[t]
    if len(argtypes) == 1:
        return [[a] for a in pool(argtypes[0], False)]
    return [[a, b] for a in pool(argtypes[0], True) for b in pool(argtypes[1], True)]


def float_family(prosrc, argtypes, rettype):
    types = set(argtypes + [rettype])
    if prosrc in APPROX_ULPS or prosrc.startswith("d") and prosrc not in ("dtof", "dtoi2", "dtoi4", "dtoi8"):
        return "float_math"
    if types <= {"float8", "bool", "int4"} and prosrc not in ("i4tod",):
        return "float8"
    if types <= {"float4", "bool", "int4"} and prosrc not in ("i4tof",):
        return "float4"
    return "float_cross"


class FloatDatums:
    def __init__(self, conn):
        self.conn = conn
        self.cache = {}

    def get(self, typ, text):
        if typ not in ("float4", "float8"):
            return {"t": "1", "f": "0"}.get(text, text) if typ == "bool" else text
        key = (typ, text)
        if key not in self.cache:
            self.cache[key] = send_bits(self.conn, typ, text)
        return self.cache[key]


def regress_float_corpus():
    """From the vendored regress float4.sql / float8.sql: the bit patterns of their shortest-output tests
    (x'...' literals) and the strings they read as float4 / float8."""
    sqldir = os.path.join(ROOT, "tests", "upstream", "src", "test", "regress", "sql")
    bits = {"float4": [], "float8": []}
    strings = {"float4": [], "float8": []}
    for typ in ("float4", "float8"):
        text = open(os.path.join(sqldir, typ + ".sql"), encoding="utf-8").read()
        width = 8 if typ == "float4" else 16
        for h in re.findall(r"x'([0-9a-fA-F]+)'", text):
            if len(h) == width and h not in bits[typ]:
                bits[typ].append(h)
        for pat in (r"VALUES \('([^']*)'\)", r"'([^']*)'::" + typ, typ + r" '([^']*)'"):
            for lit in re.findall(pat, text):
                if lit not in strings[typ] and lit not in FLOAT_INPUTS[typ]:
                    strings[typ].append(lit)
    return bits, strings


def bits_datum(typ, h):
    v = int(h, 16)
    if typ == "float8" and v >= 1 << 63:
        v -= 1 << 64
    return v


def bits_literal(typ, h):
    """A decimal string the server reads back to exactly these bits (NaN/Infinity by name)."""
    if typ == "float8":
        f = struct.unpack(">d", bytes.fromhex(h))[0]
    else:
        f = struct.unpack(">f", bytes.fromhex(h))[0]
    if f != f:
        return "NaN"
    return repr(f).replace("inf", "Infinity")


def run_float(conn):
    """Float corpus: returns case lines (without the Loup quoting), grouped by family."""
    datums = FloatDatums(conn)
    procs = pg_proc_entries()
    groups = {}
    regress_bits, regress_strings = regress_float_corpus()
    conn.query("SET extra_float_digits = 1")
    # Input then output, at each extra_float_digits setting.
    for efd in FLOAT_OUT_EFD:
        conn.query("SET extra_float_digits = {}".format(efd))
        for typ, strings in FLOAT_INPUTS.items():
            for s in strings:
                if efd not in ("1", "0") and "e4" not in s and len(s) > 40:
                    continue
                status, value = conn.query("SELECT {}::{}".format(sql_literal(s), typ))
                line = ["in", typ, efd, s]
                line += ["ok", value] if status == "ok" else ["err", value["C"], value["F"], value["L"], value["R"],
                                                             value["M"]]
                groups.setdefault("float_input", []).append(line)
        for typ, values in (("float8", FLOAT8_OUT_VALUES), ("float4", FLOAT4_OUT_VALUES)):
            for v in values:
                status, value = conn.query("SELECT {}::{}".format(sql_literal(v), typ))
                if status != "ok":
                    continue
                groups.setdefault("float_output", []).append(["out", typ, efd, datums.get(typ, v), "ok", value])
        for typ, hexes in regress_bits.items():
            for h in hexes:
                lit = bits_literal(typ, h)
                status, value = conn.query("SELECT {}::{}".format(sql_literal(lit), typ))
                if status != "ok" or (lit != "NaN" and int(datums.get(typ, lit)) != bits_datum(typ, h)):
                    continue
                groups.setdefault("float_regress", []).append(["out", typ, efd, str(bits_datum(typ, h)), "ok",
                                                               value])
        for typ, lits in regress_strings.items():
            for lit in lits:
                status, value = conn.query("SELECT {}::{}".format(sql_literal(lit), typ))
                line = ["in", typ, efd, lit]
                line += ["ok", value] if status == "ok" else ["err", value["C"], value["F"], value["L"], value["R"],
                                                             value["M"]]
                groups.setdefault("float_regress", []).append(line)
    conn.query("SET extra_float_digits = 1")
    # Functions on boundary values; float results compared as bit patterns.
    for prosrc in float_table_prosrcs():
        proname, argtypes, rettype = procs[prosrc]
        family = float_family(prosrc, argtypes, rettype)
        for args in float_arg_lists(prosrc, argtypes):
            sqlargs = ["{}::{}".format(sql_literal(a), t) for a, t in zip(args, argtypes)]
            name = '"' + proname + '"' if proname in FLOAT_QUOTE else proname
            call = "{}({})".format(name, ", ".join(sqlargs))
            if rettype in ("float4", "float8"):
                call = "{}send({})".format(rettype, call)
            status, value = conn.query("SELECT " + call)
            line = ["fn", prosrc, ",".join(datums.get(t, a) for a, t in zip(args, argtypes))]
            if status == "ok":
                if rettype in ("float4", "float8"):
                    v = int(value[2:], 16)
                    if rettype == "float8" and v >= 1 << 63:
                        v -= 1 << 64
                    value = str(v)
                elif rettype == "bool":
                    value = {"t": "1", "f": "0"}[value]
                if rettype == "float8" and (int(value) & (2**63 - 1)) > 0x7FF0000000000000:
                    line += ["nan8"]
                elif rettype == "float4" and (int(value) & 0x7FFFFFFF) > 0x7F800000:
                    line += ["nan4"]
                elif prosrc in APPROX_ULPS:
                    line += ["approx", value, str(APPROX_ULPS[prosrc])]
                else:
                    line += ["ok", value]
            else:
                line += ["err", value["C"], value["F"], value["L"], value["R"], value["M"]]
            groups.setdefault(family, []).append(line)
    return groups


FLOAT_LOUP_HEADER = """@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_types.py from a PostgreSQL 19.0 reference server: expected
# results of {what}. Regenerate; do not edit.
# Case: kind|name|...|ok|value  or  ...|err|sqlstate|file|line|routine|message. Kinds:
#   in|type|extra_float_digits|input        the input function, then the output function
#   out|type|extra_float_digits|datum       the output function
#   fn|prosrc|datums                        the function through the function manager (fmgr_info by the
#                                           prosrc's pg_proc OID); float Datums are bit patterns
#                                           (float8: int64, float4: uint32), bool 0/1
# `approx|datum|ulps` accepts a float result within `ulps` units in the last place (cbrt: glibc 2.43's is
# not correctly rounded and ours is; see source/port/libm.loup).
# `nan8` / `nan4`: the result is a float8 / float4 NaN (any sign or payload).

from debug.assert import (expectEq);
from backend.utils.error.elog import (ErrorData, PgError);
from backend.utils.fmgr.fmgrapi import (FmgrInfo, FunctionCallInfo, InitFunctionCallInfoData, FunctionCallInvoke,
    setArg, InputFunctionCall, OutputFunctionCall, OutputFunctionCallDatum);
from backend.utils.fmgr.fmgr import (fmgr_info, fmgr_internal_function);
from backend.utils.adt.float import (set_extra_float_digits);

func errText(e: ErrorData): string {{
    return e.sqlstate + "|" + e.file + "|" + e.line.to_string() + "|" + e.routine + "|" + e.message;
}}

func joinFrom(parts: list[string], start: int): string {{
    var out = "";
    for (var i = start; i < parts.length(); i = i + 1) {{
        if (i > start) {{ out = out + "|"; }}
        out = out + parts[i];
    }}
    return out;
}}

# NaN bit patterns: float8 (as int64) and float4 (as uint32).
func isNanDatum(d: int, f4: bool): bool {{
    if (f4) {{ return (d & 2147483647) > 2139095040; }}
    return (d & 9223372036854775807) > 9218868437227405312;
}}

func ulpDistance(a: int, b: int): int {{
    if ((a < 0) != (b < 0)) {{ return 9223372036854775807; }}
    if (a > b) {{ return a - b; }}
    return b - a;
}}

func builtin(prosrc: string): FmgrInfo {{
    return fmgr_info(fmgr_internal_function(prosrc));
}}

func ioText(kind: string, name: string, arg: string): string {{
    let outF = builtin(name + "out");
    if (kind == "out") {{ return "ok|" + OutputFunctionCall(outF, int.parse(arg)); }}
    try {{
        let v = InputFunctionCall(builtin(name + "in"), Some(arg), 0, -1);
        return "ok|" + OutputFunctionCallDatum(outF, v.value);
    }} catch (PgError as e) {{
        return "err|" + errText(e.edata);
    }}
}}

func checkCase(c: string) {{
    let parts = c.split("|");
    let kind = parts[0];
    let name = parts[1];
    if (kind == "in" or kind == "out") {{
        set_extra_float_digits(int.parse(parts[2]));
        let actual = ioText(kind, name, parts[3]);
        set_extra_float_digits(1);
        expectEq(actual, joinFrom(parts, 4), c);
        return;
    }}
    let f = builtin(name);
    var fc = InitFunctionCallInfoData(f, f.fn_nargs, 0, None, None);
    if (parts[2] != "") {{
        var i = 0;
        for (a in parts[2].split(",")) {{
            setArg(edits: fc, i, int.parse(a));
            i = i + 1;
        }}
    }}
    var d = 0;
    try {{
        d = FunctionCallInvoke(edits: fc);
    }} catch (PgError as e) {{
        expectEq("err|" + errText(e.edata), joinFrom(parts, 3), c);
        return;
    }}
    if (parts[3] == "nan8" or parts[3] == "nan4") {{
        expect(isNanDatum(d, parts[3] == "nan4"), c + " got " + d.to_string());
        return;
    }}
    if (parts[3] == "approx") {{
        let ok = ulpDistance(d, int.parse(parts[4])) <= int.parse(parts[5]);
        expect(ok, c + " got " + d.to_string());
        return;
    }}
    expectEq("ok|" + d.to_string(), joinFrom(parts, 3), c);
}}

func checkCases(cases: list[string]) {{
    for (c in cases) {{ checkCase(c); }}
}}
"""


def emit_float_loup(groups, outdir):
    written = []
    for family, lines in sorted(groups.items()):
        what = {"float_input": "float4in/float8in then float4out/float8out on a corpus of input strings, at "
                               "several extra_float_digits settings",
                "float_output": "float4out/float8out at several extra_float_digits settings",
                "float_regress": "float4out/float8out on the bit patterns of regress float4.sql/float8.sql, and "
                                 "float4in/float8in on the strings those files read, at several extra_float_digits "
                                 "settings",
                "float_math": "the float8 math functions (roots, powers, logarithms, trigonometric, "
                              "hyperbolic, error and gamma functions, rounding) on boundary values",
                "float_cross": "the float casts and mixed float4/float8 operators on boundary values"}.get(
            family, "the {} functions on boundary values".format(family))
        out = [FLOAT_LOUP_HEADER.format(what=what).replace("from debug.assert import (expectEq);",
                                                           "from debug.assert import (expectEq, expect);")]
        chunk = 400
        for i in range(0, len(lines), chunk):
            n = i // chunk
            out.append("func cases{}(): list[string] {{".format(n))
            out.append("    return [")
            part = lines[i:i + chunk]
            for j, line in enumerate(part):
                out.append("        " + loup_string("|".join(line)) + ("," if j < len(part) - 1 else ""))
            out.append("    ];")
            out.append("}")
            out.append("")
            out.append("func test_{}_{}() {{".format(family, n))
            out.append("    checkCases(cases{}());".format(n))
            out.append("}")
            out.append("")
        path = os.path.join(outdir, "generated_{}_test.lpscr".format(family))
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(out))
        written.append((path, len(lines)))
    return written



# ---------------------------------------------------------------- numeric / money (roadmap E09.3)
#
# Cases call the built-in functions by prosrc through the function manager (fmgrtab_numeric.loup). Each argument is encoded for the Loup
# side as `N:text` (a numeric, read with numeric_in), `W:int` (a by-value Datum: integers, bool 0/1,
# money as its int64, float8/float4 as bit patterns), `S:text` (cstring) or `Z:` (NULL). A plain string
# argument is sent to the server as the literal 'text'::type, so the server's value is the one the Loup
# side reads; an NExpr argument is an SQL expression whose value the server computes first (its text
# output, which keeps the display scale, is then the literal on both sides).


class NExpr:
    def __init__(self, sql):
        self.sql = sql


NUM_BIN = ["0", "0.00", "1", "-1", "2", "-3.75", "0.5", "7", "10", "0.1", "0.9", "1.1", "4.2", "12.345", "-17.5",
           "9999.9999", "10000", "100000000", "1e20", "-1e-20", "0.000001", "123456789.123456789",
           "99999999999999999999", "12345678901234567890.0987654321", "3.14159265358979323846", "1e-100",
           "-2.5e50", "NaN", "Infinity", "-Infinity"]
NUM_CMP = ["0", "0.000", "1", "1.0", "-1", "0.5", "-0.5", "1e20", "-1e20", "1e-20", "99999999.99999999",
           "100000000", "NaN", "Infinity", "-Infinity", "-0"]
NUM_POW = ["0", "1", "-1", "2", "-2", "0.5", "3.7", "-3", "10", "0.001", "1.000001", "123.456", "1e10", "2.5",
           "-0.5", "NaN", "Infinity", "-Infinity"]
NUM_EXTRA = ["0.0", "-0.0", "0.00000001", "0.99999999", "1.00000001", "5.5", "-5.5", "6.5", "-6.5", "0.05", "0.15",
             "0.25", "0.35", "2.675", "9.995", "99.5", "999.5", "9999.5", "99999.5", "-99999.5", "0.00005",
             "0.000049999", "1234567.891", "4.5e131071", "5.5e131071", "9.9e131071", "5e-16383", "1e-16383",
             "1e131071", "-1e131071", "32767.5", "-32768.5", "32767.4", "-32768.4", "2147483647.5",
             "-2147483648.5", "2147483647.4", "-2147483648.4", "9223372036854775807.4", "9223372036854775807.5",
             "-9223372036854775808.4", "-9223372036854775808.5", "18446744073709551615", "18446744073709551616",
             "-0.4", "-0.6", "4294967295.5", "1e308", "1e309", "-1e309", "1e-400", "2.2250738585072014e-308",
             "3.4028235e38", "3.4028236e38", "1e39", "1e-46", "123456789012345678", "0.1234567890123456789",
             "9.999999999999999999", "1.234567e-89", "1.2345678e-28", "590489.45235237", "6000", "6001", "-6000",
             "5999.9", "-5000", "-10000", "1234.5678", "32.999", "-32.999", "123.456", "-123.456",
             "1.000000000000003", "1.000000000000004", "96627521408608.56340355805", "96627521408608.56340355806",
             "515549506212297735.073688290367", "515549506212297735.073688290368",
             "8015491789940783531003294973900306", "8015491789940783531003294973900307",
             "0.349873948359354029493948309745709580730482050975", "0.99949452", "1.00049687395",
             "1234.567890123456789", "5.80397490724e5", "9.342536355e34", "3.4634998359873254962349856073435545",
             "10.00000000000000000", "10.00000000000000001", "110123.12475871856128",
             "-1123.12471856128", "-13.000000000000000", "1.1000", "1e100", "1.1234500",
             "110123.12475871856128000", "-1123.124718561280000000", "-13.00000000000000000000"]
NUM_SCALES = ["-131073", "-131072", "-131071", "-1000000", "-3", "-1", "0", "1", "2", "5", "20", "16381", "16382",
              "16383", "1000000"]
# (precision, scale) of the typmod tests
NUM_TYPMODS = [(3, -6), (3, -3), (3, 0), (3, 3), (3, 6), (4, 4), (5, 2), (10, 0), (1, 0), (1000, 800),
               (1000, 1000), (2, -1), (1, -1000), (1000, -1000), (15, 5)]
NUM_TYPMOD_VALUES = ["123456", "654321", "2345678", "7654321", "12345678", "87654321", "123456789", "987654321",
                     "123", "654", "2345", "7654", "12345", "87654", "123456", "987654", "0.123", "0.654", "2.345",
                     "7.654", "12.345", "87.654", "123.456", "987.654", "0.000123", "0.000654", "0.002345",
                     "0.007654", "0.012345", "0.087654", "0.123456", "0.987654", "0.000000123", "0.000000654",
                     "0.000002345", "0.000007654", "0.000012345", "0.000087654", "0.000123456", "0.000987654",
                     "NaN", "inf", "-inf", "999500000", "999500", "999.5", "0.9995", "0.0009995", "0.0", "0.1",
                     "1.0", "-0.9999", "0.99994", "0.99995", "0.00001", "0.00017", "0", "-0.0", "1e-1001",
                     "9.99999e999", "12345.678901", "-99999.995", "1e-20"]
NUM_INPUTS = [" 123", "   3245874    ", "  -93853", "555.50", "-555.50", "NaN ", "        nan", " inf ", " +inf ",
              " -inf ", " Infinity ", " +inFinity ", " -INFINITY ", "12_000_000_000", "12_000.123_456",
              "23_000_000_000e-1_0", ".000_000_000_123e1_0", ".000_000_000_123e+1_1", "0b10001110111100111100001001010",
              "  -0B_1010_1011_0101_0100_1010_1001_1000_1100_1110_1011_0001_1111_0000_1010_1101_0010  ",
              "  +0o112402761777 ", "-0O0012_5524_5230_6334_3167_0261", "-0x0000000000000000000000000deadbeef",
              " 0X_30b1_F33a_6DF0_bD4E_64DF_9BdA_7D15 ", "     ", "   1234   %", "xyz", "- 1234", "5 . 0",
              "5. 0   ", "", " N aN ", "+NaN", "-NaN", "+ infinity", "_123", "123_", "12__34", "123_.456",
              "123._456", "1.2e_34", "1.2e34_", "1.2e3__4", "0b1112", "0c1112", "0o12345678", "0x1eg", "0x12.34",
              "0x__1234", "0x1234_", "0x12__34", "34.5", "34xyz", "1e400000", "1234.567", "0x1234.567",
              "1e1073741823", "1e1073741824", "1e-1073741824", "1e-16383", "1e-16384", "1e131071", "1e131072",
              "1e-16382", "9e131071", ".5", "5.", ".", "-.", "+.5", "-.5e-3", "1e", "1e+", "1e-", "e5", "1.2.3",
              "Infinityx", "infinit", "Inf", "-Inf", "INF", "iNfInItY", "NAN", "nAn", "nanx", "na", "  nan  x",
              "0x", "0o", "0b", "-0x", "0xg", "0x_", "0X1F", "0B101", "0O17", "+0x10", "-0b1", "0x7FFFFFFFFFFFFFFF",
              "0x8000000000000000", "0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF", "0b" + "1" * 200, "0o" + "7" * 120,
              "0x" + "f" * 200, "00000000000000000000123.4500000",
              "-0", "-0.000", "+0.0e10", "0e-5", "1_0", "1_0.0_1", "1_0e1_0", "\t\n12.5\r\x0b\x0c", "1.5é",
              "é1", "1 2", "12 ", " 12", "12e2 ", "99999999999999999999999999999999999999999999999999.5",
              "1.000000000000000000000000000000000000000000000000000000000001", "0.0000000000000000000000000001",
              "123456789012345678901234567890.123456789012345678901234567890"]
MONEY_INPUTS = ["123", "123.45", "$123.45", "$123.451", "$123.454", "$123.455", "$123.456", "$123.459",
                "1234567890", "12345678901234567", "123456789012345678", "9223372036854775807", "-12345",
                "-1234567890", "-12345678901234567", "-123456789012345678", "-9223372036854775808", "(1)",
                "($123,456.78)", "\\x0001", "192233720368547758.07", "-92233720368547758.08", "92233720368547758.07",
                "-92233720368547758.09", "92233720368547758.08", "-92233720368547758.085", "92233720368547758.075",
                "-92233720368547758.084", "92233720368547758.074", "", "   ", "x", "$", "-", "$-1", "-$1", "$ -1",
                "- $ 1", "1-", "1+", "1$", "1 )", "1 x", "+1", "+$1", "$+1", "1,000,000.00", "1,,2", ",5", ".5",
                "5.", "0.005", "-0.005", "0.004", "1.2.3", "1e5", "  $1.99  ", "$1.999", "$0.995", "12.34 -",
                "(12.34)", "((1))", "1.0.0", "$$1", "--1", "1_000", "é", "1 2", "12.345678"]
MONEY_VALUES = ["0", "1", "-1", "123.45", "-0.01", "0.5", "878.08", "92233720368547758.07", "-92233720368547758.08",
                "12345678901234567", "-12345678901234567", "90000000000000099.00", "1000000", "100", "1001.01"]
MONEY_FLOATS = ["2", "0.5", "-1", "11", "1e-300", "Infinity", "-Infinity", "NaN", "1e20", "1.175494e-38", "3", "0",
                "-0", "1.5", "0.1"]
MONEY_INTS = {"int8": ["2", "-1", "0", "11", "10", "9223372036854775807", "-9223372036854775808"],
              "int4": ["2", "-1", "0", "11", "10", "2147483647", "-2147483648"],
              "int2": ["2", "-1", "0", "11", "10", "32767", "-32768"]}
NUM_INTS = {"int2": ["0", "1", "-1", "42", "32767", "-32768"],
            "int4": ["0", "1", "-1", "42", "2147483647", "-2147483648", "10000", "99999999"],
            "int8": ["0", "1", "-1", "42", "9223372036854775807", "-9223372036854775808", "10000",
                     "100000000", "999999999999"]}
NUM_FACT = ["-1", "0", "1", "2", "3", "5", "10", "20", "25", "100", "1000", "32178", "9223372036854775807",
            "-9223372036854775808"]
NUM_WIDTH_BUCKET = [["5.0", "3.0", "4.0", "0"], ["5.0", "3.0", "4.0", "-5"], ["3.5", "3.0", "3.0", "888"],
                    ["NaN", "3.0", "4.0", "888"], ["0", "NaN", "4.0", "888"], ["2.0", "3.0", "-inf", "888"],
                    ["0.0", "Infinity", "5", "10"], ["0.0", "5", "-Infinity", "20"], ["Infinity", "1", "10", "10"],
                    ["-Infinity", "1", "10", "10"], ["0", "-1e100", "1", "10"], ["1", "1e100", "0", "10"],
                    ["1", "0", "1", "2147483647"], ["0", "1", "0", "2147483647"], ["10", "0", "10", "2147483647"],
                    ["-5.2", "-5", "10", "4"], ["-5", "-5", "10", "4"], ["4.9999", "-5", "10", "4"],
                    ["10", "-5", "10", "4"], ["10.0000001", "10", "-5", "4"], ["-5.0000001", "10", "-5", "4"],
                    ["3.2", "10", "-5", "4"], ["1.5", "1.2", "5", "3"], ["3.3", "1.1", "5.5", "4"],
                    ["1e15", "0", "1e16", "10"], ["5.5", "0", "10", "7"], ["1.234567890123456789", "1", "2", "100"],
                    ["-2147483648", "-2147483648", "2147483647", "2147483647"], ["9", "10", "100", "9"],
                    ["100", "10", "100", "9"], ["55", "10", "100", "9"], ["55", "100", "10", "9"]]
NUM_IN_RANGE = {"val": ["0", "-5", "2.5", "NaN", "Infinity", "-Infinity"],
                "base": ["-5", "1e10", "NaN", "Infinity", "-Infinity"],
                "offset": ["0", "3", "-1", "NaN", "Infinity", "-Infinity"]}
NUM_HASH_SEEDS = ["0", "1", "-1", "4242424242424242"]
NUM_FLOAT8 = ["0", "-0", "1", "-1", "0.1", "0.5", "1e15", "1.2345678901234567", "123456789012345678",
              "1.7976931348623157e308", "2.2250738585072014e-308", "5e-324", "-34.84", "1004.3", "3.141592653589793",
              "1e22", "1e23", "9007199254740993", "0.30000000000000004", "NaN", "Infinity", "-Infinity", "4.35",
              "1.2345678901234e+200", "1.2345678901234e-200", "999999999999999.5", "0.000123456789012345678"]
NUM_FLOAT4 = ["0", "-0", "1", "-1", "0.1", "0.5", "1e15", "1.2345679e+20", "1.2345679e-20", "3.4028235e+38",
              "1.1754944e-38", "1e-45", "-34.84", "1004.3", "16777217", "NaN", "Infinity", "-Infinity", "4.35",
              "123456.7", "999999.5"]
NUM_LSN = ["0", "1", "-1", "18446744073709551615", "18446744073709551616", "18446744073709551615.4",
           "18446744073709551615.5", "4294967296", "4294967295.5", "-0.4", "-0.5", "NaN", "Infinity", "-Infinity",
           "9223372036854775808", "1e19", "1e20"]


def numeric_table_prosrcs():
    """The prosrcs of the numeric family's fmgr adapters (numeric.loup, cash.loup)."""
    text = open(os.path.join(ROOT, "source", "backend", "utils", "fmgr", "fmgrtab_numeric.loup"),
                encoding="utf-8").read()
    return re.findall(r'FmgrAdapter\(prosrc = "(\w+)"', text)


def make_typmod(p, s):
    return ((p << 16) | (s & 0x7FF)) + 4


def regress_numeric_values():
    """Numeric constants of the vendored numeric.sql and numeric_big.sql: quoted literals that look numeric
    and bare numeric constants, in order of appearance, without duplicates."""
    sqldir = os.path.join(ROOT, "tests", "upstream", "src", "test", "regress", "sql")
    seen, out = set(), []
    looks = re.compile(r"^\s*[-+]?\s*(\d|\.\d|0[xXoObB]|[nN][aA][nN]|[iI][nN][fF])")
    bare = re.compile(r"(?<![\w.'\"])-?(?:\d[\d_]*(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?(?![\w.'\"])")
    for name in ("numeric.sql", "numeric_big.sql"):
        text = open(os.path.join(sqldir, name), encoding="utf-8").read()
        text = re.sub(r"--[^\n]*", "", text)
        for m in re.finditer(r"'([^'\n]*)'|" + bare.pattern, text):
            lit = m.group(1) if m.group(1) is not None else m.group(0)
            if not looks.match(lit) or "|" in lit or "~" in lit or len(lit) > 1300 or lit in seen:
                continue
            seen.add(lit)
            out.append(lit)
    return out


class NumericRunner:
    def __init__(self, conn):
        self.conn = conn
        self.procs = pg_proc_entries()
        self.cache = {}
        conn.query("SET extra_float_digits = 3")
        conn.query("SET lc_monetary = 'C'")

    def scalar(self, sql):
        status, value = self.conn.query(sql)
        assert status == "ok", (sql, value)
        return value

    def arg(self, typ, a):
        """(Loup encoding, SQL literal) of argument `a` of SQL type `typ`."""
        if a is None:
            return "Z:", "NULL::" + typ
        key = (typ, a.sql if isinstance(a, NExpr) else a, isinstance(a, NExpr))
        if key in self.cache:
            return self.cache[key]
        if typ == "cstring":
            r = ("S:" + a, sql_literal(a) + "::cstring")
        else:
            lit = a
            if isinstance(a, NExpr):
                lit = self.scalar("SELECT ({})::{}::text".format(a.sql, typ))
            sqllit = sql_literal(lit) + "::" + typ
            if typ == "numeric":
                r = ("N:" + lit, sqllit)
            elif typ in ("float4", "float8"):
                r = ("W:" + send_bits(self.conn, typ, lit), sqllit)
            elif typ == "money":
                v = int(self.scalar("SELECT cash_send({})".format(sqllit))[2:], 16)
                r = ("W:" + str(v - (1 << 64) if v >= 1 << 63 else v), sqllit)
            elif typ == "bool":
                r = ("W:" + {"t": "1", "f": "0", "true": "1", "false": "0"}[lit], sqllit)
            else:
                r = ("W:" + self.scalar("SELECT {}::text".format(sqllit)), sqllit)
        self.cache[key] = r
        return r

    def case(self, prosrc, args):
        proname, argtypes, rettype = self.procs[prosrc]
        enc = [self.arg(t, a) for t, a in zip(argtypes, args)]
        call = '"{}"({})'.format(proname, ", ".join(e[1] for e in enc))
        if rettype in ("float4", "float8"):
            call = "{}send({})".format(rettype, call)
        status, value = self.conn.query("SELECT " + call)
        rcode = {"numeric": "N", "money": "M", "text": "S", "cstring": "S"}.get(rettype, "W")
        line = [prosrc, rcode, "~".join(e[0] for e in enc)]
        if status == "ok":
            if value is None:
                value = "null"
            elif rettype in ("float4", "float8"):
                v = int(value[2:], 16)
                if rettype == "float8" and v >= 1 << 63:
                    v -= 1 << 64
                value = str(v)
            elif rettype == "bool":
                value = {"t": "1", "f": "0"}[value]
            elif rettype == "pg_lsn":
                hi, lo = value.split("/")
                v = (int(hi, 16) << 32) | int(lo, 16)
                value = str(v - (1 << 64) if v >= 1 << 63 else v)
            line += ["ok", value]
        else:
            line += ["err", value["C"], value["F"], value["L"], value["R"], value["M"]]
            if value.get("D"):
                line.append(value["D"])
        assert all("|" not in f for f in line[:3]), line
        return line


def run_numeric(conn):
    """Numeric and money corpus: returns case lines grouped by family."""
    r = NumericRunner(conn)
    listed = set(numeric_table_prosrcs())
    groups = {}

    def add(family, prosrc, args):
        assert prosrc in listed, prosrc
        line = r.case(prosrc, args)
        # cases with huge texts (e.g. -1e131071 printed in full) only where they are the point
        cap = 300000 if family.startswith("numeric_big") else 20000 if family == "numeric_corner" else 3000
        if len("|".join(line)) <= cap:
            groups.setdefault(family, []).append(line)

    regress = regress_numeric_values()
    short = [v for v in regress if len(v) <= 40]
    longer = [v for v in regress if len(v) > 40]
    # input, with and without typmods, and typmod coercion
    for s in NUM_INPUTS + [v for v in short + longer[::25] if v not in NUM_INPUTS]:
        add("numeric_input", "numeric_in", [s, "0", "-1"])
    for p, s in NUM_TYPMODS:
        tm = str(make_typmod(p, s))
        add("numeric_typmod", "numerictypmodout", [tm])
        for v in NUM_TYPMOD_VALUES:
            add("numeric_typmod", "numeric_in", [v, "0", tm])
            if v not in ("inf", "-inf", "NaN") or p == 3:
                add("numeric_typmod", "numeric", [v, tm])
    for tm in ["-1", "0", "3", "4", "5"]:
        add("numeric_typmod", "numerictypmodout", [tm])
        add("numeric_typmod", "numeric", ["12.345", tm])
    # arithmetic and comparison
    for prosrc in ("numeric_add", "numeric_sub", "numeric_mul", "numeric_div", "numeric_mod", "numeric_div_trunc"):
        for a in NUM_BIN:
            for b in NUM_BIN:
                add("numeric_arith", prosrc, [a, b])
    for prosrc in ("numeric_cmp", "numeric_eq", "numeric_ne", "numeric_lt", "numeric_le", "numeric_gt",
                   "numeric_ge", "numeric_smaller", "numeric_larger"):
        for a in NUM_CMP:
            for b in NUM_CMP:
                add("numeric_cmp", prosrc, [a, b])
    for prosrc in ("numeric_power", "numeric_log", "numeric_gcd", "numeric_lcm"):
        for a in NUM_POW:
            for b in NUM_POW:
                add("numeric_pow", prosrc, [a, b])
    # unary functions on the regress values and extras
    values = []
    for v in NUM_BIN + NUM_EXTRA + short[::8] + longer[::40]:
        if v not in values and r.conn.query("SELECT {}::numeric".format(sql_literal(v)))[0] == "ok":
            values.append(v)
    cheap = ("numeric_abs", "numeric_uminus", "numeric_uplus", "numeric_sign", "numeric_ceil", "numeric_floor",
             "numeric_inc", "numeric_scale", "numeric_min_scale", "numeric_trim_scale", "numeric_int2",
             "numeric_int4", "numeric_int8", "numeric_float4", "numeric_float8", "hash_numeric", "numeric_cash")
    for v in values:
        for prosrc in cheap:
            add("numeric_func", prosrc, [v])
        add("numeric_func", "hash_numeric_extended", [v, "0"])
        if v in NUM_BIN or v in NUM_EXTRA:
            for sc in NUM_SCALES:
                add("numeric_round", "numeric_round", [v, sc])
                add("numeric_round", "numeric_trunc", [v, sc])
        # (the transcendental functions of values near the limits are slow when interpreted; the
        # numeric_corner family has a few)
        if len(v) <= 160 and "e131071" not in v and "e-16383" not in v:
            for prosrc in ("numeric_sqrt", "numeric_exp", "numeric_ln"):
                add("numeric_math", prosrc, [v])
            add("numeric_math", "numeric_log", ["10", v])
    # the transcendental cases of numeric.sql / numeric_big.sql
    for b, p in [("10.0", "-2147483648"), ("10.0", "-2147483647"), ("10.0", "2147483647"),
                 ("117743296169.0", "1000000000"), ("3.789", "21.0000000000000000"), ("3.789", "35.0000000000000000"),
                 ("1.2", "345"), ("0.12", "-20"), ("1.000000000123", "-2147483648"), ("0.9999999999", "23300000000000"),
                 ("0.12", "-25"), ("0.5678", "-85"), ("0.9999999999", "70000000000000"), ("-1.0", "2147483646"),
                 ("-1.0", "2147483647"), ("-1.0", "2147483648"), ("-1.0", "1000000000000000"),
                 ("-1.0", "1000000000000001"), ("0.0", "0.0"), ("-12.34", "0.0"), ("12.34", "0.0"), ("0.0", "12.34"),
                 ("0.0", "-12.34"), ("-12.34", "1.2"), ("32.1", "9.8"), ("32.1", "-9.8"), ("12.3", "45.6"),
                 ("12.3", "-45.6"), ("1.234", "5678"), ("0", "-1"), ("-2", "3"),
                 ("-2", "3.3"), ("-2", "-1"), ("-2", "-1.5"), ("NaN", "0"), ("1", "NaN"), ("0", "NaN"),
                 ("NaN", "1"), ("1.0000000000000000001", "1e18"), ("2", "-1074"), ("9.99", "-0.5")]:
        add("numeric_power", "numeric_power", [b, p])
    for n in range(-20, 21):
        add("numeric_power", "numeric_power", ["10.0", str(n)])
        add("numeric_power", "numeric_power", ["0.084738", str(n)])
        add("numeric_power", "numeric_power", ["37.821637", str(n)])
        if n != 0:
            add("numeric_power", "numeric_power", ["0.06933247", "{}.342987".format(n)])
            add("numeric_power", "numeric_power", ["27.234987", "{}.230957".format(n)])
        else:
            add("numeric_power", "numeric_power", ["0.06933247", "0.342987"])
            add("numeric_power", "numeric_power", ["27.234987", "0.230957"])
        add("numeric_exp", "numeric_exp", ["{}.29837".format(n) if n else "0.29837"])
    for x in ["0.0", "1.0", "-5000", "-10000", "32.999", "-32.999", "123.456", "-123.456", "1234.5678", "5999",
              "-5999", "6000", "-6000", "0.000000001", "-0.000000001", "1e-100", "45.6789"]:
        add("numeric_exp", "numeric_exp", [x])
    add("numeric_exp", "numeric_exp", [NExpr("1.0::numeric(71,70)")])
    for p in range(1, 41):
        add("numeric_ln", "numeric_ln", ["1.0e-{}".format(p)])
        add("numeric_ln", "numeric_ln", [NExpr("1.0-'1.0e-{}'::numeric".format(p))])
        add("numeric_ln", "numeric_ln", [NExpr("1.0+'1.0e-{}'::numeric".format(p))])
        add("numeric_ln", "numeric_ln", ["1.0e{}".format(p)])
    for p in range(1, 11):
        add("numeric_ln", "numeric_ln", ["1.0e{}00".format(p)])
    for n in range(1, 101, 3):
        add("numeric_log", "numeric_log", ["10", "1e-{}".format(n)])
        add("numeric_log", "numeric_log", ["10", "1e{}".format(n)])
    for p in range(1, 51, 7):
        for d in (9, 6, 3):
            add("numeric_log", "numeric_log", ["10", "{}.0e-{}".format(d, p)])
            if p <= 40:
                add("numeric_log", "numeric_log", ["10", NExpr("1.0-'{}.0e-{}'::numeric".format(d, p))])
                add("numeric_log", "numeric_log", ["10", NExpr("1.0+'{}.0e-{}'::numeric".format(d, p))])
    for p in range(10, 51, 7):
        for d in (2, 5, 8):
            add("numeric_log", "numeric_log", ["10", "{}.0e{}".format(d, p)])
    for b, x in [("-12.34", "56.78"), ("-12.34", "-56.78"), ("12.34", "-56.78"), ("0.0", "12.34"), ("12.34", "0.0"),
                 ("1.0", "12.34"), ("1.23e-89", "6.4689e45"), ("0.99923", "4.58934e34"), ("1.000016", "8.452010e18"),
                 ("3.1954752e47", "9.4792021e-73"), ("0", "10"), ("10", "0"), ("-inf", "10"), ("10", "-inf"),
                 ("inf", "0"), ("inf", "-inf"), ("-inf", "inf"), ("inf", "inf"), ("inf", "10"), ("10", "inf"),
                 ("2", "1024"), ("2", "1e-300")]:
        add("numeric_log", "numeric_log", [b, x])
    # the num_data tables of numeric.sql (numeric(210,10)) and numeric_big.sql (numeric(1000,800))
    for name, typmod, family in (("numeric.sql", "210,10", "numeric_data"),
                                 ("numeric_big.sql", "1000,800", "numeric_big")):
        text = open(os.path.join(ROOT, "tests", "upstream", "src", "test", "regress", "sql", name),
                    encoding="utf-8").read()
        data = re.findall(r"INSERT INTO num_data VALUES \(\d+, '([^']*)'\);", text)
        vals = [NExpr("{}::numeric({})".format(sql_literal(v), typmod)) for v in data]
        for i, a in enumerate(vals):
            for j, b in enumerate(vals):
                fam = family if family == "numeric_data" else "{}_{}".format(family, i // 2)
                add(fam, "numeric_add", [a, b])
                add(fam, "numeric_sub", [a, b])
                add(fam, "numeric_mul", [a, b])
                if data[j] not in ("0", "0.0"):
                    add(fam, "numeric_div", [a, b])
            fam = family if family == "numeric_data" else "{}_math".format(family)
            absv = NExpr("abs({}::numeric({}))".format(sql_literal(data[i]), typmod))
            add(fam, "numeric_sqrt", [absv])
            if data[i] not in ("0", "0.0"):
                add(fam, "numeric_ln", [absv])
                add(fam, "numeric_log", ["10", absv])
                add(fam, "numeric_power", ["10", NExpr("ln(abs(round({}::numeric({}), 1000)))".format(
                    sql_literal(data[i]), typmod))])
    # corner cases of numeric.sql
    for prosrc, args in [("numeric_mul", ["4790999999999999999999999999999999999999999999999999999999999999999999999"
                                          "999999999999999", "9999999999999999999999999999999999999999999999999999"
                                          "999999999999999999999999999999999999"]),
                         ("numeric_mul", ["4789999999999999999999999999999999999999999999999999999999999999999999999"
                                          "999999999999999", "9999999999999999999999999999999999999999999999999999"
                                          "999999999999999999999999999999999999"]),
                         ("numeric_mul", ["4770999999999999999999999999999999999999999999999999999999999999999999999"
                                          "999999999999999", "9999999999999999999999999999999999999999999999999999"
                                          "999999999999999999999999999999999999"]),
                         ("numeric_mul", ["4769999999999999999999999999999999999999999999999999999999999999999999999"
                                          "999999999999999", "9999999999999999999999999999999999999999999999999999"
                                          "999999999999999999999999999999999999"]),
                         ("numeric_mul", [NExpr("0.1 - 2e-16383"), NExpr("0.1 - 3e-16383")]),
                         ("numeric_div", ["999999999999999999999", "1000000000000000000000"]),
                         ("numeric_div_trunc", ["999999999999999999999", "1000000000000000000000"]),
                         ("numeric_mod", ["999999999999999999999", "1000000000000000000000"]),
                         ("numeric_div_trunc", ["-9999999999999999999999", "1000000000000000000000"]),
                         ("numeric_mod", ["-9999999999999999999999", "1000000000000000000000"]),
                         ("numeric_mod", ["70.0", "70"]), ("numeric_div_trunc", ["70.0", "70"]),
                         ("numeric_div", ["70.0", "70"]), ("numeric_mod", ["12345678901234567890", "123"]),
                         ("numeric_div", ["12345678901234567890", "123"]),
                         ("numeric_div_trunc", ["12345678901234567890", "123"]),
                         ("numeric_div_trunc", [NExpr("8e18000 - 1"), NExpr("9e9000 - 1")]),
                         ("numeric_div_trunc", ["53705623790171816463", "7328412092"]),
                         ("numeric_div_trunc", ["539913372912345678", "539913372912345678"]),
                         ("numeric_div", ["1", "3"]), ("numeric_div", ["2", "3"]), ("numeric_div", ["1", "7e-1000"]),
                         ("numeric_div", ["1e-1000", "7"]), ("numeric_div", ["1", "9999999999999999.99999999"]),
                         ("numeric_div", ["123456789012345678901234567890", "1234567890123"]),
                         ("numeric_div", ["123456789012345678901234567890", "-98765432109876"]),
                         ("numeric_div", ["-1", "99999999999999999999999999999999999999999"]),
                         ("numeric_div", ["1.000000000000000000000001", "1.000000000000000000000002"]),
                         ("numeric_div", ["1e131071", "1e-16383"]), ("numeric_div", ["1e-16383", "1e131071"]),
                         ("numeric_mul", ["1e131071", "10"]), ("numeric_mul", ["1e-16383", "1e-16383"]),
                         ("numeric_mul", [NExpr("1e-8000::numeric(1000,0) + 1e-8000"), "1e-8000"]),
                         ("numeric_add", ["9.9e131071", "1e131071"]),
                         ("numeric_mod", ["1e100", "7"]), ("numeric_mod", ["-1e100", "7.5"]),
                         ("numeric_mod", ["0.000001", "0.0000003"]),
                         ("numeric_gcd", ["9223372036854775807", "-9223372036854775808"]),
                         ("numeric_gcd", ["330.000", "462"]), ("numeric_lcm", ["423282", "13176942"]),
                         ("numeric_lcm", ["9999999999999999999999999999999999999999999999999999",
                                          "9999999999999999999999999999999999999999999999999998"]),
                         ("numeric_lcm", [NExpr("10::numeric ^ 131068"), NExpr("9::numeric * 10::numeric ^ 131068")]),
                         ("numeric_sqrt", ["-1"]), ("numeric_sqrt", ["-inf"]), ("numeric_sqrt", ["1e-1000"]),
                         ("numeric_sqrt", ["1e131071"]), ("numeric_sqrt", ["0.0000000000000000001"]),
                         ("numeric_sqrt", ["99999999999999999999999999999999999999999999999999.99"]),
                         ("numeric_sqrt", ["1234567890123456789012345678901234567890123456789012345678901234567890"]),
                         ("numeric_ln", ["-12.34"]), ("numeric_ln", ["0.0"]), ("numeric_ln", ["-inf"]),
                         ("numeric_ln", ["1e-16383"]), ("numeric_ln", ["9.9e131071"])]:
        add("numeric_corner", prosrc, args)
    for args in NUM_WIDTH_BUCKET:
        add("numeric_cast", "width_bucket_numeric", args)
    for v in NUM_IN_RANGE["val"]:
        for b in NUM_IN_RANGE["base"]:
            for o in NUM_IN_RANGE["offset"]:
                for sub in ("t", "f"):
                    for less in ("t", "f"):
                        add("numeric_in_range", "in_range_numeric_numeric", [v, b, o, sub, less])
    for typ, vals in NUM_INTS.items():
        for v in vals:
            add("numeric_cast", typ + "_numeric", [v])
    for v in NUM_FLOAT8:
        add("numeric_cast", "float8_numeric", [v])
    for v in NUM_FLOAT4:
        add("numeric_cast", "float4_numeric", [v])
    for v in NUM_LSN:
        add("numeric_cast", "numeric_pg_lsn", [v])
    for v in NUM_FACT:
        add("numeric_cast", "numeric_fac", [v])
    for v in ["0", "1.5", "-12.345", "1e-20", "123456789012345678901234567890", "NaN", "Infinity", "-0.0"]:
        for seed in NUM_HASH_SEEDS:
            add("numeric_cast", "hash_numeric_extended", [v, seed])
    for a in [None, "1.5", "9223372036854775807.5", "NaN"]:
        for b in [None, "5", "9223372036854775807", "-9223372036854775808"]:
            add("numeric_cast", "int8_sum", [a, b])
    # money
    for s in MONEY_INPUTS:
        add("money", "cash_in", [s])
    for v in MONEY_VALUES:
        add("money", "cash_out", [v])
        add("money", "cash_words", [v])
        add("money", "cash_numeric", [v])
        for prosrc in ("cash_eq", "cash_ne", "cash_lt", "cash_le", "cash_gt", "cash_ge", "cash_cmp", "cash_pl",
                       "cash_mi", "cash_div_cash", "cashlarger", "cashsmaller"):
            for w in MONEY_VALUES[:9]:
                add("money", prosrc, [v, w])
        for f in MONEY_FLOATS:
            add("money", "cash_mul_flt8", [v, f])
            add("money", "cash_div_flt8", [v, f])
            add("money", "flt8_mul_cash", [f, v])
            if f != "1e-300":
                add("money", "cash_mul_flt4", [v, f])
                add("money", "cash_div_flt4", [v, f])
                add("money", "flt4_mul_cash", [f, v])
        for typ, ints in MONEY_INTS.items():
            for i in ints:
                add("money", "cash_mul_" + typ, [v, i])
                add("money", typ + "_mul_cash", [i, v])
                add("money", "cash_div_" + typ, [v, i])
    for v in ["0", "1.005", "-1.005", "12345678901234567", "92233720368547758.07", "92233720368547758.075",
              "-92233720368547758.08", "-92233720368547758.085", "NaN", "Infinity", "-Infinity", "0.004999"]:
        add("money", "numeric_cash", [v])
    for v in NUM_INTS["int4"]:
        add("money", "int4_cash", [v])
    for v in NUM_INTS["int8"] + ["92233720368547758", "92233720368547759", "-92233720368547758",
                                 "-92233720368547759"]:
        add("money", "int8_cash", [v])
    for v in ["-92233720368547758.08", "92233720368547758.07", "1.00", "1.01", "0.01", "-0.01", "20.00", "10000.00",
              "1234567.89", "11.00", "11.10", "11.11", "19.99", "20.17", "1000000000000000.00", "100.21", "999.99",
              "1000000000.13", "100000000000000.00", "110.00", "120.30", "700"]:
        add("money", "cash_words", [v])
    return groups


NUMERIC_LOUP_HEADER = """@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_types.py --numeric from a PostgreSQL 19.0 reference server:
# expected results of {what}. Regenerate; do not edit.
# Case: prosrc|R|args|ok|value  or  prosrc|R|args|err|sqlstate|file|line|routine|message[|detail]: the
# built-in with that prosrc, called through the function manager (fmgr_info by the prosrc's pg_proc OID,
# FunctionCallInvoke; a strict function given a NULL argument is not called). Arguments are `~`-separated:
# N:text (a numeric read by numeric_in), W:int (a by-value word: int, bool 0/1, money, float bit pattern),
# S:text (cstring), Z: (NULL). R says how to show the result: N numeric_out, M cash_out, W the word,
# S the string; a NULL result is `null`.

from debug.assert import (expectEq);
from backend.utils.error.elog import (ErrorData, PgError);
from backend.utils.fmgr.datum import (Datum, datumText, datumNumeric);
from backend.utils.fmgr.fmgrapi import (FmgrInfo, FunctionCallInfo, InitFunctionCallInfoData, FunctionCallInvoke,
    setArg, setArgRef, setArgNull);
from backend.utils.fmgr.fmgr import (fmgr_info, fmgr_internal_function);
from backend.utils.adt.numeric import (numeric_in, numeric_out);
from backend.utils.adt.cash import (cash_out);

func errText(e: ErrorData): string {{
    var s = e.sqlstate + "|" + e.file + "|" + e.line.to_string() + "|" + e.routine + "|" + e.message;
    if (e.detail != "") {{ s = s + "|" + e.detail; }}
    return s;
}}

func joinFrom(parts: list[string], start: int): string {{
    var out = "";
    for (var i = start; i < parts.length(); i = i + 1) {{
        if (i > start) {{ out = out + "|"; }}
        out = out + parts[i];
    }}
    return out;
}}

## Put the encoded argument `a` into argument `i` of `fc`; returns whether it is NULL.
func setEncodedArg(edits fc: FunctionCallInfo, i: int, a: string): bool {{
    let t = a.substring(0, 1);
    let v = a.substring(2, a.length());
    if (t == "N") {{
        match numeric_in(v, 0, -1) {{
            Ok(n) => {{ setArgRef(edits: fc, i, Datum.Numeric(n)); }}
            Err(e) => {{ setArgRef(edits: fc, i, Datum.Text("bad numeric argument " + v)); }}
        }}
        return false;
    }}
    if (t == "W") {{
        setArg(edits: fc, i, int.parse(v));
        return false;
    }}
    if (t == "S") {{
        setArgRef(edits: fc, i, Datum.Text(v));
        return false;
    }}
    setArgNull(edits: fc, i);
    return true;
}}

## The result of the case's call, as the corpus writes it (`ok|value` or `err|...`).
func actualFor(parts: list[string]): string {{
    let f = fmgr_info(fmgr_internal_function(parts[0]));
    var given: list[string] = [];
    if (parts[2] != "") {{ given = parts[2].split("~"); }}
    var fc = InitFunctionCallInfoData(f, given.length(), 0, None, None);
    var anyNull = false;
    for (var i = 0; i < given.length(); i = i + 1) {{
        if (setEncodedArg(edits: fc, i, given[i])) {{ anyNull = true; }}
    }}
    if (anyNull and f.fn_strict) {{ return "ok|null"; }}
    let r = parts[1];
    try {{
        let w = FunctionCallInvoke(edits: fc);
        if (fc.isnull) {{ return "ok|null"; }}
        if (r == "N") {{ return "ok|" + numeric_out(datumNumeric(fc.result)); }}
        if (r == "M") {{ return "ok|" + cash_out(w); }}
        if (r == "S") {{ return "ok|" + datumText(fc.result); }}
        return "ok|" + w.to_string();
    }} catch (PgError as ex) {{
        return "err|" + errText(ex.edata);
    }}
}}

func checkCases(cases: list[string]) {{
    for (c in cases) {{
        let parts = c.split("|");
        expectEq(actualFor(parts), joinFrom(parts, 3), c);
    }}
}}
"""

# The interpreted unit tests take a sample of the corpus, chosen to stay cheap (the whole numeric
# addition to tests/unit is budgeted at about a minute of CPU): per unit file, the families it samples
# with their stride. Every case, including the slow ones (thousands of digits; exp, ln, log and power
# at high precision), is in the native check that --emit-native writes (tools/numeric_native_check.sh).
NUMERIC_UNIT_FILES = {
    "generated_numeric_input": {"numeric_input": 1, "numeric_typmod": 2},
    "generated_numeric_arith": {"numeric_arith": 2, "numeric_cmp": 4, "numeric_data": 1},
    "generated_numeric_func": {"numeric_func": 2, "numeric_round": 2},
    "generated_numeric_misc": {"numeric_cast": 1, "numeric_in_range": 2, "numeric_math": 6, "numeric_pow": 6},
    "generated_money": {"money": 2},
}
NUMERIC_UNIT_SKIP = ("numeric_fac|N|W:1000|",)
NUMERIC_UNIT_SLOW = ("numeric_ln", "numeric_log", "numeric_power", "numeric_exp", "numeric_sqrt", "numeric_fac")


def numeric_unit_case(family, line):
    text = "|".join(line)
    if family == "numeric_data":
        return line[0] in ("numeric_add", "numeric_sub", "numeric_mul", "numeric_div", "numeric_sqrt")
    if family == "numeric_cast":
        return not any(text.startswith(p) for p in NUMERIC_UNIT_SKIP)
    if line[0] in NUMERIC_UNIT_SLOW:
        # transcendental functions: only small arguments
        return len(line[2]) <= 24
    return True


def emit_numeric_loup(groups, outdir):
    written = []
    what = {"generated_numeric_input": "numeric_in on a corpus of input strings (with those of numeric.sql and "
                                       "numeric_big.sql), with typmods, numeric(p,s) and numerictypmodout",
            "generated_numeric_arith": "numeric arithmetic and comparison, and the num_data arithmetic of "
                                       "numeric.sql",
            "generated_numeric_func": "the unary numeric functions, round and trunc",
            "generated_numeric_misc": "numeric casts, width_bucket, in_range, hashing, and a sample of the "
                                      "transcendental functions",
            "generated_money": "the money functions (lc_monetary C)"}
    per_fn = 300
    for name, plan in NUMERIC_UNIT_FILES.items():
        lines = []
        for family, stride in plan.items():
            picked = [l for l in groups.get(family, []) if numeric_unit_case(family, l)]
            lines += picked[::stride]
        out = [NUMERIC_LOUP_HEADER.format(what=what[name] + " (a sample; tools/numeric_native_check.sh runs "
                                                             "the whole corpus)")]
        for i in range(0, len(lines), per_fn):
            n = i // per_fn
            out.append("func cases{}(): list[string] {{".format(n))
            out.append("    return [")
            part = lines[i:i + per_fn]
            for j, line in enumerate(part):
                out.append("        " + loup_string("|".join(line)) + ("," if j < len(part) - 1 else ""))
            out.append("    ];")
            out.append("}")
            out.append("")
            out.append("func test_{}_{}() {{".format(name[len("generated_"):], n))
            out.append("    checkCases(cases{}());".format(n))
            out.append("}")
            out.append("")
        path = os.path.join(outdir, name + "_test.lpscr")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(out))
        written.append((path, len(lines)))
    return written


NUMERIC_NATIVE_LPPKG = """name = "numeric-native-check"
version = "0.1.0"
loup = "1.36.0"
authors = []

[build]
entry = "main.loup"
delivery = "native"
profile = "release"
strict_deps = false
separate = false

[dependencies]

[permissions]
grant = []
"""


def emit_numeric_native(groups, outdir):
    """The whole corpus as a native program (built and run by tools/numeric_native_check.sh)."""
    header = NUMERIC_LOUP_HEADER.format(what="the whole numeric/money corpus, run natively")
    header = header.replace("@mode(host.scripted)", "@mode(host.native)").replace(
        "from debug.assert import (expectEq);\n", "")
    header = header[:header.index("func checkCases")]
    out = [header]
    lines = [l for family in sorted(groups) for l in groups[family]]
    chunk = 400
    nchunks = (len(lines) + chunk - 1) // chunk
    for n in range(nchunks):
        part = lines[n * chunk:(n + 1) * chunk]
        out.append("func cases{}(): list[string] {{".format(n))
        out.append("    return [")
        for j, line in enumerate(part):
            out.append("        " + loup_string("|".join(line)) + ("," if j < len(part) - 1 else ""))
        out.append("    ];")
        out.append("}")
        out.append("")
    out.append("""# Checks one chunk; returns the number of failures.
func checkChunk(cases: list[string]): int {
    var failed = 0;
    for (c in cases) {
        let parts = c.split("|");
        let actual = actualFor(parts);
        if (actual != joinFrom(parts, 3)) {
            failed = failed + 1;
            println("FAIL " + c);
            println("  got " + actual);
        }
    }
    return failed;
}

func main() {
    var failed = 0;
    var total = 0;""")
    for n in range(nchunks):
        out.append("    let c{0} = cases{0}();".format(n))
        out.append("    total = total + c{0}.length();".format(n))
        out.append("    failed = failed + checkChunk(c{0});".format(n))
    out.append("""    println("numeric native check: " + total.to_string() + " cases, " + failed.to_string() + " failed");
    if (failed > 0) { exit(1); }
}""")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "main.loup"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(outdir, "numeric_native_check.lppkg"), "w", encoding="utf-8") as f:
        f.write(NUMERIC_NATIVE_LPPKG)
    return os.path.join(outdir, "main.loup"), len(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=55020)
    ap.add_argument("--user", default=getpass.getuser())
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--emit-loup", metavar="DIR", help="write generated_<family>_test.lpscr files into DIR")
    ap.add_argument("--quiet", action="store_true", help="do not print each case")
    ap.add_argument("--float", action="store_true",
                    help="run the float4/float8 corpus (E09.2) instead; --emit-loup writes generated_float_*_test.lpscr")
    ap.add_argument("--numeric", action="store_true",
                    help="run the numeric/money corpus (E09.3) instead; --emit-loup writes "
                         "generated_numeric_*_test.lpscr and generated_money_test.lpscr")
    ap.add_argument("--emit-native", metavar="DIR",
                    help="with --numeric: write the whole corpus as a native check program into DIR "
                         "(tests/native/numeric; run by tools/numeric_native_check.sh)")
    ap.add_argument("--text", action="store_true",
                    help="run the character-string corpus (E09.4, tests/harness/tools/diff_text.py) instead; "
                         "--emit-loup writes generated_text_*_test.lpscr")
    ap.add_argument("--bytea", action="store_true",
                    help="run the bytea / bit / uuid / reg* corpus (E09.5, E09.14, tests/harness/tools/diff_bytea.py) "
                         "instead; --emit-loup writes data/bytea_*.txt and generated_bytea_*_test.lpscr")
    opts = ap.parse_args()

    conn = Conn(opts.host, opts.port, opts.user, opts.database)
    if opts.bytea:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import diff_bytea
        groups = diff_bytea.run_bytea(conn)
        if not opts.quiet:
            for group, session, results in groups:
                for c, status, value in results:
                    print(diff_bytea.describe(c, status, value))
        print("{} cases".format(sum(len(r) for g, s, r in groups)), file=sys.stderr)
        if opts.emit_loup:
            for path, n in diff_bytea.emit_bytea_loup(groups, opts.emit_loup):
                print("wrote {} ({} cases)".format(os.path.relpath(path, ROOT), n), file=sys.stderr)
        return 0
    if opts.numeric:
        groups = run_numeric(conn)
        if not opts.quiet:
            for lines in groups.values():
                for line in lines:
                    print("|".join(line))
        print("{} cases".format(sum(len(v) for v in groups.values())), file=sys.stderr)
        if opts.emit_loup:
            for path, n in emit_numeric_loup(groups, opts.emit_loup):
                print("wrote {} ({} cases)".format(os.path.relpath(path, ROOT), n), file=sys.stderr)
        if opts.emit_native:
            path, n = emit_numeric_native(groups, opts.emit_native)
            print("wrote {} ({} cases)".format(os.path.relpath(path, ROOT), n), file=sys.stderr)
        return 0
    if opts.text:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import diff_text
        results = diff_text.run_text(conn)
        if not opts.quiet:
            for c, status, value in results:
                print(diff_text.describe(c, status, value))
        print("{} cases".format(len(results)), file=sys.stderr)
        if opts.emit_loup:
            for path, n in diff_text.emit_text_loup(results, opts.emit_loup):
                print("wrote {} ({} cases)".format(os.path.relpath(path, ROOT), n), file=sys.stderr)
        return 0
    if opts.float:
        groups = run_float(conn)
        if not opts.quiet:
            for lines in groups.values():
                for line in lines:
                    print("|".join(line))
        print("{} cases".format(sum(len(v) for v in groups.values())), file=sys.stderr)
        if opts.emit_loup:
            for path, n in emit_float_loup(groups, opts.emit_loup):
                print("wrote {} ({} cases)".format(os.path.relpath(path, ROOT), n), file=sys.stderr)
        return 0
    results = run(conn, build_cases())
    if not opts.quiet:
        for case, status, value in results:
            print(describe(case, status, value))
    print("{} cases".format(len(results)), file=sys.stderr)
    if opts.emit_loup:
        for path, n in emit_loup(results, opts.emit_loup):
            print("wrote {} ({} cases)".format(os.path.relpath(path, ROOT), n), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
