#!/usr/bin/env python3
"""
Differential corpus for the built-in types bool, int2, int4, int8, oid (roadmap E09.1) and, with
--float, float4 and float8 (E09.2).

Runs every case of a corpus -- type input strings, and calls of the types' built-in functions on
boundary values -- through a reference PostgreSQL 19.0 server over the wire protocol, and prints the
expected result per case: the output text, or the error's SQLSTATE, message and upstream source
location (file, line, routine).

    python3 -I tests/harness/tools/diff_types.py --port 55020                 # print the expectations
    python3 -I tests/harness/tools/diff_types.py --port 55020 --emit-loup tests/unit/adt
                                                     # also write tests/unit/adt/generated_*_test.lpscr
    python3 -I tests/harness/tools/diff_types.py --port 55040 --float --quiet --emit-loup tests/unit/adt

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
    ap.add_argument("--text", action="store_true",
                    help="run the character-string corpus (E09.4, tests/harness/tools/diff_text.py) instead; "
                         "--emit-loup writes generated_text_*_test.lpscr")
    opts = ap.parse_args()

    conn = Conn(opts.host, opts.port, opts.user, opts.database)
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
