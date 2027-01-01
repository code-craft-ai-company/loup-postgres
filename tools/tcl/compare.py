#!/usr/bin/env python3
"""Runs Tcl snippets with Tcl's own tclsh and with ours (source/port/tcl) and shows where they differ.

Usage: compare.py [--tclsh PROGRAM] [--ours PROGRAM] [--max N] [--short] FILE...

A file holds snippets separated by lines "%%%". Each runs in two ways, as a literal body of catch (which Tcl compiles in
place) and as the value of a variable; the results, the options of catch and errorInfo are compared.
"""
import argparse, concurrent.futures, difflib, os, subprocess, sys, tempfile

# tclsh: without the `unknown` of init.tcl, which a safe interpreter has not either
# (after it has loaded the library of `clock`)
HEAD = "catch {clock format 0}\ncatch {clock scan 0 -format %Y}\ncatch {rename unknown {}}\n"

WAYS = [
    "set __c [catch {\n%s\n} __r __o]\n",
    "set __s {\n%s\n}\nset __c [catch $__s __r __o]\n",
]
TAIL = """
puts "code $__c"
puts "result <$__r>"
catch {dict unset __o -errorstack}
catch {dict unset __o -during -errorstack}
if {$__c != 1} {catch {dict unset __o -errorcode}}
puts "options <$__o>"
if {$__c == 1} {puts "info <$::errorInfo>\\ncode <$::errorCode>"}
"""
# --short: without the trace, for what Tcl has written in Tcl
SHORT = """
puts "code $__c"
puts "result <$__r>"
if {$__c == 1} {puts "code <$::errorCode>"}
"""


def run(program, path):
    try:
        p = subprocess.run([program, path], capture_output=True, timeout=20, stdin=subprocess.DEVNULL)
        return p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


def check(job):
    args, name, n, way, text, folder = job
    path = os.path.join(folder, "%d-%d.tcl" % (n, way))
    with open(path, "w") as f:
        f.write(HEAD + WAYS[way] % text + (SHORT if args.short else TAIL))
    return name, n, way, text, run(args.tclsh, path), run(args.ours, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tclsh", default="tclsh8.6")
    ap.add_argument("--ours", default="build/tclsh")
    ap.add_argument("--short", action="store_true")
    ap.add_argument("--max", type=int, default=20)
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    bad = total = 0
    with tempfile.TemporaryDirectory() as folder, concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs = []
        for name in args.files:
            for text in open(name).read().split("\n%%%\n"):
                for way in range(2):
                    jobs.append((args, name, len(jobs), way, text.strip("\n"), folder))
        shown = {}
        for name, n, way, text, theirs, ours in pool.map(check, jobs):
            total += 1
            if theirs == ours:
                continue
            bad += 1
            a, b = theirs.split("\n"), ours.split("\n")
            diff = [l for l in difflib.unified_diff(a, b, lineterm="", n=0) if l[:2] not in ("--", "++", "@@")]
            # the options repeat errorInfo
            if "info <" in theirs and "info <" in ours:
                cut = lambda t: t[:t.index("options <")].split("\n") + t[t.index("\ninfo <"):].split("\n")
                d = [l for l in difflib.unified_diff(cut(theirs), cut(ours), lineterm="", n=0)
                     if l[:2] not in ("--", "++", "@@")]
                diff = d or diff
            key = "\n".join(diff)
            if shown.get((name, text)) == key:
                continue
            shown[(name, text)] = key
            if len(shown) <= args.max:
                print("=== way %d: %s\n%s" % (way, text, key))
    print("%d of %d differ" % (bad, total))
    return bad != 0


sys.exit(main())
