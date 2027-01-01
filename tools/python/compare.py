#!/usr/bin/env python3
"""Runs Python programs with the installed Python 3.12 and with ours (source/port/python) and shows where they differ.

Usage: compare.py [--python PROGRAM] [--ours PROGRAM] [--max N] FILE...

A file holds programs separated by lines "%%%". What they write to their standard output and error, and their exit codes,
are compared. Of tracebacks only the last line is, and addresses are made the same.
"""
import argparse, concurrent.futures, difflib, os, re, subprocess, sys, tempfile


def plain(text):
    text = re.sub(r"\b0x[0-9a-f]{6,}\b", "0xADDR", text)
    out, inside = [], False
    for line in text.split("\n"):
        if line.startswith("Traceback (most recent call last):"):
            inside = True
            continue
        if inside and line.startswith(" "):
            continue
        inside = False
        out.append(line)
    return "\n".join(out)


def run(program, folder, n):
    try:
        env = dict(os.environ, PYTHONHASHSEED="0", PYTHONWARNINGS="ignore::SyntaxWarning", PYTHONDONTWRITEBYTECODE="1")
        p = subprocess.run(program + ["%d.py" % n], capture_output=True, timeout=30, stdin=subprocess.DEVNULL, cwd=folder, env=env)
        return plain("%s%s\nexit %d" % (p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace"), p.returncode))
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


def check(job):
    args, n, text, folder = job
    with open(os.path.join(folder, "%d.py" % n), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    return n, text, run([args.python], folder, n), run([args.ours], folder, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--python", default="python3.12")
    ap.add_argument("--ours", default="build/pyrun")
    ap.add_argument("--max", type=int, default=20)
    ap.add_argument("--lines", type=int, default=12)
    ap.add_argument("--width", type=int, default=200)
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    args.ours = os.path.abspath(args.ours)
    lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "source", "port", "python")
    os.environ.setdefault("LOUP_PYTHONLIB", "%s/own:%s/lib" % (lib, lib))
    bad = total = 0
    with tempfile.TemporaryDirectory() as folder, concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs = []
        for name in args.files:
            for text in open(name, encoding="utf-8").read().split("\n%%%\n"):
                jobs.append((args, len(jobs), text.strip("\n"), folder))
        for n, text, theirs, ours in pool.map(check, jobs):
            total += 1
            if theirs == ours:
                continue
            bad += 1
            if bad <= args.max:
                diff = [l for l in difflib.unified_diff(theirs.split("\n"), ours.split("\n"), lineterm="", n=0)
                        if l[:3] not in ("---", "+++") and l[:2] != "@@"]
                print("=== program %d: %s\n%s" % (n, text.split("\n")[0], "\n".join(l[:args.width] for l in diff[:args.lines])))
    print("%d of %d differ" % (bad, total))
    return bad != 0


sys.exit(main())
