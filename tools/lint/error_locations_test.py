#!/usr/bin/env python3
"""Tests of tools/lint/error_locations.py on a small fixture tree (an upstream C file or three, a Loup module).

    python3 -I tools/lint/error_locations_test.py
"""
import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import error_locations as el  # noqa: E402

FOO_C = """\
#include "postgres.h"

static void
helper(int a)
{
	if (a)
		ereport(ERROR,                         /* REPORT1 */
				(errcode(ERRCODE_X),
				 errmsg("bad %d", a)));           /* ERRMSG1 */
	elog(ERROR, "other");                       /* REPORT2 */

	a = 0;                                      /* PLAIN */
}

#define CHECKIT(x) \\
	do { if (!(x)) elog(ERROR, "check failed"); } while (0)

#define DEFINE_READER(fname) \\
static int fname(void) \\
{ \\
	elog(ERROR, "reader"); \\
	return 0; \\
}

DEFINE_READER(readOne)                          /* MACROFN */

void
other(void)
{
	CHECKIT(1);                                 /* MACROUSE */
	errsave(escontext,                          /* SOFT */
			(errcode(ERRCODE_X), errmsg("soft")));
}
"""

MATCH_C = """\
/* included by like.c with MatchText #defined to SB_MatchText and UTF8_MatchText */
static int
MatchText(const char *t)
{
	ereport(ERROR, (errmsg("LIKE pattern must not end with escape character")));   /* ALIASED */
	return 0;
}
"""

LIKE_C = """\
#define MatchText	SB_MatchText
#include "match.c"
#undef MatchText
#define MatchText	UTF8_MatchText
#include "match.c"
"""

LOUP = """\
@mode(host.dual)

const FILE: string = "foo.c";

func fooError(message: string, line: int, routine: string): PgError {
    return PgError(makeError("XX000", message, "foo.c", line, routine));
}

func otherError(message: string, line: int): PgError {
    return fooError(message, line + 1, "other");
}

func sites(): void {
    a(makeError("XX000", "bad", "foo.c", {REPORT1}, "helper"));       # ok
    b(makeError("XX000", "bad", "foo.c", {ERRMSG1}, "helper"));       # errmsg line: fix to REPORT1
    c(fooError("other", {REPORT2}, "helper"));                       # through a helper: ok
    d(fooError("other", {REPORT2}, "other"));                        # wrong routine
    e(otherError("x", {MACROUSE_MINUS_1}));                          # helper of a helper, + 1: ok
    f(ErrorData(severity = "ERROR", sqlstate = "X", message = "m", file = "foo.c",
        line = {PLAIN}, routine = "helper"));                       # not a report
    g(makeError("XX000", "c", FILE, {MACROUSE}, "other"));            # a reporting macro's use: ok
    h(makeError("XX000", "r", "foo.c", {MACROFN}, "readOne"));        # a macro-defined function: ok
    i(makeError("XX000", "l", "match.c", {ALIASED}, "SB_MatchText"));  # renamed by #define: ok
    j(makeError("XX000", "z", "foo.c", 0, "helper"));                # line 0: not a finding
    k(makeError("XX000", "n", "nosuch.c", 3, "r"));                  # no such upstream file
    l(makeError("XX000", "s", "foo.c", {SOFT}, "other"));             # errsave: ok
}
"""


def line_of(text, marker):
    for i, line in enumerate(text.split("\n"), 1):
        if marker in line:
            return i
    raise AssertionError(marker)


class Fixture:
    def __init__(self):
        scratch = os.environ.get("LOUP_PG_SCRATCH", "/mnt/data/myron/scratch/loup-postgresql")
        base = os.path.join(scratch, "tmp") if os.path.isdir(scratch) else None
        self.dir = tempfile.mkdtemp(prefix="error_locations_test.", dir=base)
        self.upstream = os.path.join(self.dir, "upstream")
        self.source = os.path.join(self.dir, "source")
        adt = os.path.join(self.upstream, "src", "backend", "x")
        os.makedirs(adt)
        os.makedirs(self.source)
        for name, text in (("foo.c", FOO_C), ("match.c", MATCH_C), ("like.c", LIKE_C)):
            with open(os.path.join(adt, name), "w") as f:
                f.write(text)
        n = {m: line_of(FOO_C, "/* %s */" % m) for m in
             ("REPORT1", "ERRMSG1", "REPORT2", "PLAIN", "MACROFN", "MACROUSE", "SOFT")}
        n["MACROUSE_MINUS_1"] = n["MACROUSE"] - 1
        n["ALIASED"] = line_of(MATCH_C, "/* ALIASED */")
        self.lines = n
        self.loup_path = os.path.join(self.source, "m.loup")
        with open(self.loup_path, "w") as f:
            f.write(re.sub(r"\{([A-Z0-9_]+)\}", lambda m: str(n[m.group(1)]), LOUP))

    def run(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = el.main(["--source", self.source, "--upstream", self.upstream] + list(args))
        return rc, out.getvalue()

    def close(self):
        shutil.rmtree(self.dir)


class ErrorLocationsTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.an = el.run(self.fx.source, self.fx.upstream)
        self.by_call = {}
        for s in self.an.sites:
            text = self.an.modules[s.module.rel].text.split("\n")[s.tok.line - 1].strip()
            # each call of `sites` is one line named by its callee, except f's, whose line is on its second line
            self.by_call["f" if text.startswith("line =") else text[0]] = s

    def tearDown(self):
        self.fx.close()

    def site(self, call):
        self.assertIn(call, self.by_call, "no site found for call %s()" % call)
        return self.by_call[call]

    def test_sites_found(self):
        # every call of `sites` is a site; the helpers' own bodies (a computed line) are not
        self.assertEqual(len(self.an.sites), 12)
        self.assertEqual(sorted(self.by_call), list("abcdefghijkl"))

    def test_correct_sites_pass(self):
        for call in "aceghil":
            self.assertIsNone(self.site(call).problem, call)

    def test_errmsg_line_gets_a_fix(self):
        s = self.site("b")
        self.assertIn("inside the report that starts on line %d" % self.fx.lines["REPORT1"], s.problem)
        self.assertEqual(s.suggest, self.fx.lines["REPORT1"])

    def test_wrong_routine(self):
        s = self.site("d")
        self.assertIn("is in helper, not other", s.problem)
        self.assertIsNone(s.suggest)

    def test_not_a_report_named_args(self):
        s = self.site("f")
        self.assertEqual(s.line, self.fx.lines["PLAIN"])
        self.assertIn("does not start ereport", s.problem)

    def test_helper_of_helper_offset(self):
        s = self.site("e")
        self.assertEqual(s.line, self.fx.lines["MACROUSE"])
        self.assertEqual(s.routine, "other")
        self.assertEqual(s.file, "foo.c")

    def test_line0_and_missing_file(self):
        self.assertTrue(self.site("j").line0)
        self.assertIsNone(self.site("j").problem)
        self.assertIn("no upstream file nosuch.c", self.site("k").problem)

    def test_listing_exit_status(self):
        rc, out = self.fx.run()
        self.assertEqual(rc, 1)
        self.assertEqual(len(out.strip().split("\n")), 4, out)
        rc, out = self.fx.run("--line0")
        self.assertEqual(rc, 0)
        self.assertIn("foo.c:0 helper", out)

    def test_check_against_baseline(self):
        baseline = os.path.join(self.fx.dir, "baseline")
        rc, _ = self.fx.run("--baseline", baseline, "--check")
        self.assertEqual(rc, 1, "no baseline: every finding is new")
        rc, _ = self.fx.run("--baseline", baseline, "--write-baseline")
        self.assertEqual(rc, 0)
        rc, out = self.fx.run("--baseline", baseline, "--check")
        self.assertEqual((rc, out), (0, ""))
        # fixing a finding makes its baseline entry stale: --check says so
        rc, out = self.fx.run("--fix")
        self.assertEqual(rc, 0)
        self.assertIn("fixed 1 site", out)
        rc, out = self.fx.run("--baseline", baseline, "--check")
        self.assertEqual(rc, 1)
        self.assertIn("fixed, remove from baseline: ", out)
        self.assertIn("foo.c:%d helper" % self.fx.lines["ERRMSG1"], out)

    def test_fix_rewrites_only_safe_sites(self):
        self.fx.run("--fix")
        with open(self.fx.loup_path) as f:
            text = f.read()
        self.assertIn('"foo.c", %d, "helper"));       # errmsg line' % self.fx.lines["REPORT1"], text)
        self.assertIn('fooError("other", %d, "other"));' % self.fx.lines["REPORT2"], text)


if __name__ == "__main__":
    unittest.main()
