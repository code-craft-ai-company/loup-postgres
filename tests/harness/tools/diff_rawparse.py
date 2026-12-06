#!/usr/bin/env python3
"""
Raw parse tree parity of the Loup grammar actions (source/backend/parser/gram*.loup) with PostgreSQL 19.0
(roadmap E02.3 / E02.4 / E02.5).

Corpus 1, the regression suite: the reference pg_regress runs the upstream regress suite (parallel_schedule)
against a private reference cluster that logs (csvlog, log_error_verbosity = verbose, debug_print_raw_parse = on,
debug_pretty_print = off) the outcome of every raw_parser call on a query the server received: the raw parse tree
(nodeToStringWithLocations of the RawStmt list, wrapped by print.c's format_node_dump), or the error raw_parser
raised (SQLSTATE, message, cursor position, upstream file:line).

Corpus 2, mutations (--mutations N, default 200,000 when collecting): variants of the corpus-1 queries (cut at a
byte or token boundary, a token dropped, duplicated or swapped; tests/harness/tools/diff_syntax.py's generator and
seed), each sent to the reference server as a Parse message with debug_print_raw_parse on: the raw parse tree is
read back from the log, a raw_parser error from the ErrorResponse's fields.

Every query is then raw-parsed by the Loup parser with its actions (tests/harness/tools/rawparse_check.lpscr,
built natively) and compared: the raw parse tree, byte for byte after the same format_node_dump wrapping, or the
error (SQLSTATE, message, position, file:line). Errors raised by gram.y's actions (an ereport in an action, or
parser_yyerror from an action or one of its helpers) are counted apart.

    python3 -I tests/harness/tools/diff_rawparse.py                  # collect (once) and compare
    python3 -I tests/harness/tools/diff_rawparse.py --recollect      # rerun the reference suite and mutations
    python3 -I tests/harness/tools/diff_rawparse.py --limit 2000     # the first N queries of each corpus
    python3 -I tests/harness/tools/diff_rawparse.py --extra tests/harness/tools/rawparse_extra.json
        # also checks a JSON list of queries (rawparse_extra.json: statement types and action errors the regress
        # suite does not reach)
    python3 -I tests/harness/tools/diff_rawparse.py --extra tests/harness/tools/rawparse_extra.json --write-unit-tests
        # regenerates tests/unit/parser/rawparse_*_test.lpscr

The cluster lives in tests/harness/tmp_check/actref (port 55110, 127.0.0.1 only) and is stopped afterwards.
Corpora, the native checker and results go to $LOUP_PG_SCRATCH/actions/rawparse (tools/env.sh), else to
tests/harness/tmp_check/rawparse.
"""
import argparse
import csv
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diff_syntax as ds  # noqa: E402  (the regress run, the mutation generator, the wire client)

csv.field_size_limit(1 << 30)

ROOT = ds.ROOT
TMP = ds.TMP
DATA = os.path.join(TMP, "actref")
PORT = 55110
SCRATCH = os.environ.get("LOUP_PG_SCRATCH")
WORK = os.path.join(SCRATCH, "actions", "rawparse") if SCRATCH else os.path.join(TMP, "rawparse")
CHECKER = os.path.join(ds.HARNESS, "tools", "rawparse_check.lpscr")
REF = ds.REF
C = ds  # csvlog column indexes: ds.C_SESSION, ...

LINELEN = 78


def format_node_dump(dump):
    """print.c format_node_dump on bytes: the wrapping elog_node_display applies when debug_pretty_print is off."""
    out = []
    i = 0
    n = len(dump)
    line = b""
    while True:
        line = dump[i:i + LINELEN]
        j = len(line)
        i += j
        if i >= n:
            break
        if dump[i:i + 1] == b" ":
            i += 1
        else:
            k = line.rfind(b" ", 1)
            if k > 0:
                i -= (j - k - 1)
                line = line[:k]
        out.append(line + b"\n")
    if line:
        out.append(line + b"\n")
    return b"".join(out)


def unwrap(text):
    """Undo format_node_dump for display (a break replaces one space unless the line was a hard break)."""
    lines = text[:-1].split("\n") if text.endswith("\n") else text.split("\n")
    parts = [lines[0]]
    for prev, line in zip(lines, lines[1:]):
        hard = len(prev.encode("utf-8", "surrogateescape")) == LINELEN and " " not in prev[1:]
        parts.append(("" if hard else " ") + line)
    return "".join(parts)


# ---------------------------------------------------------------- reference cluster

def pg(tool):
    return os.path.join(REF, "bin", tool)


def start_cluster(fresh):
    if fresh and os.path.exists(DATA):
        stop_cluster()
        shutil.rmtree(DATA)
    os.makedirs(TMP, exist_ok=True)
    if not os.path.exists(DATA):
        ds.run([pg("initdb"), "-D", DATA, "--no-locale", "-E", "UTF8", "-A", "trust", "-N"], stdout=subprocess.DEVNULL)
        with open(os.path.join(DATA, "postgresql.conf"), "a") as conf:
            conf.write("\nlisten_addresses = '127.0.0.1'\nport = %d\nunix_socket_directories = ''\nfsync = off\n"
                       "max_prepared_transactions = 2\nlogging_collector = on\nlog_destination = 'csvlog'\n"
                       "log_directory = 'log'\nlog_error_verbosity = verbose\ndebug_print_raw_parse = on\n"
                       "debug_pretty_print = off\nlc_messages = 'C'\nlog_rotation_size = 0\n" % PORT)
    logdir = os.path.join(DATA, "log")
    if os.path.isdir(logdir):
        shutil.rmtree(logdir)
    ds.run([pg("pg_ctl"), "-D", DATA, "-l", os.path.join(TMP, "actref.log"), "-w", "start"], stdout=subprocess.DEVNULL)


def stop_cluster():
    subprocess.run([pg("pg_ctl"), "-D", DATA, "-m", "fast", "-w", "stop"], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


def log_rows():
    logdir = os.path.join(DATA, "log")
    rows = []
    for name in sorted(os.listdir(logdir)):
        if name.endswith(".csv"):
            with open(os.path.join(logdir, name), newline="", encoding="utf-8", errors="surrogateescape") as f:
                rows.extend(csv.reader(f))
    rows.sort(key=lambda r: (r[C.C_SESSION], int(r[C.C_LINE])))
    return rows


def error_entry(q, r):
    loc = r[C.C_LOCATION]
    m = re.search(r", (\S+):(\d+)$", loc)
    return {"q": q, "ok": False, "sqlstate": r[C.C_SQLSTATE], "message": r[C.C_MESSAGE],
            "position": int(r[C.C_QUERY_POS] or 0), "file": m.group(1) if m else "",
            "line": int(m.group(2)) if m else 0, "routine": loc.split(",")[0]}


def collect_regress():
    """Corpus 1 from the csvlog of the regress run: per distinct query, its raw parse tree or raw_parser error."""
    corpus = {}
    last_parsed = {}
    scs_off = {}
    conflicts = 0
    rows = log_rows()
    for r in rows:
        sess, sev, query = r[C.C_SESSION], r[C.C_SEVERITY], r[C.C_QUERY]
        if not query:
            continue
        if sev == "LOG" and r[C.C_MESSAGE] == "raw parse tree:":
            last_parsed[sess] = query
            entry = {"q": query, "ok": True, "tree": r[C.C_DETAIL], "stmts": ds.node_rawstmts(r[C.C_DETAIL]),
                     "scs_off": scs_off.get(sess, False)}
            m = ds.SCS_RE.match(query)
            if m:
                scs_off[sess] = ((m.group(1) or "on").lower() in ("off", "false", "0")
                                 and query.lower().lstrip().startswith("set"))
        elif (sev in ("ERROR", "FATAL") and last_parsed.get(sess) != query and not r[C.C_INTERNAL_QUERY]
              and r[C.C_BACKEND_TYPE] == "client backend"):
            entry = error_entry(query, r)
            entry["scs_off"] = scs_off.get(sess, False)
            last_parsed[sess] = None
        else:
            continue
        old = corpus.get(query)
        if old is None:
            corpus[query] = entry
        elif old["ok"] != entry["ok"] or old.get("tree") != entry.get("tree") or old.get("message") != entry.get("message"):
            conflicts += 1
            old["conflict"] = True
    print("csvlog: %d rows; corpus 1: %d distinct queries (%d with differing outcomes)" % (len(rows), len(corpus), conflicts))
    return list(corpus.values())


def collect_mutations(corpus, count, seed):
    return collect_mutations_of(ds.mutations(corpus, count, seed))


def collect_mutations_of(variants):
    conn = ds.Conn(PORT, getpass.getuser(), "regression", "-c debug_print_raw_parse=on -c lc_messages=C")
    out = []
    for v in variants:
        err = conn.parse_only(v)
        if err and err.get("F") in ds.LEXER_FILES | ds.GRAMMAR_FILES:
            out.append({"q": v, "ok": False, "sqlstate": err.get("C"), "message": err.get("M"),
                        "position": int(err.get("P", "0")), "file": err.get("F"), "line": int(err.get("L", "0")),
                        "routine": err.get("R", "")})
        else:
            out.append({"q": v, "ok": True, "tree": None})
    conn.sock.close()
    return out


def collect_extra(queries):
    """Corpus 3: the reference outcome of each query of a list (Parse messages, as for the mutations)."""
    start_cluster(fresh=False)
    try:
        corpus3 = collect_mutations_of(queries)
    finally:
        stop_cluster()
    attach_mutation_trees(corpus3)
    return corpus3


def attach_mutation_trees(corpus2):
    trees = {}
    for r in log_rows():
        if r[C.C_SEVERITY] == "LOG" and r[C.C_MESSAGE] == "raw parse tree:" and r[C.C_QUERY]:
            trees.setdefault(r[C.C_QUERY], r[C.C_DETAIL])
    missing = 0
    for e in corpus2:
        if e["ok"]:
            e["tree"] = trees.get(e["q"])
            if e["tree"] is None:
                missing += 1
    print("corpus 2: trees found for %d accepted mutations (%d without a logged tree)"
          % (sum(1 for e in corpus2 if e["ok"]) - missing, missing))


# ---------------------------------------------------------------- the Loup side

def loup_env():
    env = ds.loup_env()
    env["TMPDIR"] = os.path.join(SCRATCH, "tmp") if SCRATCH else env.get("TMPDIR", "")
    return env


def build_native():
    pkg = os.path.join(WORK, "rawparse_check_native")
    os.makedirs(os.path.join(pkg, "src"), exist_ok=True)
    with open(CHECKER, encoding="utf-8") as f:
        src = f.read()
    src = src.replace("@mode(host.scripted)", "@mode(host.native)", 1)
    src = re.sub(r"\nmain\(\);\s*$", "\n", src)
    with open(os.path.join(pkg, "src", "main.loup"), "w", encoding="utf-8") as f:
        f.write(src)
    with open(os.path.join(pkg, "rawparse_check.lppkg"), "w", encoding="utf-8") as f:
        f.write('[package]\nname = "rawparse-check"\nversion = "0.1.0"\n\n[build]\nentry = "src/main.loup"\n'
                'target = "native"\n\n[permissions]\ngrant = ["fs"]\n')
    exe = os.path.join(pkg, "rawparse_check")
    t = time.time()
    # --no-cache: the build cache misses edits to imported modules outside the package
    # (status/loup-asks/build-cache-external-imports.md).
    r = subprocess.run(["/usr/bin/time", "-f", "%e %M", "loup", "build", "--no-cache", "--runtime", "libos", "-o", exe],
                       cwd=pkg, env=loup_env(), capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("diff_rawparse: native build failed:\n" + "\n".join(l for l in (r.stdout + r.stderr).splitlines()
                                                                     if "W_ANY" not in l)[-6000:])
    stats = r.stderr.strip().splitlines()[-1].split()
    print("native checker built in %.0fs (peak RSS %.0f MB)" % (time.time() - t, int(stats[1]) / 1024))
    return exe


def loup_check(queries, exe, batch=4000):
    """Run the checker over the queries, natively in batches of `batch` queries per process: natively the String
    node class leaks (status/loup-asks/native-class-named-string-leak.md), so one process per corpus would grow
    by gigabytes."""
    qfile = os.path.join(WORK, "queries.bin")
    rfile = os.path.join(WORK, "results.bin")
    t = time.time()
    recs = []
    step = batch if exe else len(queries)
    for lo in range(0, len(queries), max(step, 1)):
        part = queries[lo:lo + step]
        with open(qfile, "wb") as f:
            for q in part:
                f.write(q.encode("utf-8", "surrogateescape") + b"\0")
        cmd = [exe, qfile, rfile] if exe else ["loup", "run", CHECKER, "--", qfile, rfile]
        r = subprocess.run(cmd, env=loup_env(), capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("diff_rawparse: checker failed on queries %d..%d:\n%s" % (lo, lo + len(part),
                                                                               (r.stdout + r.stderr)[-4000:]))
        with open(rfile, "rb") as f:
            got = f.read().split(b"\0")[:-1]
        if len(got) != len(part):
            sys.exit("diff_rawparse: %d results for %d queries" % (len(got), len(part)))
        recs.extend(got)
    secs = time.time() - t
    print("Loup checker (%s): %d queries in %.1fs (%.0f queries/s)"
          % ("native" if exe else "interpreted", len(queries), secs, len(queries) / max(secs, 1e-9)))
    out = []
    for rec in recs:
        if rec.startswith(b"OK "):
            out.append({"ok": True, "tree": rec[3:]})
        else:
            _, sqlstate, pos, where, msg = rec.decode("utf-8", "surrogateescape").split(" ", 4)
            out.append({"ok": False, "sqlstate": sqlstate, "position": int(pos), "file": where.rsplit(":", 1)[0],
                        "line": int(where.rsplit(":", 1)[1]), "message": msg})
    return out


# ---------------------------------------------------------------- comparison

def is_action_error(e):
    """An error raised by a gram.y action: an ereport in gram.y, or parser_yyerror called by an action or a helper."""
    if e["file"] in ds.GRAMMAR_FILES:
        return True
    return e["routine"] == "scanner_yyerror" and e["message"].startswith(ds.ACTION_YYERROR[:2])


def first_difference(a, b):
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    lo = max(0, i - 120)
    return {"at": i, "reference": a[lo:i + 120], "loup": b[lo:i + 120]}


def compare(name, corpus, results, report):
    counts = {}
    examples = {}

    def note(cat, e, l, extra=None):
        counts[cat] = counts.get(cat, 0) + 1
        ex = examples.setdefault(cat, [])
        if len(ex) < 10:
            item = {"query": e["q"][:400]}
            if extra:
                item.update(extra)
            else:
                item["reference"] = {k: v for k, v in e.items() if k not in ("q", "tree")}
                item["loup"] = {k: v for k, v in l.items() if k != "tree"}
            ex.append(item)

    for e, l in zip(corpus, results):
        if e.get("scs_off") and "\\" in e["q"]:
            note("skipped: standard_conforming_strings = off (not in the Loup lexer yet)", e, l)
            continue
        if e["ok"]:
            if not l["ok"]:
                note("DIFFER: reference accepts, Loup rejects", e, l)
            elif e.get("tree") is None:
                note("accepted by both (no reference tree logged)", e, l)
            else:
                ref = e["tree"].encode("utf-8", "surrogateescape")
                ours = format_node_dump(l["tree"])
                if ours == ref:
                    note("identical raw parse tree", e, l)
                else:
                    a = unwrap(e["tree"])
                    b = l["tree"].decode("utf-8", "surrogateescape")
                    note("DIFFER: raw parse tree", e, l, first_difference(a, b))
        else:
            action = is_action_error(e)
            kind = "action error" if action else ("lexer/grammar error" if e["file"] in ds.LEXER_FILES
                                                  else "other raw_parser error (%s)" % e["file"])
            if l["ok"]:
                note("DIFFER: reference rejects (%s), Loup accepts" % kind, e, l)
            elif (l["sqlstate"], l["message"], l["position"]) != (e["sqlstate"], e["message"], e["position"]):
                note("DIFFER: %s, a different error in Loup" % kind, e, l)
            elif (l["file"], l["line"]) != (e["file"], e["line"]):
                note("DIFFER: %s, same error but different upstream file:line" % kind, e, l)
            else:
                note("identical error (%s)" % kind, e, l)
    print("\n%s: %d queries" % (name, len(corpus)))
    for cat in sorted(counts):
        print("  %7d  %s" % (counts[cat], cat))
    report[name] = {"counts": counts, "examples": examples}
    return sum(v for k, v in counts.items() if k.startswith("DIFFER"))


# ---------------------------------------------------------------- unit tests from the corpora

TESTS_PER_FILE = 26


def loup_lit(s):
    out = ['"']
    for ch in s:
        c = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif c < 32 or c >= 127:
            raise ValueError("non-ASCII")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def wrap_call(q, exp, label):
    return "    expectEq(parse(%s),\n        %s,\n        %s);" % (loup_lit(q), loup_lit(exp), loup_lit(label))


TEST_HEAD = """@mode(host.scripted)

# raw_parser with gram.y's actions (raw_parser.loup): %s
# Every expectation is the PostgreSQL 19.0 reference server's: the raw parse tree debug_print_raw_parse logged
# (nodeToStringWithLocations, unwrapped), written "OK <tree>", or the error, "ERR <sqlstate> <position>
# <file>:<line> <message>". Generated by tests/harness/tools/diff_rawparse.py --extra
# tests/harness/tools/rawparse_extra.json --write-unit-tests (the shortest query per case); do not edit.

from debug.assert import (expectEq);
from backend.parser.raw_parser import (raw_parser);
from backend.nodes.outfuncs import (nodeToStringWithLocations);
from backend.utils.error.elog import (PgError);

func parse(sql: string): string {
    try {
        return "OK " + nodeToStringWithLocations(raw_parser(sql));
    } catch (PgError as e) {
        let d = e.edata;
        return "ERR " + d.sqlstate + " " + d.position.to_string() + " " + d.file + ":" + d.line.to_string() + " " +
            d.message;
    }
}
"""


def write_unit_tests(reg, mut, extra):
    """tests/unit/parser/rawparse_*_test.lpscr from the corpora: per top-level statement node type the shortest
    query (and its reference tree), and per action error (file:line, message shape) the shortest query."""
    # statement types: shortest single-statement query per top-level node in corpus 1 and the extra corpus
    by = {}
    for e in reg + extra:
        if not e.get("ok") or not e.get("tree") or e.get("scs_off"):
            continue
        q = e["q"]
        try:
            loup_lit(q)
        except ValueError:
            continue
        if len(q) > 300:
            continue
        t = unwrap(e["tree"])
        if len(t) > 3000 or t.count("{RAWSTMT ") != 1:
            continue
        m = re.match(r"\(\{RAWSTMT :stmt \{(\w+)", t)
        if not m:
            continue
        k = m.group(1)
        if k not in by or len(q) < len(by[k][0]):
            by[k] = (q, "OK " + t)

    # a few nested statement types that only occur inside another
    for e in extra:
        if e.get("ok") and e.get("tree"):
            t = unwrap(e["tree"])
            for k in ("REPLICAIDENTITYSTMT", "RETURNSTMT"):
                if "{" + k + " " in t and k not in by and t.count("{RAWSTMT ") == 1:
                    by[k] = (e["q"], "OK " + t)

    def err_text(e):
        return "ERR %s %d %s:%d %s" % (e["sqlstate"], e["position"], e["file"], e["line"], e["message"])

    errs = {}
    for e in reg + mut + extra:
        if e.get("ok") is False and is_action_error(e):
            key = (e["file"], e["line"], re.sub(r"\"[^\"]*\"", "\"\"", re.sub(r" at or near .*$", "", e["message"])))
            try:
                loup_lit(e["q"])
            except ValueError:
                continue
            if key not in errs or len(e["q"]) < len(errs[key][0]):
                errs[key] = (e["q"], err_text(e))

    stmts = sorted(by.items())
    print("%d statement types, %d distinct action errors" % (len(stmts), len(errs)))

    files = []
    for i in range(0, len(stmts), TESTS_PER_FILE):
        part = stmts[i:i + TESTS_PER_FILE]
        first, last = part[0][0], part[-1][0]
        body = [TEST_HEAD % ("one statement of each node type, %s .. %s." % (first, last))]
        for j in range(0, len(part), 6):
            body.append("\nfunc test_%s() {" % part[j][0].lower())
            for k, (q, exp) in part[j:j + 6]:
                body.append(wrap_call(q, exp, k))
            body.append("}")
        files.append(("rawparse_stmts_%d_test.lpscr" % (len(files) + 1), "\n".join(body) + "\n"))

    el = sorted(errs.values(), key=lambda x: x[1])
    for i in range(0, len(el), 40):
        part = el[i:i + 40]
        body = [TEST_HEAD % "the errors gram.y's actions and helpers raise (ereport, parser_yyerror)."]
        for j in range(0, len(part), 8):
            body.append("\nfunc test_errors_%d() {" % (i + j))
            for q, exp in part[j:j + 8]:
                body.append(wrap_call(q, exp, exp.split(" ", 4)[3]))
            body.append("}")
        files.append(("rawparse_errors_%d_test.lpscr" % (i // 40 + 1), "\n".join(body) + "\n"))

    for name, text in files:
        with open(os.path.join(ROOT, "tests", "unit", "parser", name), "w") as f:
            f.write(text)
        print("wrote tests/unit/parser/" + name)


def main():
    ap = argparse.ArgumentParser(description="Raw parse tree parity of the Loup grammar actions with PostgreSQL 19.0")
    ap.add_argument("--recollect", action="store_true", help="rerun the reference regress suite and mutations")
    ap.add_argument("--collect-only", action="store_true", help="collect the corpora, do not run the Loup checker")
    ap.add_argument("--mutations", type=int, default=200000, help="mutations to collect (when collecting)")
    ap.add_argument("--seed", type=int, default=19)
    ap.add_argument("--limit", type=int, default=0, help="check only the first N queries of each corpus")
    ap.add_argument("--interpreted", action="store_true", help="run the checker under `loup run` (slow)")
    ap.add_argument("--exe", help="use this already built native checker")
    ap.add_argument("--write-unit-tests", action="store_true",
                    help="write tests/unit/parser/rawparse_*_test.lpscr from the corpora (with --extra: its corpus too)")
    ap.add_argument("--extra", help="a JSON list of queries: collect their reference outcomes (once, into "
                    "corpus-extra.json) and check them as corpus 3")
    args = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    f1 = os.path.join(WORK, "corpus-regress.json")
    f2 = os.path.join(WORK, "corpus-mutations.json")
    if args.recollect or not os.path.exists(f1) or not os.path.exists(f2):
        try:
            if args.recollect or not os.path.exists(f1):
                start_cluster(fresh=True)
                t = time.time()
                saved = (ds.PORT, ds.WORK)
                ds.PORT, ds.WORK = PORT, WORK
                try:
                    ds.run_regress()
                finally:
                    ds.PORT, ds.WORK = saved
                print("reference regress run: %.0fs" % (time.time() - t))
                stop_cluster()
                corpus = collect_regress()
                with open(f1, "w", encoding="utf-8", errors="surrogateescape") as f:
                    json.dump(corpus, f)
            else:
                with open(f1, encoding="utf-8", errors="surrogateescape") as f:
                    corpus = json.load(f)
            start_cluster(fresh=False)
            t = time.time()
            corpus2 = collect_mutations(corpus, args.mutations, args.seed)
            stop_cluster()
            attach_mutation_trees(corpus2)
            print("corpus 2: %d mutations checked on the reference in %.0fs" % (len(corpus2), time.time() - t))
            with open(f2, "w", encoding="utf-8", errors="surrogateescape") as f:
                json.dump(corpus2, f)
        finally:
            stop_cluster()
    if args.collect_only:
        return
    with open(f1, encoding="utf-8", errors="surrogateescape") as f:
        corpus = json.load(f)
    with open(f2, encoding="utf-8", errors="surrogateescape") as f:
        corpus2 = json.load(f)
    corpus3 = []
    if args.extra:
        with open(args.extra, encoding="utf-8") as f:
            queries = json.load(f)
        f3 = os.path.join(WORK, "corpus-extra.json")
        old = {}
        if os.path.exists(f3):
            with open(f3, encoding="utf-8", errors="surrogateescape") as f:
                old = {e["q"]: e for e in json.load(f)}
        new = [q for q in queries if q not in old]
        if new:
            for e in collect_extra(new):
                old[e["q"]] = e
            with open(f3, "w", encoding="utf-8", errors="surrogateescape") as f:
                json.dump(list(old.values()), f)
        corpus3 = [old[q] for q in queries]
    corpus = [e for e in corpus if "\0" not in e["q"]]
    if args.write_unit_tests:
        write_unit_tests(corpus, corpus2, corpus3)
        return
    if args.limit:
        corpus = corpus[:args.limit]
        corpus2 = corpus2[:args.limit]
    exe = None if args.interpreted else (args.exe or build_native())
    results = loup_check([e["q"] for e in corpus + corpus2 + corpus3], exe)
    report = {}
    n1, n2 = len(corpus), len(corpus) + len(corpus2)
    bad = compare("corpus 1 (regress suite, as sent by psql)", corpus, results[:n1], report)
    bad += compare("corpus 2 (mutations, Parse messages)", corpus2, results[n1:n2], report)
    if corpus3:
        bad += compare("corpus 3 (%s, Parse messages)" % os.path.basename(args.extra), corpus3, results[n2:], report)
    out = os.path.join(WORK, "report.json")
    with open(out, "w", encoding="utf-8", errors="surrogateescape") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    print("\nreport with examples: %s" % out)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
