"""Turn a unit test file (tests/unit/**/*_test.lpscr) into a native program: native_test_main.py <test> <out.loup>.

`loup test` runs a test file under the interpreter only. tools/native_test.sh builds the same test code with
`loup build --runtime libos` (the server's lane) through this rewrite:
- `@mode(host.scripted)` becomes `@mode(host.dual)`;
- the `debug.assert` import is replaced by local `expectEq(actual: string, expected: string, msg: string)` and
  `expect(ok: bool, msg: string)` that print each failure (`FAIL <msg> ...`) and count it, instead of stopping;
- a `main()` calls every `func test_*()` in file order and prints `native_test: <passed>/<total> checks, <n>
  failures`; the process exits with status 1 when a check failed.
Supported: test files whose assertions are those two forms (the generated differential tests are).
"""
import re
import sys

src, out = sys.argv[1], sys.argv[2]
s = open(src).read()
if "@mode(host.scripted)" not in s:
    sys.exit("native_test_main.py: %s: no @mode(host.scripted) line" % src)
s = s.replace("@mode(host.scripted)", "@mode(host.dual)", 1)
m = re.search(r"^from debug\.assert import \(([^)]*)\);\n", s, re.M)
if not m:
    sys.exit("native_test_main.py: %s: no `from debug.assert import (...)` line" % src)
names = [n.strip() for n in m.group(1).split(",") if n.strip()]
unsupported = [n for n in names if n not in ("expectEq", "expect")]
if unsupported:
    sys.exit("native_test_main.py: %s: unsupported assertions %s" % (src, ", ".join(unsupported)))
helpers = """# native_test: assertions that report and count instead of stopping.
let NATIVE_TEST_COUNTS: list[int] = [0, 0];

func nativeTestCount(ok: bool) {
    NATIVE_TEST_COUNTS[0] = NATIVE_TEST_COUNTS[0] + 1;
    if (not ok) { NATIVE_TEST_COUNTS[1] = NATIVE_TEST_COUNTS[1] + 1; }
}

func expectEq(actual: string, expected: string, msg: string) {
    nativeTestCount(actual == expected);
    if (actual != expected) { println("FAIL " + msg + " got " + actual); }
}

func expect(ok: bool, msg: string) {
    nativeTestCount(ok);
    if (not ok) { println("FAIL " + msg); }
}
"""
s = s[:m.start()] + helpers + s[m.end():]
tests = re.findall(r"^func (test_\w+)\(\)", s, re.M)
if not tests:
    sys.exit("native_test_main.py: %s: no test_* functions" % src)
main = "\nfunc main() {\n"
for t in tests:
    main += "    %s();\n" % t
main += ("    let total = NATIVE_TEST_COUNTS[0];\n"
         "    let failed = NATIVE_TEST_COUNTS[1];\n"
         "    println(\"native_test: \" + (total - failed).to_string() + \"/\" + total.to_string() + \" checks, \"\n"
         "        + failed.to_string() + \" failures\");\n"
         "    if (failed > 0) { exit(1); }\n"
         "}\n")
open(out, "w").write(s + main)
