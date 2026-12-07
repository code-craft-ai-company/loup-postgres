#!/usr/bin/env python3
"""Differential corpora for the geometric types (point, lseg, line, box, path, polygon, circle), compared with the
reference PostgreSQL 19.0 server byte for byte.

Function corpus (runs without a server, through the function manager under `loup test`):
  diff_geo.py funcs --port 55396     every geo_ops.c function (the pg_proc entries whose prosrc geo_ops.loup defines)
                                     called on the reference with every combination of the sample values below
                                     (the regression tests' table values plus edge cases: NaN, infinities,
                                     degenerate shapes), and the input functions on good and bad literals;
                                     writes tests/unit/geo/data/geo_<group>[_<n>].txt and the tests
                                     tests/unit/geo/generated_geo_<group>[_<n>]_test.lpscr that run them.
  Data line: "<prosrc>\\t<result kind>\\t<arg>...\\t=\\t<outcome>". An argument is "g:<type>:<text>" (a value
  of a geometric type, read with its input function), "f:<text>" (float8), "i:<n>" (int4) or "s:<text>" (a
  cstring); the outcome "ok|<text output>", "null" or
  "err|<sqlstate>|<file>|<line>|<routine>|<message>|<detail>|<hint>".

SQL corpus (needs a server):
  diff_geo.py extract                the statements of the regression tests point, lseg, line, box, path,
                                     polygon, circle and geometry (and the geometric ones of create_index,
                                     ...), with test_setup's POINT_TBL, plus tests/unit/geo/data/extra.sql:
                                     tests/unit/geo/data/corpus.sql
  diff_geo.py capture --port 55396   tests/unit/geo/data/expected.txt
  diff_geo.py check --port 54395 [--verbose] [--show N]
Expected-file format: tests/harness/tools/diff_json.py.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diff_json import Conn, esc, unesc, fields, response_lines, split_statements  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
UNIT = os.path.join(ROOT, "tests", "unit", "geo")
DATA = os.path.join(UNIT, "data")
REGRESS = os.path.join(ROOT, "tests", "upstream", "src", "test", "regress", "sql")
GEO_OPS = os.path.join(ROOT, "source", "backend", "utils", "adt", "geo_ops.loup")

GEO_TYPES = ["point", "lseg", "line", "box", "path", "polygon", "circle"]
INPUT_FN = {"point": "point_in", "lseg": "lseg_in", "line": "line_in", "box": "box_in", "path": "path_in",
            "polygon": "poly_in", "circle": "circle_in"}

# Sample values per argument type (the regression tests' tables, then edge cases).
POOLS = {
    "point": ["(0,0)", "(-10,0)", "(-3,4)", "(5.1,34.5)", "(-5,-12)", "(1e-300,-1e-300)", "(1e+300,Infinity)",
              "(Infinity,1e+300)", "(NaN,NaN)", "(10,10)", "(1,1e-7)", "(3,1)"],
    "lseg": ["[(1,2),(3,4)]", "[(0,0),(6,6)]", "[(10,-10),(-3,-4)]", "[(-1000000,200),(300000,-40)]",
             "[(11,22),(33,44)]", "[(-10,2),(-10,3)]", "[(0,-20),(30,-20)]", "[(NaN,1),(NaN,90)]",
             "[(1,1),(1,1)]"],
    "line": ["{0,-1,5}", "{1,0,5}", "{0,3,0}", "{1,-1,0}", "{-0.4,-1,-6}", "{-0.000184615384615,-1,15.3846153846}",
             "{3,NaN,5}", "{NaN,NaN,NaN}", "{0,-1,3}", "{-1,0,3}"],
    "box": ["(2,2),(0,0)", "(3,3),(1,1)", "(-2,2),(-8,-10)", "(2.5,3.5),(2.5,2.5)", "(3,3),(3,3)",
            "(Infinity,Infinity),(-Infinity,-Infinity)", "(NaN,NaN),(0,0)"],
    "path": ["[(1,2),(3,4)]", "((1,2),(3,4))", "[(0,0),(3,0),(4,5),(1,6)]", "((10,20))", "[(11,12),(13,14)]",
             "((11,12),(13,14))", "((0,0),(4,0),(4,4),(0,4))", "[(1e300,1),(NaN,2)]"],
    "polygon": ["((2,0),(2,4),(0,0))", "((3,1),(3,3),(1,0))", "((1,2),(3,4),(5,6),(7,8))",
                "((7,8),(5,6),(3,4),(1,2))", "((1,2),(7,8),(5,6),(3,-4))", "((0,0))", "((0,1),(0,1))",
                "((0,0),(0,4),(4,4),(4,0))", "((1,1),(1,3),(3,3),(3,1))"],
    "circle": ["<(5,1),3>", "<(1,2),100>", "<(1,3),5>", "<(1,2),3>", "<(100,200),10>", "<(100,1),115>",
               "<(3,5),0>", "<(3,5),NaN>", "<(1e300,1e300),1e300>"],
    "float8": ["0", "1", "-2.5", "100", "1e+300", "NaN", "Infinity", "-1e-300"],
    "int4": ["-1", "0", "1", "2", "3", "12", "100", "100000000"],
}

# Input-function literals: the regression tests' good and bad values, then edge cases.
INPUTS = {
    "point": ["(0.0,0.0)", "(-10.0,0.0)", "(-3.0,4.0)", "(5.1, 34.5)", "(-5.0,-12.0)", "(1e-300,-1e-300)",
              "(1e+300,Inf)", "(Inf,1e+300)", " ( Nan , NaN ) ", "10.0,10.0", "", "(", "()", "(1)", "(1,2",
              "1,2)", "(1,2,3)", "(1 2)", "asdfasdf", "10.0,10.0,10.0", "(10.0 10.0)", "(10.0,10.0) x",
              "(10.0,10.0", "10.0,10.0)", "(1e400,1)", "(1e-400,1)", "( 1 , 2 ) ", "-0,-0", "(0x10,1)"],
    "lseg": ["[(1,2),(3,4)]", "(0,0),(6,6)", "10,-10 ,-3,-4", "[-1e6,2e2,3e5, -4e1]", "[(-10,2),(-10,3)]",
             "[(0,-20),(30,-20)]", "[(NaN,1),(NaN,90)]", "(3asdf,2 ,3,4r2)", "[1,2,3, 4", "[(,2),(3,4)]",
             "[(1,2),(3,4)", "((1,2),(3,4))", "(1,2,3,4)", "[(1,2),(3,4)] x", "[(1,2)]", "1,2,3,4,5,6", "",
             "((1,2,3,4))"],
    "line": ["{0,-1,5}", "{1,0,5}", "{0,3,0}", " (0,0), (6,6)", "10,-10 ,-5,-4", "[-1e6,2e2,3e5, -4e1]",
             "{3,NaN,5}", "{NaN,NaN,NaN}", "[(1,3),(2,3)]", "{}", "{0", "{0,0}", "{0,0,1", "{0,0,1}",
             "{0,0,1} x", "(3asdf,2 ,3,4r2)", "[1,2,3, 4", "[(,2),(3,4)]", "[(1,2),(3,4)", "[(1,2),(1,2)]",
             " { 1 , 2 , 3 } ", "{1e-7,1e-7,1}", "[(0,0),(1e300,1e300)]", "[(1e-300,0),(0,1e300)]",
             "[(1,1),(NaN,1)]"],
    "box": ["(2.0,2.0,0.0,0.0)", "(1.0,1.0,3.0,3.0)", "((-8, 2), (-2, -10))", "(2.5, 2.5, 2.5,3.5)",
            "(3.0, 3.0,3.0,3.0)", "(2.3, 4.5)", "[1, 2, 3, 4)", "(1, 2, 3, 4]", "(1, 2, 3, 4) x", "asdfasdf(ad",
            "1,2,3,4", "((1,2),(3,4))", "(NaN,1,2,NaN)", "[(1,2),(3,4)]", "", "(1,2),(3,4),(5,6)"],
    "path": ["[(1,2),(3,4)]", " ( ( 1 , 2 ) , ( 3 , 4 ) ) ", "[ (0,0),(3,0),(4,5),(1,6) ]", "((1,2) ,(3,4 ))",
             "1,2 ,3,4 ", " [1,2,3, 4] ", "((10,20))", "[ 11,12,13,14 ]", "( 11,12,13,14) ", "[]",
             "[(,2),(3,4)]", "[(1,2),(3,4)", "(1,2,3,4", "(1,2),(3,4)]", "", "(1,2)", "1,2", "((1,2),(3,4)) x",
             "[(1,2),(3,4)] x", "(((1,2),(3,4)))", "[[1,2],[3,4]]", "(1,2,3)"],
    "polygon": ["(2.0,0.0),(2.0,4.0),(0.0,0.0)", "(3.0,1.0),(3.0,3.0),(1.0,0.0)", "(1,2),(3,4),(5,6),(7,8)",
                "(7,8),(5,6),(3,4),(1,2)", "(1,2),(7,8),(5,6),(3,-4)", "(0.0,0.0)", "(0.0,1.0),(0.0,1.0)",
                "0.0", "(0.0 0.0", "(0,1,2)", "(0,1,2,3", "asdf", "((1,2),(3,4))", "[(1,2),(3,4)]",
                "(1,2,3,4)", "((1,2),(3,4)) x", "", "(NaN,1),(2,NaN)"],
    "circle": ["<(5,1),3>", "((1,2),100)", " 1 , 3 , 5 ", " ( ( 1 , 2 ) , 3 ) ", " ( 100 , 200 ) , 10 ",
               " < ( 100 , 1 ) , 115 > ", "<(3,5),0>", "<(3,5),NaN>", "<(-100,0),-100>", "<(100,200),10",
               "<(100,200),10> x", "1abc,3,5", "(3,(1,2),3)", "", "<(1,2),3", "((1,2),3", "(1,2),3)",
               "<((1,2),3)>", "((1,2),3>", "1,2,-0", "<(1,2),-0>", "(1,2,3)"],
}

# Functions left out of the function corpus: the I/O functions (the input functions have their own cases; the
# output functions render every result) and the binary receive functions (their argument is internal).
SKIP_SUFFIX = ("_in", "_out", "_recv")
CHUNK = 700


def geo_prosrcs():
    names = []
    for line in open(GEO_OPS, encoding="utf-8"):
        m = re.match(r"^pub func (\w+)\(", line)
        if m:
            names.append(m.group(1))
    return names


def kind_of(rettype):
    return {"bool": "b", "float8": "f", "int4": "i", "bytea": "x"}.get(rettype, rettype)


def sql_lit(typ, v):
    return "'" + v.replace("'", "''") + "'::" + typ


def enc_arg(typ, v):
    if typ in GEO_TYPES:
        return "g:%s:%s" % (typ, v)
    if typ == "float8":
        return "f:" + v
    if typ == "int4":
        return "i:" + v
    return "s:" + v


def outcome(conn, sql):
    resp = conn.query(sql)
    for kind, msg in resp:
        if kind == b"E":
            d = fields(msg)
            return "err|" + "|".join([d.get("C", ""), d.get("F", ""), d.get("L", ""), d.get("R", ""),
                                      d.get("M", ""), d.get("D", ""), d.get("H", "")])
    for line in response_lines(resp):
        if line.startswith("R "):
            v = unesc(line[2:])
            if v == "\\N":
                return "null"
            return "ok|" + v
    raise RuntimeError("no row for " + sql)


def group_of(argtypes):
    for t in argtypes:
        if t in GEO_TYPES:
            return t
    return "point"


def funcs(args):
    conn = Conn(args.port, "postgres", args.db)
    conn.query("SET extra_float_digits = 1")
    names = geo_prosrcs()
    rows = conn.query(
        "SELECT p.prosrc, coalesce((SELECT string_agg(t.typname, ' ' ORDER BY k) FROM unnest(p.proargtypes) "
        "WITH ORDINALITY u(o, k) JOIN pg_type t ON t.oid = u.o), ''), rt.typname, p.oid::regprocedure::text, "
        "p.proname FROM pg_proc p JOIN pg_type rt ON rt.oid = p.prorettype WHERE p.prolang = 12 AND p.prosrc = "
        "ANY(ARRAY[%s]) ORDER BY p.prosrc, p.oid" % ",".join("'%s'" % n for n in names))
    procs = []
    seen = set()
    for line in response_lines(rows):
        if not line.startswith("R "):
            continue
        prosrc, argtypes, rettype, regproc, proname = [unesc(x) for x in line[2:].split("\t")]
        if prosrc in seen or prosrc.endswith(SKIP_SUFFIX):
            continue
        seen.add(prosrc)
        procs.append((prosrc, argtypes.split(), rettype, proname))
    groups = {}
    # the input functions
    for typ in GEO_TYPES:
        for v in INPUTS[typ]:
            got = outcome(conn, "SELECT %s::text" % sql_lit(typ, v))
            groups.setdefault("in", []).append("\t".join([INPUT_FN[typ], typ, enc_arg("cstring", v), "=",
                                                          esc(got)]))
    for prosrc, argtypes, rettype, proname in procs:
        if any(t not in POOLS for t in argtypes):
            print("skipped %s(%s)" % (prosrc, ", ".join(argtypes)))
            continue
        combos = [[]]
        for t in argtypes:
            combos = [c + [(t, v)] for c in combos for v in POOLS[t]]
        g = group_of(argtypes)
        for combo in combos:
            sql = "SELECT %s(%s)::text" % ('"%s"' % proname, ", ".join(sql_lit(t, v) for t, v in combo))
            got = outcome(conn, sql)
            groups.setdefault(g, []).append("\t".join([prosrc, kind_of(rettype)] + [enc_arg(t, v) for t, v in combo]
                                                      + ["=", esc(got)]))
    os.makedirs(DATA, exist_ok=True)
    for old in os.listdir(DATA):
        if old.startswith("geo_") and old.endswith(".txt"):
            os.remove(os.path.join(DATA, old))
    for old in os.listdir(UNIT):
        if old.startswith("generated_geo_"):
            os.remove(os.path.join(UNIT, old))
    # files of at most CHUNK cases, so that each runs in well under a minute under `loup test`
    chunks = []
    for g, lines in sorted(groups.items()):
        if len(lines) <= CHUNK:
            chunks.append(("geo_%s" % g, lines))
            continue
        n = (len(lines) + CHUNK - 1) // CHUNK
        size = (len(lines) + n - 1) // n
        for k in range(n):
            chunks.append(("geo_%s_%d" % (g, k + 1), lines[k * size:(k + 1) * size]))
    total = 0
    for name, lines in chunks:
        with open(os.path.join(DATA, name + ".txt"), "w", encoding="utf-8") as f:
            f.write("# GENERATED by tests/harness/tools/diff_geo.py from a PostgreSQL 19.0 reference server; "
                    "regenerate, do not edit.\n")
            for l in lines:
                f.write(l + "\n")
        with open(os.path.join(UNIT, "generated_%s_test.lpscr" % name), "w", encoding="utf-8") as f:
            f.write(TEST_TEMPLATE.replace("@NAME@", name))
        total += len(lines)
        print("%s: %d cases" % (name, len(lines)))
    print("function corpus: %d cases" % total)


TEST_TEMPLATE = '''@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_geo.py: runs data/@NAME@.txt (cases from a PostgreSQL 19.0 reference
# server) through the function manager. Regenerate; do not edit. Data format: tests/harness/tools/diff_geo.py.

from debug.assert import (expectEq, expect);
from backend.utils.error.elog import (PgError);
from backend.utils.fmgr.datum import (Datum, datumBytes);
from backend.utils.fmgr.fmgrapi import (FunctionCallInfo, InitFunctionCallInfoData, FunctionCallInvoke, setArg,
    setArgRef);
from backend.utils.fmgr.fmgr import (fmgr_info, fmgr_internal_function);
from backend.utils.adt.float import (float8in, float8out_internal);
from backend.utils.adt.bytea import (byteaout);
from backend.utils.fmgr.fmgrsession import (BYTEA_OUTPUT_HEX);
from backend.utils.adt.geo_ops import (point_out, lseg_out, line_out, box_out, path_out, poly_out, circle_out);
from common.ryu_common import (double_to_bits, bits_to_double);

# The test runs from a temporary copy, so find the data through LOUPPATH (<repo>/source, tools/env.sh).
func dataText(name: string): string {
    let lp = runtime.env("LOUPPATH") ?? "";
    for (root in lp.split(":")) {
        try {
            return runtime.fs().readText(root + "/../tests/unit/geo/data/" + name);
        } catch (Exception as e) {
            continue;
        }
    }
    return "";
}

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

func inputFn(typ: string): string {
    if (typ == "polygon") { return "poly_in"; }
    return typ + "_in";
}

## A value through a function of one argument, by prosrc (an input function).
func callIn(prosrc: string, a: Datum): Datum {
    let f = fmgr_info(fmgr_internal_function(prosrc));
    var fc = InitFunctionCallInfoData(f, 1, 0, None, None);
    setArgRef(edits: fc, 0, a);
    FunctionCallInvoke(edits: fc);
    return fc.result;
}

## Fill argument i from its encoding.
func setOne(edits fc: FunctionCallInfo, i: int, a: string): void {
    if (a.startsWith("g:")) {
        let rest = a.substring(2, a.length());
        let colon = rest.indexOf(":");
        let typ = rest.substring(0, colon);
        let v = rest.substring(colon + 1, rest.length());
        let d = callIn(inputFn(typ), Datum.Text(v));
        setArgRef(edits: fc, i, d);
    } else if (a.startsWith("f:")) {
        match float8in(a.substring(2, a.length())) {
            Ok(x) => { setArg(edits: fc, i, double_to_bits(x)); }
            Err(e) => { throw PgError(e); }
        }
    } else if (a.startsWith("i:")) {
        setArg(edits: fc, i, a.substring(2, a.length()).toInt());
    } else {
        setArgRef(edits: fc, i, Datum.Text(unesc(a.substring(2, a.length()))));
    }
}

func render(fc: FunctionCallInfo, w: int, kind: string): string {
    if (kind == "b") {
        if (w != 0) { return "true"; }
        return "false";
    }
    if (kind == "f") { return float8out_internal(bits_to_double(w)); }
    if (kind == "i") { return w.to_string(); }
    if (kind == "x") { return byteaout(datumBytes(fc.result), BYTEA_OUTPUT_HEX); }
    let b = datumBytes(fc.result);
    if (kind == "point") { return point_out(b); }
    if (kind == "lseg") { return lseg_out(b); }
    if (kind == "line") { return line_out(b); }
    if (kind == "box") { return box_out(b); }
    if (kind == "path") { return path_out(b); }
    if (kind == "polygon") { return poly_out(b); }
    if (kind == "circle") { return circle_out(b); }
    return "?" + kind;
}

## One case's outcome in the data file's encoding.
func runCase(prosrc: string, kind: string, args: list[string]): string {
    try {
        let f = fmgr_info(fmgr_internal_function(prosrc));
        var fc = InitFunctionCallInfoData(f, args.length(), 0, None, None);
        for (var i = 0; i < args.length(); i = i + 1) { setOne(edits: fc, i, args[i]); }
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

func test_@NAME@() {
    let text = dataText("@NAME@.txt");
    expect(text != "", "data/@NAME@.txt not found");
    var n = 0;
    var lineno = 0;
    for (line in text.split("\\n")) {
        lineno = lineno + 1;
        if (line == "" or line.startsWith("#")) { continue; }
        let p = line.split("\\t");
        var args: list[string] = [];
        var j = 2;
        while (p[j] != "=") {
            args.push(p[j]);
            j = j + 1;
        }
        var got = runCase(p[0], p[1], args);
        expectEq(got, unesc(p[j + 1]), "@NAME@.txt:" + lineno.to_string() + " " + p[0]);
        n = n + 1;
    }
    expect(n > 0, "no cases");
}
'''


# ---------------------------------------------------------------------------------------------- SQL corpus

SOURCES = ["point.sql", "lseg.sql", "line.sql", "box.sql", "path.sql", "polygon.sql", "circle.sql", "geometry.sql"]
# statements of other regression tests that use the geometric types (their tables are made by the corpus)
OTHER_SOURCES = ["create_index.sql", "horology.sql", "select_views.sql", "opr_sanity.sql", "type_sanity.sql"]
GEO_WORDS = ("point", "lseg", "line", "box", "path", "polygon", "circle", "poly", "<->", "?#", "@@", "##", "?-|",
             "?||", "~=")
KEEP_FIRST_WORDS = ("select", "values", "set", "reset", "begin", "commit", "rollback", "with", "insert", "create",
                    "drop", "update", "delete", "explain")
OUT_OF_SCOPE = ("using gist", "using spgist", "index", "enable_", "vacuum", "analyze", "copy ", "\\")


def test_setup_point_tbl():
    stmts = split_statements(open(os.path.join(REGRESS, "test_setup.sql"), encoding="utf-8").read())
    return [s for s in stmts if "point_tbl" in s.lower()]


def extract(args):
    stmts = ["DROP TABLE IF EXISTS point_tbl, lseg_tbl, line_tbl, box_tbl, path_tbl, polygon_tbl, circle_tbl, "
             "quad_box_tbl, quad_poly_tbl, quad_point_tbl, box_temp, quad_box_tbl_ord_seq1, "
             "quad_box_tbl_ord_seq2, quad_poly_tbl_ord_seq2;"]
    stmts += test_setup_point_tbl()
    for name in SOURCES:
        stmts += split_statements(open(os.path.join(REGRESS, name), encoding="utf-8").read())
    for name in OTHER_SOURCES:
        for s in split_statements(open(os.path.join(REGRESS, name), encoding="utf-8").read()):
            low = s.lower()
            if low.split(None, 1)[0] in ("select", "values") and any(w in low for w in GEO_WORDS) and \
                    "pg_" not in low:
                stmts.append(s)
    extra = os.path.join(DATA, "extra.sql")
    if os.path.exists(extra):
        stmts += split_statements(open(extra, encoding="utf-8").read())
    kept = []
    for s in stmts:
        low = s.lower()
        first = low.split(None, 1)[0] if low.split() else ""
        if first not in KEEP_FIRST_WORDS:
            continue
        if any(k in low for k in OUT_OF_SCOPE):
            continue
        kept.append(s)
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "corpus.sql"), "w", encoding="utf-8") as f:
        f.write("-- Generated by tests/harness/tools/diff_geo.py extract: do not edit (add cases to extra.sql).\n")
        for s in kept:
            f.write(s + "\n")
    print("extracted %d statements" % len(kept))


def capture(args):
    stmts = split_statements(open(os.path.join(DATA, "corpus.sql"), encoding="utf-8").read())
    conn = Conn(args.port, args.user, args.db)
    kept = 0
    with open(os.path.join(DATA, "expected.txt"), "w", encoding="utf-8") as f:
        for s in stmts:
            lines = response_lines(conn.query(s))
            # objects of other regression tests (tables, views) are not here
            if any(l.startswith("E 42P01\t") or (l.startswith("E 42704\t") and "does not exist" in l)
                   for l in lines):
                continue
            f.write("### " + esc(s) + "\n")
            for l in lines:
                f.write(l + "\n")
            kept += 1
    print("captured %d statements" % kept)


def read_expected():
    cases = []
    for line in open(os.path.join(DATA, "expected.txt"), encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("### "):
            cases.append([unesc(line[4:]), []])
        elif cases:
            cases[-1][1].append(line)
    return cases


def check(args):
    cases = read_expected()
    conn = Conn(args.port, args.user, args.db)
    same = diff = crashed = 0
    shown = 0
    for stmt, want in cases:
        try:
            got = response_lines(conn.query(stmt))
        except (ConnectionError, OSError) as e:
            crashed += 1
            print("CRASH: %s (%s)" % (stmt[:200], e))
            try:
                conn = Conn(args.port, args.user, args.db)
            except Exception:
                print("server gone; stopping")
                break
            continue
        if got == want:
            same += 1
            continue
        diff += 1
        if args.verbose or shown < args.show:
            shown += 1
            print("--- " + stmt[:400])
            for l in want:
                if l not in got:
                    print("  want " + l[:400])
            for l in got:
                if l not in want:
                    print("  got  " + l[:400])
    total = len(cases)
    print("geo corpus: %d of %d identical, %d differ, %d crashed" % (same, total, diff, crashed))
    return 0 if same == total else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["funcs", "extract", "capture", "check"])
    ap.add_argument("--port", type=int, default=54395)
    ap.add_argument("--user", default=None, help="default: postgres for capture, the OS user for check")
    ap.add_argument("--db", default="postgres")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--show", type=int, default=0)
    args = ap.parse_args()
    if args.user is None:
        args.user = "postgres" if args.cmd in ("capture", "funcs") else os.environ.get("USER", "postgres")
    if args.cmd == "funcs":
        funcs(args)
        return 0
    if args.cmd == "extract":
        extract(args)
        return 0
    if args.cmd == "capture":
        capture(args)
        return 0
    return check(args)


if __name__ == "__main__":
    sys.exit(main())
