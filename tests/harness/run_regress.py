#!/usr/bin/env python3
"""
Run an upstream pg_regress suite (installcheck mode: no --temp-instance; pg_regress creates the database) against a running server and record the
per-test verdicts in tests/compat/.

    python3 -I tests/harness/run_regress.py --target ref            # throwaway reference 19.0 cluster
    python3 -I tests/harness/run_regress.py --target loup --host /tmp/loup-sock --port 5432
    python3 -I tests/harness/run_regress.py --target ref --tests int4 boolean   # a subset
    python3 -I tests/harness/run_regress.py --suite isolation --target ref      # the isolation suite

The client side is always the reference build's pg_regress + psql (third_party/pg-ref, built by
tools/build-reference.sh). Only the server differs. For --target ref the script initdb's and starts
a private cluster in tests/harness/tmp_check/ and stops it afterwards: a run against ref proves the
harness itself, so ref should pass 100%.

Output: tests/harness/out/<suite>-<target>/ (pg_regress results, regression.diffs) and
tests/compat/<suite>-<target>-latest.json + a dated copy.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "third_party" / "pg-ref"
UPSTREAM = ROOT / "tests" / "upstream"
HARNESS = ROOT / "tests" / "harness"
COMPAT = ROOT / "tests" / "compat"

SUITES = {
    # name: (input dir under tests/upstream, schedule file, driver binary in third_party/pg-ref/bin)
    "regress": ("src/test/regress", "parallel_schedule", "pg_regress"),
    "isolation": ("src/test/isolation", "isolation_schedule", "pg_isolation_regress"),
}

VERDICT = re.compile(r"^(not ok|ok)\s+(\d+)\s+([+-])\s+(\S+)\s+(?:#\s*(.*?)\s+)?(\d+)\s+ms")


def start_reference(port):
    """initdb + start a private reference cluster; return (datadir, socketdir)."""
    tmp = HARNESS / "tmp_check"
    data, sock = tmp / "ref-data", tmp / "ref-sock"
    if data.exists():
        stop_reference(data)
        shutil.rmtree(data)
    sock.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(REF / "bin" / "initdb"), "-D", str(data), "--no-locale", "-E", "UTF8", "-A", "trust", "-N"],
                   check=True, stdout=subprocess.DEVNULL)
    with open(data / "postgresql.conf", "a") as conf:
        conf.write("\nlisten_addresses = ''\nunix_socket_directories = '{}'\nport = {}\nfsync = off\n"
                   "max_prepared_transactions = 2\n".format(sock, port))
    subprocess.run([str(REF / "bin" / "pg_ctl"), "-D", str(data), "-l", str(tmp / "ref.log"), "-w", "start"],
                   check=True, stdout=subprocess.DEVNULL)
    return data, sock


def stop_reference(data):
    subprocess.run([str(REF / "bin" / "pg_ctl"), "-D", str(data), "-m", "fast", "-w", "stop"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def parse(output):
    tests = []
    for line in output.splitlines():
        m = VERDICT.match(line.strip())
        if m:
            tests.append({"name": m.group(4), "ok": m.group(1) == "ok", "parallel": m.group(3) == "+",
                          "note": m.group(5) or "", "ms": int(m.group(6))})
    return tests


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=("ref", "loup"), required=True)
    ap.add_argument("--suite", choices=sorted(SUITES), default="regress")
    ap.add_argument("--host", help="server host or socket directory (loup target)")
    ap.add_argument("--port", type=int, default=54319)
    ap.add_argument("--tests", nargs="*", help="run these tests instead of the schedule (test_setup is prepended)")
    args = ap.parse_args()

    for tool in ("pg_regress", "pg_isolation_regress", "isolationtester", "psql"):
        if not (REF / "bin" / tool).exists():
            sys.exit("run_regress: {} missing; run tools/build-reference.sh".format(REF / "bin" / tool))
    indir, schedule, driver = SUITES[args.suite]
    inputdir = UPSTREAM / indir
    outdir = HARNESS / "out" / "{}-{}".format(args.suite, args.target)
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)

    data = None
    host = args.host
    if args.target == "ref":
        data, sock = start_reference(args.port)
        host = str(sock)
    elif not host:
        sys.exit("run_regress: --host is required for --target loup")

    cmd = [str(REF / "bin" / driver), "--host", host, "--port", str(args.port),
           "--bindir", str(REF / "bin"), "--dlpath", str(REF / "lib"),
           "--inputdir", str(inputdir), "--outputdir", str(outdir), "--expecteddir", str(inputdir),
           "--max-connections", "20"]
    if args.tests and args.suite == "regress":
        cmd += ["test_setup"] + [t for t in args.tests if t != "test_setup"]
    elif args.tests:
        cmd += args.tests
    else:
        cmd += ["--schedule", str(inputdir / schedule)]
    started = time.time()
    env = dict(os.environ, PGTZ="America/Los_Angeles", PGDATESTYLE="Postgres, MDY")
    try:
        run = subprocess.run(cmd, cwd=outdir, capture_output=True, text=True, env=env)
    finally:
        if data is not None:
            stop_reference(data)
    (outdir / "pg_regress.stdout").write_text(run.stdout + run.stderr)

    tests = parse(run.stdout + run.stderr)
    bail = ""
    for line in (run.stdout + run.stderr).splitlines():
        if line.startswith("Bail out!"):
            bail = line[len("Bail out!"):].strip()
            break
    if bail and not tests:
        # pg_regress gave up before running anything: every scheduled test counts as failed.
        names = args.tests or [
            n for line in (inputdir / schedule).read_text().splitlines() if line.startswith("test:")
            for n in line.split()[1:]]
        tests = [{"name": n, "ok": False, "parallel": False, "note": "not run: pg_regress bailed out", "ms": 0}
                 for n in names]
    passed = sum(t["ok"] for t in tests)
    report = {"suite": args.suite, "target": args.target, "upstream": "PostgreSQL 19.0",
              "when": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
              "seconds": round(time.time() - started, 1), "pg_regress_exit": run.returncode,
              "bail_out": bail, "total": len(tests), "passed": passed, "failed": len(tests) - passed,
              "failing": [t["name"] for t in tests if not t["ok"]], "tests": tests}
    COMPAT.mkdir(exist_ok=True)
    stamp = dt.date.today().isoformat()
    for name in ("{}-{}-latest.json".format(args.suite, args.target), "{}-{}-{}.json".format(args.suite, args.target, stamp)):
        (COMPAT / name).write_text(json.dumps(report, indent=1) + "\n")
    print("{} on {}: {}/{} passed ({} failed) in {}s; diffs: {}".format(
        args.suite, args.target, passed, len(tests), len(tests) - passed, report["seconds"],
        (outdir / "regression.diffs").relative_to(ROOT) if (outdir / "regression.diffs").exists() else "none"))
    if bail:
        print("pg_regress bailed out: " + bail)
    sys.exit(0 if tests and passed == len(tests) else 1)


if __name__ == "__main__":
    main()
