#!/usr/bin/env python3
"""
Differential corpus for the aggregate support functions (transition, final and inverse transition functions of
pg_aggregate): sum / avg / variance / stddev of the integer, numeric and float types, the float8 regression
aggregates, string_agg, bool_and / bool_or / every, bit_and / bit_or / bit_xor, min / max, count and any_value
(array_agg, polymorphic, has its own tests). Every case is one aggregate over literal rows, computed on a reference
PostgreSQL 19.0 server; the functions are taken from the reference's pg_aggregate row. Moving-aggregate cases (aggmtransfn / aggminvtransfn)
compute the aggregate over a window frame whose head has moved past the first k rows, which upstream evaluates
with the inverse transition function. The reference cluster is the one of diff_regex.py:

    python3 -I tests/harness/tools/diff_aggs.py --port 55210 [--quiet]

writes tests/unit/adt/data/aggregates.txt and the runner tests/unit/adt/generated_aggregates_test.lpscr (all cases);
tools/regex/check.sh runs the file natively too. Data format: source/test/modules/test_aggregates/agg_cases.loup.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diff_types import Conn  # noqa: E402
from diff_regex import query_all, sql_literal, esc, expected  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUTDIR = os.path.join(ROOT, "tests", "unit", "adt")
N = None

# ---------------------------------------------------------------- input sets, by argument type

SETS = {
    "int2": [[], [N], [1], [1, 2, 3], [1, N, 3], [-5, 7, 32767, 32767], [0, 0, 0, 0], [-32768, -32768, 3],
             [5, 5, 5, 6], [2, 4, 4, 4, 5, 5, 7, 9]],
    "int4": [[], [N], [N, N], [1], [1, 2, 3], [1, N, 3], [-5, 7, 2147483647, 2147483647], [0, 0, 0],
             [-2147483648, -1, -2147483648], [2, 4, 4, 4, 5, 5, 7, 9], [100, -100, 37]],
    "int8": [[], [N], [1], [1, 2, 3], [1, N, 3], [9223372036854775807, 9223372036854775807, 1],
             [-9223372036854775808, -1], [0, 0], [2, 4, 4, 4, 5, 5, 7, 9], [123456789012345, -98765432109876]],
    "numeric": [[], [N], ["1"], ["1.5", "2.25", "3"], ["1", N, "3"], ["NaN"], ["1", "NaN", "2"],
                ["Infinity"], ["Infinity", "1"], ["-Infinity", "Infinity"], ["-Infinity", "-Infinity", "3"],
                ["0.1", "0.2", "0.3"], ["1e-10", "123456789.123", "-0.000001"], ["0", "0.00", "0.0000"],
                ["2", "4", "4", "4", "5", "5", "7", "9"], ["99999999999999999999.99999", "-1.1", "1e20"],
                ["1.000", "2.0", "3"], ["-5.5", "5.5"]],
    "float8": [[], [N], ["1"], ["1.5", "2.5", "3.25"], ["1", N, "3"], ["NaN"], ["1", "NaN"], ["Infinity"],
               ["Infinity", "1"], ["-Infinity", "Infinity"], ["1e308", "1e308"], ["-1e308", "-1e308"],
               ["0.1", "0.2", "0.3"], ["-0", "0"], ["2", "4", "4", "4", "5", "5", "7", "9"], ["1e-300", "1e-300"],
               ["1e200", "1e200", "-1e200"], ["7", "7", "7"]],
    "float4": [[], [N], ["1"], ["1.5", "2.5", "3.25"], ["1", N, "3"], ["NaN"], ["Infinity", "1"],
               ["-Infinity", "Infinity"], ["3e38", "3e38"], ["0.1", "0.2", "0.3"], ["2", "4", "4", "4", "5", "5",
                                                                                     "7", "9"], ["7", "7", "7"]],
    "text": [[], [N], ["a"], ["a", "b", "c"], ["a", N, "c"], ["", ""], ["é", "ß", "😀"], ["b", "a", "B", "A"],
             ["x\ty", "z"]],
    "bytea": [[], [N], ["61"], ["61", "6263", ""], ["00ff", N, "80"]],
    "bool": [[], [N], [True], [False], [True, True], [True, False], [N, True], [N, False, True], [False, False]],
    "oid": [[], [N], [1], [3, 1, 4294967295, 0]],
    # (value, delimiter) for string_agg
    "text,text": [[], [("a", ",")], [("a", ","), ("b", ","), ("c", ",")], [("a", N), ("b", "-"), ("c", N)],
                  [(N, ","), ("b", ";"), ("c", ",")], [("a", ""), ("é", "ß")], [("x", "--"), ("y", "--")],
                  [(N, ","), (N, ",")]],
    "bytea,bytea": [[], [("61", "2c")], [("61", "2c"), ("62", "2c"), ("", "00")], [("61", N), ("62", "ff")],
                    [(N, "2c"), ("62", "2c")]],
    # (y, x) for the regression aggregates
    "float8,float8": [[], [(N, N)], [("1", "2")], [("1", "1"), ("2", "2")], [("1", "2"), ("2", "4"), ("3", "7")],
                      [("1", "1"), ("1", "2"), ("1", "3")], [("1", "5"), ("2", "5"), ("3", "5")],
                      [(N, "1"), ("2", "3"), ("4", "5"), ("6", N)], [("1", "NaN"), ("2", "3")],
                      [("Infinity", "1"), ("2", "3")], [("1e300", "1e300"), ("-1e300", "2e300")],
                      [("1.5", "-2.5"), ("3.25", "4"), ("-7", "0.5"), ("10", "11")],
                      [("1e-200", "1e-200"), ("2e-200", "3e-200")]],
}

# (aggregate signature, argument-set key, moving-aggregate cases too)
AGGS = []
for t in ("int2", "int4", "int8", "numeric", "float4", "float8"):
    for a in ("sum", "avg", "var_pop", "var_samp", "variance", "stddev", "stddev_pop", "stddev_samp"):
        AGGS.append(("{}({})".format(a, t), t))
for t in ("int2", "int4", "int8", "numeric", "float4", "float8", "text", "oid"):
    AGGS.append(("min({})".format(t), t))
    AGGS.append(("max({})".format(t), t))
for t in ("int2", "int4", "int8"):
    for a in ("bit_and", "bit_or", "bit_xor"):
        AGGS.append(("{}({})".format(a, t), t))
for a in ("bool_and", "bool_or", "every"):
    AGGS.append(("{}(bool)".format(a), "bool"))
for t in ("int4", "text", "numeric"):
    AGGS.append(("count(\"any\")", t))
    AGGS.append(("any_value(anyelement)", t))
AGGS.append(("string_agg(text,text)", "text,text"))
AGGS.append(("string_agg(bytea,bytea)", "bytea,bytea"))
for a in ("regr_count", "regr_sxx", "regr_syy", "regr_sxy", "regr_avgx", "regr_avgy", "regr_r2", "regr_slope",
          "regr_intercept", "covar_pop", "covar_samp", "corr"):
    AGGS.append(("{}(float8,float8)".format(a), "float8,float8"))


def sql_value(v, t):
    if v is None:
        return "NULL::" + t
    if t == "bytea":
        return "'\\x{}'::bytea".format(v)
    if t == "bool":
        return "true" if v else "false"
    return "{}::{}".format(sql_literal(str(v)), t)


def arg_data(v, t):
    if v is None:
        return "N"
    if t in ("int2", "int4", "int8", "oid"):
        return "w:" + str(v)
    if t == "bool":
        return "w:1" if v else "w:0"
    if t == "float8":
        return "f8:" + v
    if t == "float4":
        return "f4:" + v
    if t == "numeric":
        return "n:" + v
    if t == "bytea":
        return "x:" + v
    return "s:" + esc(v)


def row_of(v, types):
    return v if len(types) > 1 else (v,)


def result_kind(ret):
    return {"smallint": "i", "integer": "i", "bigint": "i", "oid": "i", "boolean": "b", "double precision": "f8",
            "real": "f4", "numeric": "n", "text": "s", "bytea": "x"}.get(ret, "a" if ret.endswith("[]") else "?")


def init_data(init, transtype):
    if init is None:
        return "N"
    if transtype == "bigint[]":
        return "ia:" + init.strip("{}")
    if transtype == "double precision[]":
        return "fa:" + init.strip("{}")
    return "w:" + init


def agg_info(conn, sig):
    sql = """SELECT concat_ws('|', tf.prosrc, coalesce(ff.prosrc, '-'), coalesce(a.agginitval, '<N>'),
                a.aggtranstype::regtype::text, coalesce(mtf.prosrc, '-'), coalesce(mif.prosrc, '-'),
                coalesce(mff.prosrc, '-'), coalesce(a.aggminitval, '<N>'), a.aggmtranstype::regtype::text,
                p.prorettype::regtype::text, a.aggfnoid::text)
             FROM pg_aggregate a JOIN pg_proc p ON p.oid = a.aggfnoid JOIN pg_proc tf ON tf.oid = a.aggtransfn
             LEFT JOIN pg_proc ff ON ff.oid = a.aggfinalfn LEFT JOIN pg_proc mtf ON mtf.oid = a.aggmtransfn
             LEFT JOIN pg_proc mif ON mif.oid = a.aggminvtransfn LEFT JOIN pg_proc mff ON mff.oid = a.aggmfinalfn
             WHERE a.aggfnoid = {}::regprocedure""".format(sql_literal(sig))
    st, rows = query_all(conn, sql)
    if st != "ok" or not rows:
        raise SystemExit("diff_aggs.py: no pg_aggregate row for {}: {}".format(sig, rows))
    f = rows[0].split("|")
    return {"transfn": f[0], "finalfn": f[1], "init": None if f[2] == "<N>" else f[2], "transtype": f[3],
            "mtransfn": f[4], "minvfn": f[5], "mfinalfn": f[6], "minit": None if f[7] == "<N>" else f[7],
            "mtranstype": f[8], "ret": f[9], "name": f[10]}


def concrete(sig, types):
    """The SQL call (count("any") and any_value(anyelement) take the argument columns as they are)."""
    name = sig.split("(")[0]
    cols = ["x", "y"][:len(types)]
    return "{}({})".format(name, ", ".join(cols))


def reference(conn, sig, types, rows, nremove):
    cols = ["x", "y"][:len(types)]
    call = concrete(sig, types)
    if not rows:
        src = "(SELECT {} WHERE false) v".format(", ".join("NULL::{} {}".format(t, c) for t, c in zip(types, cols)))
        st, out = query_all(conn, "SELECT ({})::text FROM {}".format(call, src))
    else:
        values = ", ".join("({}, {})".format(i + 1, ", ".join(sql_value(v, t) for v, t in zip(row_of(r, types), types)))
                           for i, r in enumerate(rows))
        src = "(VALUES {}) v(i, {})".format(values, ", ".join(cols))
        if nremove == 0:
            st, out = query_all(conn, "SELECT ({})::text FROM {}".format(call, src))
        else:
            st, out = query_all(conn, "SELECT r FROM (SELECT i, ({} OVER (ORDER BY i ROWS BETWEEN CURRENT ROW AND "
                                      "UNBOUNDED FOLLOWING))::text r FROM {}) s WHERE i = {}".format(call, src, nremove + 1))
    if st == "ok":
        return "ok", out[0]
    return st, out


def data_line(info, moving, nremove, kind, types, rows, status, value):
    if moving:
        fields = [info["mtransfn"], info["mfinalfn"], init_data(info["minit"], info["mtranstype"]), info["minvfn"]]
    else:
        fields = [info["transfn"], info["finalfn"], init_data(info["init"], info["transtype"]), "-"]
    rowtexts = [";".join(arg_data(v, t) for v, t in zip(row_of(r, types), types)) for r in rows]
    return "\t".join(["agg", info["name"]] + fields + [str(nremove), kind] + rowtexts + ["=", esc(expected(status, value))])


RUNNER = """@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_aggs.py: runs every case of data/aggregates.txt (aggregates over literal
# rows, from a PostgreSQL 19.0 reference server) through the function manager as the Agg node and the window
# aggregate's inverse transitions do. Regenerate; do not edit. Data format:
# source/test/modules/test_aggregates/agg_cases.loup.

from debug.assert import (expectEq, expect);
from test.modules.test_aggregates.agg_cases import (runAggCase);
from test.modules.test_regex.fmgr_cases import (unescCase);

# The test runs from a temporary copy, so find the data through LOUPPATH (<repo>/source, tools/env.sh).
func dataText(name: string): string {
    let lp = runtime.env("LOUPPATH") ?? "";
    for (root in lp.split(":")) {
        try {
            return runtime.fs().readText(root + "/../tests/unit/adt/data/" + name);
        } catch (Exception as e) {
            continue;
        }
    }
    return "";
}

func test_aggregates() {
    let text = dataText("aggregates.txt");
    expect(text != "", "data/aggregates.txt not found");
    var n = 0;
    var lineno = 0;
    for (line in text.split("\\n")) {
        lineno = lineno + 1;
        if (line == "" or line.startsWith("#")) { continue; }
        let p = line.split("\\t");
        var fields: list[string] = [];
        var j = 1;
        while (p[j] != "=") {
            fields.push(p[j]);
            j = j + 1;
        }
        expectEq(runAggCase(fields), unescCase(p[j + 1]), "aggregates.txt:" + lineno.to_string() + " " + p[1]);
        n = n + 1;
    }
    expect(n > 0, "no cases");
}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=55210)
    ap.add_argument("--user", default="postgres")
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--quiet", action="store_true")
    opts = ap.parse_args()
    conn = Conn(opts.host, opts.port, opts.user, opts.database)
    query_all(conn, "SET client_min_messages = warning")
    lines = []
    for sig, key in AGGS:
        types = key.split(",")
        info = agg_info(conn, sig)
        info["name"] = sig
        kind = result_kind(info["ret"])
        if info["ret"] == "anyelement":
            kind = result_kind({"int4": "integer", "text": "text", "numeric": "numeric"}[types[0]])
        for rows in SETS[key]:
            status, value = reference(conn, sig, types, rows, 0)
            lines.append(data_line(info, False, 0, kind, types, rows, status, value))
            if info["minvfn"] != "-":
                for k in range(1, len(rows)):
                    status, value = reference(conn, sig, types, rows, k)
                    lines.append(data_line(info, True, k, kind, types, rows, status, value))
        if not opts.quiet:
            print("{}: {} cases so far".format(sig, len(lines)), file=sys.stderr)
    os.makedirs(os.path.join(OUTDIR, "data"), exist_ok=True)
    with open(os.path.join(OUTDIR, "data", "aggregates.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(os.path.join(OUTDIR, "generated_aggregates_test.lpscr"), "w", encoding="utf-8") as fh:
        fh.write(RUNNER)
    print("{} cases".format(len(lines)), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
