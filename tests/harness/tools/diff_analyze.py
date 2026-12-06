#!/usr/bin/env python3
"""
Parse analysis parity of the Loup analyzer (source/backend/parser/analyze.loup and parse_*.loup) with PostgreSQL 19.0
(roadmap E02.7 / E02.8 / E02.9).

The corpus: the distinct single-statement queries of the regress suite (the raw-parse corpus of
tests/harness/tools/diff_rawparse.py, $LOUP_PG_SCRATCH/actions/rawparse/corpus-regress.json), each sent to a fresh
reference cluster as a Parse message (parse analysis without execution, so no statement changes what the next one
sees). The cluster logs (csvlog, debug_print_parse = on, debug_pretty_print = off) the analyzed Query
(nodeToStringWithLocations wrapped by print.c's format_node_dump); an analysis error comes back in the ErrorResponse
(SQLSTATE, message, detail, hint, position, file:line, routine). The session runs with pg_regress's settings
(DateStyle 'Postgres, MDY', TimeZone America/Los_Angeles, IntervalStyle postgres_verbose).

Kept: queries whose analysis succeeds on the fresh cluster, or fails for a reason other than a missing user object
(undefined table or schema, a type / function / operator name the catalogs do not have at all). Raw-parse errors and
multi-statement queries are dropped.

Every kept query is then analyzed by the Loup checker (tests/harness/tools/analyze_check.lpscr, built natively) and
compared: the Query tree byte for byte (after the same format_node_dump wrapping), or the error (SQLSTATE, message,
detail, hint, position, then file:line).

    python3 -I tests/harness/tools/diff_analyze.py                 # collect (once) and compare
    python3 -I tests/harness/tools/diff_analyze.py --recollect     # recollect the reference outcomes
    python3 -I tests/harness/tools/diff_analyze.py --limit 2000    # the first N queries
    python3 -I tests/harness/tools/diff_analyze.py --exe PATH      # an already built native checker
    python3 -I tests/harness/tools/diff_analyze.py --query 'select 1'   # one query: reference vs Loup, unwrapped
    python3 -I tests/harness/tools/diff_analyze.py --rewritten --query 'insert ...'   # the rewritten query list
                                                                   # (debug_print_rewritten vs QueryRewrite)

The cluster lives in tests/harness/tmp_check/anaref (port 55130, 127.0.0.1 only, no Unix socket; DIFF_ANALYZE_DATA / DIFF_ANALYZE_PORT override both) and is stopped
afterwards. The corpus, the native checker and the report go to $LOUP_PG_SCRATCH/analyze (tools/env.sh).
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
import diff_syntax as ds  # noqa: E402  (the wire client, the reference paths)
import diff_rawparse as dr  # noqa: E402  (format_node_dump, unwrap)

csv.field_size_limit(1 << 30)

ROOT = ds.ROOT
TMP = ds.TMP
DATA = os.environ.get("DIFF_ANALYZE_DATA") or os.path.join(TMP, "anaref")
PORT = int(os.environ.get("DIFF_ANALYZE_PORT") or 55130)
SCRATCH = os.environ.get("LOUP_PG_SCRATCH")
WORK = os.path.join(SCRATCH, "analyze") if SCRATCH else os.path.join(TMP, "analyze")
RAW_CORPUS = os.path.join(SCRATCH, "actions", "rawparse", "corpus-regress.json") if SCRATCH else ""
CHECKER = os.path.join(ds.HARNESS, "tools", "analyze_check.lpscr")
REF = ds.REF
C = ds
OPTIONS = ("-c DateStyle=Postgres,MDY -c TimeZone=America/Los_Angeles -c IntervalStyle=postgres_verbose "
           "-c lc_messages=C")
RAW_FILES = ds.LEXER_FILES | ds.GRAMMAR_FILES
# --rewritten: compare the rewritten query list (debug_print_rewritten) instead of the analyzed Query.
REWRITTEN = False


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
                       "autovacuum = off\nlogging_collector = on\nlog_destination = 'csvlog'\n"
                       "log_directory = 'log'\nlog_error_verbosity = verbose\ndebug_print_parse = on\n"
                       "debug_pretty_print = off\nlc_messages = 'C'\nlog_rotation_size = 0\n" % PORT)
    logdir = os.path.join(DATA, "log")
    if os.path.isdir(logdir):
        shutil.rmtree(logdir)
    ds.run([pg("pg_ctl"), "-D", DATA, "-l", os.path.join(TMP, "anaref.log"), "-w", "start"], stdout=subprocess.DEVNULL)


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


def psql_list(sql):
    r = subprocess.run([pg("psql"), "-h", "127.0.0.1", "-p", str(PORT), "-d", "postgres", "-XAtq", "-c", sql],
                       capture_output=True, text=True, check=True)
    return set(r.stdout.split("\n")) - {""}


# ---------------------------------------------------------------- reference outcomes

def regress_queries():
    with open(RAW_CORPUS, encoding="utf-8", errors="surrogateescape") as f:
        raw = json.load(f)
    out = []
    for e in raw:
        if e["ok"] and len(e.get("stmts") or []) == 1 and "\0" not in e["q"] and not e.get("scs_off"):
            out.append(e["q"])
    return out


def collect(queries):
    """Each query as a Parse message; its error from the ErrorResponse, its Query tree from the csvlog."""
    start_cluster(fresh=True)
    try:
        conn = ds.Conn(PORT, getpass.getuser(), "postgres",
                       OPTIONS + (" -c debug_print_rewritten=on" if REWRITTEN else ""))
        errors = {}
        t = time.time()
        for i, q in enumerate(queries):
            err = conn.parse_only(q)
            if err:
                errors[i] = err
        conn.sock.close()
        print("reference: %d Parse messages in %.0fs" % (len(queries), time.time() - t))
        pronames = psql_list("select distinct proname from pg_proc")
        oprnames = psql_list("select distinct oprname from pg_operator")
        time.sleep(1.0)
    finally:
        stop_cluster()
    trees = {}
    for r in log_rows():
        if r[C.C_SEVERITY] == "LOG" and r[C.C_MESSAGE] == ("rewritten parse tree:" if REWRITTEN else "parse tree:") and r[C.C_QUERY]:
            trees.setdefault(r[C.C_QUERY], r[C.C_DETAIL])
    corpus = []
    dropped = {}

    def drop(why):
        dropped[why] = dropped.get(why, 0) + 1

    for i, q in enumerate(queries):
        err = errors.get(i)
        tree = trees.get(q)
        if tree is not None:
            # Analysis succeeded (a later error, if any, came from the rewriter or planning).
            corpus.append({"q": q, "ok": True, "tree": tree})
            continue
        if err is None:
            drop("no tree logged and no error")
            continue
        e = {"q": q, "ok": False, "sqlstate": err.get("C", ""), "message": err.get("M", ""),
             "detail": err.get("D", ""), "hint": err.get("H", ""), "position": int(err.get("P", "0") or 0),
             "file": err.get("F", ""), "line": int(err.get("L", "0") or 0), "routine": err.get("R", "")}
        if e["file"] in RAW_FILES:
            drop("raw parse error")
        elif e["message"] == "cannot insert multiple commands into a prepared statement":
            drop("multiple statements")
        elif missing_user_object(e, pronames, oprnames):
            drop("missing user object (%s)" % e["sqlstate"])
        else:
            corpus.append(e)
    print("corpus: %d queries kept (%d analyzed, %d analysis errors)" % (
        len(corpus), sum(1 for e in corpus if e["ok"]), sum(1 for e in corpus if not e["ok"])))
    for k in sorted(dropped):
        print("  dropped %7d  %s" % (dropped[k], k))
    return corpus


FUNC_RE = re.compile(r'^(?:function|procedure) (?:[\w"]+\.)?"?([^"(]+)"?\(.*\) does not exist$')
OPER_RE = re.compile(r'^operator does not exist: (?:.* )?(?:[\w"]+\.)?(\S+) .*$|^operator does not exist: (\S+) .*$')


def missing_user_object(e, pronames, oprnames):
    st, msg = e["sqlstate"], e["message"]
    if st in ("42P01", "3F000"):
        return True
    if st == "42704" and msg.endswith("does not exist"):
        return True
    if st == "42883":
        m = FUNC_RE.match(msg)
        if m:
            return m.group(1) not in pronames
        if msg.startswith("operator does not exist: "):
            body = msg[len("operator does not exist: "):].split(" ")
            names = [w for w in body if w and not re.match(r"^[\w\[\]\"().,]+$", w)] or body
            return not any(n.split(".")[-1] in oprnames for n in names)
    return False


# ---------------------------------------------------------------- the Loup side

def loup_env():
    env = ds.loup_env()
    env["TMPDIR"] = os.path.join(SCRATCH, "tmp") if SCRATCH else env.get("TMPDIR", "")
    return env


def build_native():
    pkg = os.path.join(WORK, "analyze_check_native")
    os.makedirs(os.path.join(pkg, "src"), exist_ok=True)
    with open(CHECKER, encoding="utf-8") as f:
        src = f.read()
    src = src.replace("@mode(host.scripted)", "@mode(host.native)", 1)
    src = re.sub(r"\nmain\(\);\s*$", "\n", src)
    with open(os.path.join(pkg, "src", "main.loup"), "w", encoding="utf-8") as f:
        f.write(src)
    with open(os.path.join(pkg, "analyze_check.lppkg"), "w", encoding="utf-8") as f:
        f.write('[package]\nname = "analyze-check"\nversion = "0.1.0"\n\n[build]\nentry = "src/main.loup"\n'
                'target = "native"\n\n[permissions]\ngrant = ["fs"]\n')
    exe = os.path.join(pkg, "analyze_check")
    t = time.time()
    # --no-cache: the build cache misses edits to imported modules outside the package
    # (status/loup-asks/build-cache-external-imports.md).
    r = subprocess.run(["/usr/bin/time", "-f", "%e %M", "loup", "build", "--no-cache", "--runtime", "libos", "-o", exe],
                       cwd=pkg, env=loup_env(), capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("diff_analyze: native build failed:\n" + "\n".join(l for l in (r.stdout + r.stderr).splitlines()
                                                                    if "W_ANY" not in l)[-6000:])
    stats = r.stderr.strip().splitlines()[-1].split()
    print("native checker built in %.0fs (peak RSS %.0f MB)" % (time.time() - t, int(stats[1]) / 1024))
    return exe


def pg_micros(unix_seconds):
    """A Unix time as a PostgreSQL TimestampTz (microseconds since 2000-01-01 00:00 UTC)."""
    return int((unix_seconds - 946684800) * 1000000)


def loup_check(queries, exe, batch=3000, xact_time=None):
    """Run the checker over the queries (natively in batches: one process per batch bounds native leaks).
    xact_time (Unix seconds) is the transaction start the checker uses for 'today', 'now' etc.: the time the
    reference outcomes were collected, so date-only constants match."""
    if xact_time is None:
        xact_time = time.time()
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
        cmd.append(str(pg_micros(xact_time)))
        if REWRITTEN:
            cmd.append("rewrite")
        r = subprocess.run(cmd, env=loup_env(), capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("diff_analyze: checker failed on queries %d..%d:\n%s" % (lo, lo + len(part),
                                                                              (r.stdout + r.stderr)[-4000:]))
        with open(rfile, "rb") as f:
            got = f.read().split(b"\0")[:-1]
        if len(got) != len(part):
            sys.exit("diff_analyze: %d results for %d queries" % (len(got), len(part)))
        recs.extend(got)
    secs = time.time() - t
    print("Loup checker (%s): %d queries in %.1fs (%.0f queries/s)"
          % ("native" if exe else "interpreted", len(queries), secs, len(queries) / max(secs, 1e-9)))
    out = []
    for rec in recs:
        if rec.startswith(b"OK "):
            out.append({"ok": True, "tree": rec[3:]})
        elif rec.startswith(b"CRASH "):
            out.append({"ok": False, "crash": True, "message": rec[6:].decode("utf-8", "surrogateescape"),
                        "sqlstate": "", "detail": "", "hint": "", "position": 0, "file": "", "line": 0})
        else:
            head, msg, detail, hint = rec.decode("utf-8", "surrogateescape").split("\x01", 3)
            parts = head.split(" ", 4)
            sqlstate, pos, where = parts[1], parts[2], parts[3]
            out.append({"ok": False, "sqlstate": sqlstate, "position": int(pos), "file": where.rsplit(":", 1)[0],
                        "line": int(where.rsplit(":", 1)[1]), "routine": parts[4] if len(parts) > 4 else "",
                        "message": msg, "detail": detail, "hint": hint})
    return out


# ---------------------------------------------------------------- comparison

def first_difference(a, b):
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    lo = max(0, i - 150)
    return {"at": i, "reference": a[lo:i + 150], "loup": b[lo:i + 150]}


def diff_category(a, b):
    """A short label for where two Query trees first differ: the innermost node and field at that point."""
    i = 0
    n = min(len(a), len(b))
    while i < n and a[i] == b[i]:
        i += 1
    head = a[:i]
    node = re.findall(r"\{(\w+)", head)
    field = re.findall(r" :(\w+)", head)
    return "%s.%s" % (node[-1] if node else "?", field[-1] if field else "?")


def compare(corpus, results, report):
    counts = {}
    examples = {}
    sub = {}

    def note(cat, e, l, extra=None):
        counts[cat] = counts.get(cat, 0) + 1
        ex = examples.setdefault(cat, [])
        if len(ex) < 12:
            item = {"query": e["q"][:500]}
            if extra:
                item.update(extra)
            else:
                item["reference"] = {k: v for k, v in e.items() if k not in ("q", "tree")}
                item["loup"] = {k: v for k, v in l.items() if k != "tree"}
            ex.append(item)

    for e, l in zip(corpus, results):
        if l.get("crash"):
            note("DIFFER: Loup checker crashed (internal exception)", e, l)
            key = l["message"][:90]
            sub[key] = sub.get(key, 0) + 1
            continue
        if e["ok"]:
            if not l["ok"]:
                note("DIFFER: reference analyzes, Loup raises an error", e, l)
                msg = l["message"] if "not implemented" in l["message"] else re.sub(r'"[^"]*"', '""', l["message"])
                key = "%s %s" % (l["sqlstate"], msg[:80])
                sub[key] = sub.get(key, 0) + 1
            else:
                ref = e["tree"].encode("utf-8", "surrogateescape")
                ours = dr.format_node_dump(l["tree"])
                if ours == ref:
                    note("identical Query tree", e, l)
                else:
                    a = dr.unwrap(e["tree"])
                    b = l["tree"].decode("utf-8", "surrogateescape")
                    note("DIFFER: Query tree", e, l, first_difference(a, b))
                    key = "tree " + diff_category(a, b)
                    sub[key] = sub.get(key, 0) + 1
        else:
            if l["ok"]:
                note("DIFFER: reference raises an error, Loup analyzes", e, l)
                key = "%s %s" % (e["sqlstate"], re.sub(r'"[^"]*"', '""', e["message"])[:80])
                sub["accepts: " + key] = sub.get("accepts: " + key, 0) + 1
            elif (l["sqlstate"], l["message"], l["detail"], l["hint"], l["position"]) != (
                    e["sqlstate"], e["message"], e["detail"], e["hint"], e["position"]):
                note("DIFFER: a different error", e, l)
                key = "%s %s" % (e["sqlstate"], re.sub(r'"[^"]*"', '""', e["message"])[:80])
                sub["error: " + key] = sub.get("error: " + key, 0) + 1
            elif (l["file"], l["line"], l.get("routine", "")) != (e["file"], e["line"], e.get("routine", "")):
                note("DIFFER: same error, different upstream file:line (routine)", e, l)
            else:
                note("identical error", e, l)
    print("\n%d queries" % len(corpus))
    for cat in sorted(counts):
        print("  %7d  %s" % (counts[cat], cat))
    print("\nlargest difference categories:")
    for k, v in sorted(sub.items(), key=lambda kv: -kv[1])[:40]:
        print("  %7d  %s" % (v, k))
    report["counts"] = counts
    report["categories"] = sorted(sub.items(), key=lambda kv: -kv[1])
    report["examples"] = examples
    return sum(v for k, v in counts.items() if k.startswith("DIFFER"))


def main():
    ap = argparse.ArgumentParser(description="Parse analysis parity of the Loup analyzer with PostgreSQL 19.0")
    ap.add_argument("--recollect", action="store_true", help="recollect the reference outcomes")
    ap.add_argument("--collect-only", action="store_true", help="collect the corpus, do not run the Loup checker")
    ap.add_argument("--limit", type=int, default=0, help="check only the first N queries")
    ap.add_argument("--grep", help="check only queries matching this regular expression")
    ap.add_argument("--interpreted", action="store_true", help="run the checker under `loup run` (slow)")
    ap.add_argument("--exe", help="use this already built native checker")
    ap.add_argument("--build-only", action="store_true", help="build the native checker and stop")
    ap.add_argument("--query", action="append", help="check these queries only (reference collected on the fly)")
    ap.add_argument("--rewritten", action="store_true",
                    help="compare the rewritten query list (with --query; debug_print_rewritten vs QueryRewrite)")
    args = ap.parse_args()
    global REWRITTEN
    REWRITTEN = args.rewritten
    if REWRITTEN and not args.query:
        sys.exit("diff_analyze: --rewritten needs --query")
    os.makedirs(WORK, exist_ok=True)
    f1 = os.path.join(WORK, "corpus.json")
    if args.build_only:
        print(build_native())
        return
    if args.query:
        corpus = collect(args.query)
    else:
        if args.recollect or not os.path.exists(f1):
            corpus = collect(regress_queries())
            with open(f1, "w", encoding="utf-8", errors="surrogateescape") as f:
                json.dump(corpus, f)
        with open(f1, encoding="utf-8", errors="surrogateescape") as f:
            corpus = json.load(f)
    if args.collect_only:
        return
    if args.grep:
        corpus = [e for e in corpus if re.search(args.grep, e["q"])]
    if args.limit:
        corpus = corpus[:args.limit]
    exe = None if args.interpreted else (args.exe or build_native())
    collected = time.time() if args.query else os.path.getmtime(f1)
    results = loup_check([e["q"] for e in corpus], exe, xact_time=collected)
    report = {}
    bad = compare(corpus, results, report)
    if args.query:
        for e, l in zip(corpus, results):
            print("\nQUERY: %s" % e["q"])
            print("REF:  %s" % (dr.unwrap(e["tree"]) if e["ok"] else json.dumps(e)))
            print("LOUP: %s" % (l["tree"].decode("utf-8", "surrogateescape") if l["ok"] else json.dumps(l)))
    out = os.path.join(WORK, "report.json")
    with open(out, "w", encoding="utf-8", errors="surrogateescape") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    print("\nreport with examples: %s" % out)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
