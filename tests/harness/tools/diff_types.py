#!/usr/bin/env python3
"""
Differential corpus for the built-in types bool, int2, int4, int8, oid (roadmap E09.1).

Runs every case of a corpus -- type input strings, and calls of the types' built-in functions on
boundary values -- through a reference PostgreSQL 19.0 server over the wire protocol, and prints the
expected result per case: the output text, or the error's SQLSTATE, message and upstream source
location (file, line, routine).

    python3 -I tests/harness/tools/diff_types.py --port 55020                 # print the expectations
    python3 -I tests/harness/tools/diff_types.py --port 55020 --emit-loup tests/unit/adt
                                                     # also write tests/unit/adt/generated_*_test.lpscr

The generated unit tests call the Loup functions through source/backend/utils/fmgr/builtins_int.loup
(by prosrc name) and the vector functions directly, and compare value, SQLSTATE, message, file, line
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


def table_prosrcs():
    """The scalar functions of builtins_int.loup, in table order."""
    text = open(os.path.join(ROOT, "source", "backend", "utils", "fmgr", "builtins_int.loup"), encoding="utf-8").read()
    return re.findall(r'ScalarBuiltin\(prosrc = "(\w+)"', text)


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
# with prosrc `name` on comma-separated int Datums, through builtins_int.loup).

from debug.assert import (expectEq);
from backend.utils.error.elog import (ErrorData);
from backend.utils.fmgr.builtins_int import (ScalarBuiltin, InputBuiltin, OutputBuiltin, intScalarBuiltins,
    intInputBuiltins, intOutputBuiltins, findScalarBuiltin, findInputBuiltin, findOutputBuiltin, callScalar,
    callInput, callOutput);
from backend.utils.adt.int import (int2vectorin, int2vectorout);
from backend.utils.adt.oid import (oidvectorin, oidvectorout);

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

func actualFor(parts: list[string], scalars: list[ScalarBuiltin], inputs: list[InputBuiltin],
        outputs: list[OutputBuiltin]): string {{
    let kind = parts[0];
    let name = parts[1];
    if (kind == "vin") {{
        if (name == "int2vector") {{
            match int2vectorin(parts[2]) {{
                Ok(v) => {{ return "ok|" + int2vectorout(v); }}
                Err(e) => {{ return "err|" + errText(e); }}
            }}
        }}
        match oidvectorin(parts[2]) {{
            Ok(v) => {{ return "ok|" + oidvectorout(v); }}
            Err(e) => {{ return "err|" + errText(e); }}
        }}
    }}
    if (kind == "in") {{
        let names = ioNames(name);
        let inF = findInputBuiltin(inputs, names[0])!;
        let outF = findOutputBuiltin(outputs, names[1])!;
        match callInput(inF, parts[2]) {{
            Ok(d) => {{ return "ok|" + callOutput(outF, d); }}
            Err(e) => {{ return "err|" + errText(e); }}
        }}
    }}
    let f = findScalarBuiltin(scalars, name)!;
    var args: list[int] = [];
    for (a in parts[2].split(",")) {{ args.push(int.parse(a)); }}
    while (args.length() < f.nargs) {{ args.push(0); }}
    match callScalar(f, args) {{
        Ok(d) => {{ return "ok|" + d.to_string(); }}
        Err(e) => {{ return "err|" + errText(e); }}
    }}
}}

func checkCases(cases: list[string]) {{
    let scalars = intScalarBuiltins();
    let inputs = intInputBuiltins();
    let outputs = intOutputBuiltins();
    for (c in cases) {{
        let parts = c.split("|");
        expectEq(actualFor(parts, scalars, inputs, outputs), joinFrom(parts, 3), c);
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=55020)
    ap.add_argument("--user", default=getpass.getuser())
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--emit-loup", metavar="DIR", help="write generated_<family>_test.lpscr files into DIR")
    ap.add_argument("--quiet", action="store_true", help="do not print each case")
    opts = ap.parse_args()

    conn = Conn(opts.host, opts.port, opts.user, opts.database)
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
