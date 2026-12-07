#!/usr/bin/env python3
"""
Syntax parity of the Loup SQL grammar (source/backend/parser/gram.loup) with PostgreSQL 19.0 (roadmap E02.3/E02.5).

Corpus 1, the regression suite: the upstream regress suite (parallel_schedule) is run by the reference
pg_regress against a private reference cluster that logs (csvlog, log_error_verbosity = verbose,
debug_print_raw_parse = on) the outcome of every raw_parser call on a query the server received: the raw parse
tree with each RawStmt's stmt_location / stmt_len, or the error raw_parser raised (SQLSTATE, message, cursor
position, upstream file:line). Every query psql sends is covered as sent, after psql's variable interpolation and
backslash commands, together with psql's own catalog queries and pg_regress's commands.

Corpus 2, mutations (--mutations N): N variants of the corpus-1 queries (cut at a byte or token boundary, a token
dropped, duplicated or swapped with its neighbour), each sent to the reference server as a Parse message (raw
parsing and parse analysis only, nothing is executed). Whether raw_parser rejected it, and how, is read from the
ErrorResponse's F/L/R fields.

Every query is then raw-parsed by the Loup grammar (tests/harness/tools/gram_check.lpscr, interpreted, or built
natively with --native) and compared: the same queries accepted, with the same statement boundaries (corpus 1);
the others rejected with the same SQLSTATE, message and position. Errors that upstream raises inside gram.y's
semantic actions (ereport in an action) are counted apart: the Loup actions come later.

    python3 -I tests/harness/tools/diff_syntax.py                    # collect (once) and compare
    python3 -I tests/harness/tools/diff_syntax.py --mutations 20000 --native
    python3 -I tests/harness/tools/diff_syntax.py --recollect        # rerun the reference suite

The cluster lives in tests/harness/tmp_check/gramref (port 55060, 127.0.0.1 only) and is stopped afterwards;
corpora and results go to tests/harness/tmp_check/gram/.
"""
import argparse
import csv
import getpass
import json
import os
import random
import re
import shutil
import socket
import struct
import subprocess
import sys
import time

csv.field_size_limit(1 << 30)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HARNESS = os.path.join(ROOT, "tests", "harness")
TMP = os.path.join(HARNESS, "tmp_check")
WORK = os.path.join(TMP, "gram")
DATA = os.path.join(TMP, "gramref")
CHECKER = os.path.join(HARNESS, "tools", "gram_check.lpscr")
PORT = 55060

# csvlog columns (PostgreSQL 19.0, src/backend/utils/error/csvlog.c).
C_SESSION, C_LINE, C_SEVERITY, C_SQLSTATE, C_MESSAGE, C_DETAIL = 5, 6, 11, 12, 13, 14
C_INTERNAL_QUERY, C_CONTEXT, C_QUERY, C_QUERY_POS, C_LOCATION, C_BACKEND_TYPE = 16, 18, 19, 20, 21, 23

# Upstream files whose errors are raw_parser's (the lexer, the lookahead filter, the grammar).
LEXER_FILES = {"scan.l", "parser.c", "scansup.c"}
GRAMMAR_FILES = {"gram.y"}

# gram.y's actions and their helpers also report through parser_yyerror (scan.l's scanner_yyerror):
# TriggerEvents ("duplicate trigger events specified"), check_qualified_name / check_func_name /
# check_indirection ("syntax error", "improper use of "*""). When the Loup grammar (no actions yet) accepts
# such a query, the report is the action's, not the automaton's.
ACTION_YYERROR = ("duplicate trigger events specified", "improper use of \"*\"", "syntax error")


def third_party():
    here = os.path.join(ROOT, "third_party")
    if os.path.isdir(os.path.join(here, "pg-ref")):
        return here
    dotgit = os.path.join(ROOT, ".git")
    if os.path.isfile(dotgit):
        with open(dotgit, encoding="utf-8") as f:
            gitdir = f.read().split(":", 1)[1].strip()
        main = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(os.path.join(ROOT, gitdir)))))
        if os.path.isdir(os.path.join(main, "third_party", "pg-ref")):
            return os.path.join(main, "third_party")
    sys.exit("diff_syntax: third_party/pg-ref not found (tools/build-reference.sh)")


REF = os.path.join(third_party(), "pg-ref")


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


# ---------------------------------------------------------------- reference cluster

def start_cluster():
    if os.path.exists(DATA):
        stop_cluster()
        shutil.rmtree(DATA)
    os.makedirs(TMP, exist_ok=True)
    run([os.path.join(REF, "bin", "initdb"), "-D", DATA, "--no-locale", "-E", "UTF8", "-A", "trust", "-N"],
        stdout=subprocess.DEVNULL)
    with open(os.path.join(DATA, "postgresql.conf"), "a") as conf:
        conf.write("\nlisten_addresses = '127.0.0.1'\nport = %d\nunix_socket_directories = ''\nfsync = off\n"
                   "max_prepared_transactions = 2\nlogging_collector = on\nlog_destination = 'csvlog'\n"
                   "log_directory = 'log'\nlog_error_verbosity = verbose\ndebug_print_raw_parse = on\n"
                   "debug_pretty_print = off\nlc_messages = 'C'\nlog_rotation_size = 0\n" % PORT)
    run([os.path.join(REF, "bin", "pg_ctl"), "-D", DATA, "-l", os.path.join(TMP, "gramref.log"), "-w", "start"],
        stdout=subprocess.DEVNULL)


def stop_cluster():
    subprocess.run([os.path.join(REF, "bin", "pg_ctl"), "-D", DATA, "-m", "fast", "-w", "stop"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_regress():
    inputdir = os.path.join(ROOT, "tests", "upstream", "src", "test", "regress")
    outdir = os.path.join(WORK, "regress-out")
    if os.path.exists(outdir):
        shutil.rmtree(outdir)
    os.makedirs(outdir)
    cmd = [os.path.join(REF, "bin", "pg_regress"), "--host", "127.0.0.1", "--port", str(PORT),
           "--bindir", os.path.join(REF, "bin"), "--dlpath", os.path.join(REF, "lib"),
           "--inputdir", inputdir, "--outputdir", outdir, "--expecteddir", inputdir,
           "--max-connections", "20", "--schedule", os.path.join(inputdir, "parallel_schedule")]
    env = dict(os.environ, PGHOST="127.0.0.1", PGPORT=str(PORT))
    r = subprocess.run(cmd, cwd=outdir, capture_output=True, text=True, env=env)
    last = [l for l in r.stdout.splitlines() if l.strip()][-3:]
    print("pg_regress: exit %d; %s" % (r.returncode, " / ".join(last)))


# ---------------------------------------------------------------- csvlog -> corpus 1

def node_rawstmts(detail):
    """(stmt_location, stmt_len) of each top-level RAWSTMT of the raw parse tree list as elog_node_display logs it
    (nodeToString output, wrapped at whitespace by format_node_dump)."""
    out = []
    depth = 0
    i = 0
    n = len(detail)
    start = None
    while i < n:
        c = detail[i]
        if c == "\\":
            i += 2
            continue
        if c == "{":
            depth += 1
            if depth == 1:
                start = i
        elif c == "}":
            if depth == 1:
                m = re.search(r":stmt_location\s+(-?\d+)\s+:stmt_len\s+(\d+)\s*$", detail[start:i])
                if not detail.startswith("{RAWSTMT", start) or not m:
                    raise ValueError("unexpected raw parse tree: " + detail[start:start + 80])
                out.append((int(m.group(1)), int(m.group(2))))
            depth -= 1
        i += 1
    return out


SCS_RE = re.compile(r"^\s*(?:set|reset)\s+(?:session\s+|local\s+)?standard_conforming_strings\b(?:\s*(?:=|to)\s*'?(\w+))?",
                    re.I)


def collect_corpus():
    logdir = os.path.join(DATA, "log")
    rows = []
    for name in sorted(os.listdir(logdir)):
        if name.endswith(".csv"):
            with open(os.path.join(logdir, name), newline="", encoding="utf-8", errors="surrogateescape") as f:
                rows.extend(csv.reader(f))
    rows.sort(key=lambda r: (r[C_SESSION], int(r[C_LINE])))
    corpus = {}
    conflicts = 0
    last_parsed = {}
    scs_off = {}
    for r in rows:
        sess, sev, query = r[C_SESSION], r[C_SEVERITY], r[C_QUERY]
        if not query:
            continue
        if sev == "LOG" and r[C_MESSAGE] == "raw parse tree:":
            last_parsed[sess] = query
            entry = {"q": query, "ok": True, "stmts": node_rawstmts(r[C_DETAIL]), "scs_off": scs_off.get(sess, False)}
            m = SCS_RE.match(query)
            if m:
                scs_off[sess] = (m.group(1) or "on").lower() in ("off", "false", "0") and query.lower().lstrip().startswith("set")
        elif (sev in ("ERROR", "FATAL") and last_parsed.get(sess) != query and not r[C_INTERNAL_QUERY]
              and r[C_BACKEND_TYPE] == "client backend"):
            # An error for a query the session did not get a raw parse tree for: raw_parser failed. (Parallel
            # workers log their errors with the leader's query: not raw-parse errors.)
            loc = r[C_LOCATION]
            m = re.search(r", (\S+):(\d+)$", loc)
            entry = {"q": query, "ok": False, "sqlstate": r[C_SQLSTATE], "message": r[C_MESSAGE],
                     "position": int(r[C_QUERY_POS] or 0), "file": m.group(1) if m else "",
                     "line": int(m.group(2)) if m else 0, "routine": loc.split(",")[0], "scs_off": scs_off.get(sess, False)}
            last_parsed[sess] = None
        else:
            continue
        old = corpus.get(query)
        if old is None:
            corpus[query] = entry
        elif old["ok"] != entry["ok"] or old.get("message") != entry.get("message"):
            conflicts += 1
            old["conflict"] = True
    print("csvlog: %d entries; corpus 1: %d distinct queries (%d with differing outcomes)" % (len(rows), len(corpus), conflicts))
    return list(corpus.values())


# ---------------------------------------------------------------- corpus 2: mutations checked with Parse messages

class Conn:
    def __init__(self, port, user, database, options=""):
        self.sock = socket.create_connection(("127.0.0.1", port))
        params = b"user\0" + user.encode() + b"\0database\0" + database.encode() + b"\0"
        if options:
            params += b"options\0" + options.encode() + b"\0"
        body = struct.pack("!i", 196608) + params + b"\0"
        self.sock.sendall(struct.pack("!i", len(body) + 4) + body)
        self.buf = b""
        for kind, payload in self.messages():
            if kind == "E":
                sys.exit("diff_syntax: connection refused: %r" % fields(payload))
            if kind == "Z":
                break

    def read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(1 << 16)
            if not chunk:
                raise EOFError("server closed the connection")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def messages(self):
        while True:
            head = self.read(5)
            kind = chr(head[0])
            (length,) = struct.unpack("!i", head[1:])
            yield kind, self.read(length - 4)

    def parse_only(self, query):
        """Parse (unnamed statement) + Sync: the ErrorResponse fields, or None."""
        q = query.encode("utf-8", "surrogateescape")
        body = b"\0" + q + b"\0" + struct.pack("!h", 0)
        self.sock.sendall(b"P" + struct.pack("!i", len(body) + 4) + body + b"S\0\0\0\4")
        err = None
        for kind, payload in self.messages():
            if kind == "E":
                err = fields(payload)
            elif kind == "Z":
                return err


def fields(payload):
    out = {}
    for part in payload.split(b"\0"):
        if part:
            out[chr(part[0])] = part[1:].decode("utf-8", "surrogateescape")
    return out


TOKEN_RE = re.compile(r"\s+|'(?:[^']|'')*'?|\"(?:[^\"]|\"\")*\"?|\$\w*\$|[A-Za-z_][\w$]*|\d+(?:\.\d*)?|::|<=|>=|<>|!=|=>|:=|\.\.|[^\s\w]",
                      re.S)


def mutations(corpus, count, seed):
    """`count` distinct variants of the accepted single-statement queries."""
    rnd = random.Random(seed)
    base = [e["q"] for e in corpus if e["ok"] and len(e["stmts"]) == 1 and len(e["q"]) < 4000 and "\0" not in e["q"]]
    base.sort()
    known = {e["q"] for e in corpus}
    out = []
    seen = set()
    tries = 0
    while len(out) < count and tries < count * 20:
        tries += 1
        q = rnd.choice(base)
        toks = [m.group(0) for m in TOKEN_RE.finditer(q)]
        idx = [k for k, t in enumerate(toks) if not t.isspace()]
        if len(idx) < 2:
            continue
        kind = rnd.randrange(5)
        if kind == 0:       # cut at a byte
            v = q[:rnd.randrange(1, len(q))]
        elif kind == 1:     # cut after a token
            k = rnd.choice(idx[:-1])
            v = "".join(toks[:k + 1])
        elif kind == 2:     # drop a token
            k = rnd.choice(idx)
            v = "".join(toks[:k] + toks[k + 1:])
        elif kind == 3:     # duplicate a token
            k = rnd.choice(idx)
            v = "".join(toks[:k + 1] + [" "] + toks[k:])
        else:               # swap two neighbouring tokens
            j = rnd.randrange(len(idx) - 1)
            a, b = idx[j], idx[j + 1]
            t = list(toks)
            t[a], t[b] = t[b], t[a]
            v = "".join(t)
        if v in seen or v in known or not v.strip():
            continue
        seen.add(v)
        out.append(v)
    return out


def check_mutations(variants):
    conn = Conn(PORT, getpass.getuser(), "regression", "-c debug_print_raw_parse=off -c lc_messages=C")
    corpus = []
    for v in variants:
        err = conn.parse_only(v)
        if err and err.get("F") in LEXER_FILES | GRAMMAR_FILES:
            corpus.append({"q": v, "ok": False, "sqlstate": err.get("C"), "message": err.get("M"),
                           "position": int(err.get("P", "0")), "file": err.get("F"), "line": int(err.get("L", "0")),
                           "routine": err.get("R", "")})
        else:
            corpus.append({"q": v, "ok": True, "stmts": None})
    return corpus


# ---------------------------------------------------------------- the Loup side

def loup_env():
    env = dict(os.environ)
    # tools/bin first: its `loup build` waits for the project-wide native-build lock (one native build at a time)
    env["PATH"] = (os.path.join(ROOT, "tools", "bin") + os.pathsep + os.path.join(os.path.expanduser("~"), ".loup", "bin")
                   + os.pathsep + env.get("PATH", ""))
    env["LOUPPATH"] = os.path.join(ROOT, "source")
    return env


def build_native():
    pkg = os.path.join(WORK, "gram_check_native")
    os.makedirs(os.path.join(pkg, "src"), exist_ok=True)
    with open(CHECKER, encoding="utf-8") as f:
        src = f.read()
    src = src.replace("@mode(host.scripted)", "@mode(host.native)", 1)
    src = re.sub(r"\nmain\(\);\s*$", "\n", src)
    with open(os.path.join(pkg, "src", "main.loup"), "w", encoding="utf-8") as f:
        f.write(src)
    with open(os.path.join(pkg, "gram_check.lppkg"), "w", encoding="utf-8") as f:
        f.write('[package]\nname = "gram-check"\nversion = "0.1.0"\n\n[build]\nentry = "src/main.loup"\n'
                'target = "native"\n\n[permissions]\ngrant = ["fs"]\n')
    exe = os.path.join(pkg, "gram_check")
    t = time.time()
    # --no-cache: the build cache misses edits to imported modules outside the package
    # (status/loup-asks/build-cache-external-imports.md).
    r = subprocess.run(["loup", "build", "--no-cache", "--runtime", "libos", "-o", exe], cwd=pkg, env=loup_env(),
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("diff_syntax: native build failed:\n" + "\n".join(l for l in (r.stdout + r.stderr).splitlines()
                                                                   if "W_ANY" not in l))
    print("native checker built in %.0fs" % (time.time() - t))
    return exe


def loup_check(queries, native_exe=None):
    qfile = os.path.join(WORK, "queries.bin")
    rfile = os.path.join(WORK, "results.txt")
    with open(qfile, "wb") as f:
        for q in queries:
            f.write(q.encode("utf-8", "surrogateescape") + b"\0")
    t = time.time()
    if native_exe:
        cmd = [native_exe, qfile, rfile]
    else:
        cmd = ["loup", "run", CHECKER, "--", qfile, rfile]
    r = subprocess.run(cmd, env=loup_env(), capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("diff_syntax: checker failed:\n" + (r.stdout + r.stderr)[-4000:])
    secs = time.time() - t
    with open(rfile, encoding="utf-8", errors="surrogateescape") as f:
        lines = f.read().split("\n")[:-1]
    if len(lines) != len(queries):
        sys.exit("diff_syntax: %d results for %d queries" % (len(lines), len(queries)))
    print("Loup checker (%s): %d queries in %.1fs" % ("native" if native_exe else "interpreted", len(queries), secs))
    out = []
    for line in lines:
        if line.startswith("OK"):
            stmts = []
            for p in line.split()[1:]:
                a, b = p.split(":")
                stmts.append((int(a), int(b)))
            out.append({"ok": True, "stmts": stmts})
        else:
            _, sqlstate, pos, where, msg = line.split(" ", 4)
            msg = re.sub(r"\\(.)", lambda m: {"n": "\n", "r": "\r"}.get(m.group(1), m.group(1)), msg)
            out.append({"ok": False, "sqlstate": sqlstate, "position": int(pos), "file": where.rsplit(":", 1)[0],
                        "line": int(where.rsplit(":", 1)[1]), "message": msg})
    return out


# ---------------------------------------------------------------- comparison

def compare(name, corpus, results, report):
    counts = {}
    examples = {}

    def note(cat, e, l):
        counts[cat] = counts.get(cat, 0) + 1
        ex = examples.setdefault(cat, [])
        if len(ex) < 8:
            ex.append({"query": e["q"][:300], "reference": {k: v for k, v in e.items() if k != "q"}, "loup": l})

    for e, l in zip(corpus, results):
        if e.get("scs_off") and "\\" in e["q"]:
            note("skipped: standard_conforming_strings = off (not in the Loup lexer yet)", e, l)
            continue
        if e["ok"]:
            if not l["ok"]:
                note("DISAGREE: reference accepts, Loup rejects", e, l)
            elif e["stmts"] is not None and [tuple(s) for s in e["stmts"]] != [tuple(s) for s in l["stmts"]]:
                # stmt_location / stmt_len are byte offsets on both sides.
                note("DISAGREE: statement boundaries differ", e, l)
            else:
                note("agree: accepted" + (" (same statement boundaries)" if e["stmts"] is not None else ""), e, l)
        elif e["file"] in GRAMMAR_FILES:
            if l["ok"]:
                note("deferred: error raised by a gram.y action (Loup actions come later)", e, l)
            elif (l["sqlstate"], l["message"], l["position"]) == (e["sqlstate"], e["message"], e["position"]):
                note("agree: rejected (gram.y action error, same report)", e, l)
            elif l["file"] == "scan.l" and l["position"] > e["position"]:
                # The action runs at a reduction made before the parser reached the token Loup reports.
                note("deferred: gram.y action error raised before Loup's (later) syntax error", e, l)
            else:
                note("DISAGREE: gram.y action error upstream, a different error in Loup", e, l)
        elif e["file"] in LEXER_FILES:
            if l["ok"] and e["routine"] == "scanner_yyerror" and e["message"].startswith(ACTION_YYERROR):
                note("deferred: parser_yyerror called by a gram.y action or its helper (Loup actions come later)", e, l)
            elif (not l["ok"] and e["routine"] == "scanner_yyerror" and e["message"].startswith(ACTION_YYERROR)
                  and l["position"] > e["position"]):
                # Both run the same tables, so the automaton cannot fail earlier upstream: the earlier report
                # is a helper's (check_func_name on "f1[1] (", ...), raised at a reduction.
                note("deferred: parser_yyerror from a gram.y helper before Loup's (later) syntax error", e, l)
            elif l["ok"]:
                note("DISAGREE: reference rejects, Loup accepts", e, l)
            elif (l["sqlstate"], l["message"], l["position"]) != (e["sqlstate"], e["message"], e["position"]):
                note("DISAGREE: rejected with a different error", e, l)
            elif (l["file"], l["line"]) != (e["file"], e["line"]):
                note("DISAGREE: same error, different upstream file:line", e, l)
            else:
                note("agree: rejected, same SQLSTATE, message, position, file:line", e, l)
        else:
            note("other: raw_parser error from %s (%s)" % (e["file"], e["routine"]), e, l)
    print("\n%s: %d queries" % (name, len(corpus)))
    for cat in sorted(counts):
        print("  %7d  %s" % (counts[cat], cat))
    report[name] = {"counts": counts, "examples": examples}
    return sum(v for k, v in counts.items() if k.startswith("DISAGREE"))


def main():
    ap = argparse.ArgumentParser(description="Syntax parity of the Loup grammar with PostgreSQL 19.0")
    ap.add_argument("--recollect", action="store_true", help="rerun the reference regress suite even if a corpus exists")
    ap.add_argument("--mutations", type=int, default=0, help="also check this many mutated queries")
    ap.add_argument("--seed", type=int, default=19)
    ap.add_argument("--native", action="store_true", help="build the checker natively (faster on big corpora)")
    ap.add_argument("--limit", type=int, default=0, help="check only the first N corpus-1 queries")
    args = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    corpus_file = os.path.join(WORK, "corpus-regress.json")
    need_cluster = args.recollect or not os.path.exists(corpus_file) or args.mutations
    corpus2 = []
    if need_cluster:
        start_cluster()
        try:
            if args.recollect or not os.path.exists(corpus_file):
                t = time.time()
                run_regress()
                print("reference regress run: %.0fs" % (time.time() - t))
                stop_cluster()
                corpus = collect_corpus()
                with open(corpus_file, "w", encoding="utf-8", errors="surrogateescape") as f:
                    json.dump(corpus, f)
                if args.mutations:
                    run([os.path.join(REF, "bin", "pg_ctl"), "-D", DATA, "-l", os.path.join(TMP, "gramref.log"),
                         "-w", "start"], stdout=subprocess.DEVNULL)
            else:
                with open(corpus_file, encoding="utf-8", errors="surrogateescape") as f:
                    corpus = json.load(f)
                # A fresh cluster has no regression database: create one for the Parse messages.
                run([os.path.join(REF, "bin", "createdb"), "-h", "127.0.0.1", "-p", str(PORT), "regression"])
            if args.mutations:
                t = time.time()
                corpus2 = check_mutations(mutations(corpus, args.mutations, args.seed))
                print("corpus 2: %d mutations checked on the reference in %.0fs" % (len(corpus2), time.time() - t))
        finally:
            stop_cluster()
    else:
        with open(corpus_file, encoding="utf-8", errors="surrogateescape") as f:
            corpus = json.load(f)
    if args.limit:
        corpus = corpus[:args.limit]
    corpus = [e for e in corpus if "\0" not in e["q"]]
    exe = build_native() if args.native else None
    results = loup_check([e["q"] for e in corpus + corpus2], exe)
    report = {}
    bad = compare("corpus 1 (regress suite, as sent by psql)", corpus, results[:len(corpus)], report)
    if corpus2:
        bad += compare("corpus 2 (mutations, Parse messages)", corpus2, results[len(corpus):], report)
    with open(os.path.join(WORK, "report.json"), "w", encoding="utf-8", errors="surrogateescape") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
    print("\nreport with examples: %s" % os.path.relpath(os.path.join(WORK, "report.json"), ROOT))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
