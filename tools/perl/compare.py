#!/usr/bin/env python3
"""Runs Perl programs with the installed perl and with ours (source/port/perl) and shows where they differ.

Usage: compare.py [--perl PROGRAM] [--ours PROGRAM] [--max N] FILE...

A file holds programs separated by lines "%%%". What they write to their standard output and error, and their exit codes,
are compared; the name of the program is the same for both.
"""
import argparse, concurrent.futures, difflib, os, subprocess, sys, tempfile


def run(program, folder, n):
    try:
        p = subprocess.run([program, "%d.pl" % n], capture_output=True, timeout=20, stdin=subprocess.DEVNULL, cwd=folder)
        return "%s%s\nexit %d" % (p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace"), p.returncode)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


def check(job):
    args, n, text, folder = job
    with open(os.path.join(folder, "%d.pl" % n), "w") as f:
        f.write(text + "\n")
    return n, text, run(args.perl, folder, n), run(args.ours, folder, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--perl", default="perl")
    ap.add_argument("--ours", default="build/perlrun")
    ap.add_argument("--max", type=int, default=20)
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    args.ours = os.path.abspath(args.ours)
    bad = total = 0
    with tempfile.TemporaryDirectory() as folder, concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs = []
        for name in args.files:
            for text in open(name).read().split("\n%%%\n"):
                jobs.append((args, len(jobs), text.strip("\n"), folder))
        for n, text, theirs, ours in pool.map(check, jobs):
            total += 1
            if theirs == ours:
                continue
            bad += 1
            if bad <= args.max:
                diff = [l for l in difflib.unified_diff(theirs.split("\n"), ours.split("\n"), lineterm="", n=0)
                        if l[:3] not in ("---", "+++") and l[:2] != "@@"]
                print("=== %s\n%s" % (text, "\n".join(diff)))
    print("%d of %d differ" % (bad, total))
    return bad != 0


sys.exit(main())
