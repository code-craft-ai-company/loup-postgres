#!/usr/bin/env python3
"""Turn a native check program into a leak-check program: its `main` becomes `leakcheckOnce` and a new `main`
runs it <passes> times, printing the resident set size after each pass:

    leakcheck pass <k> rss <KB>

Used by tools/leakcheck.sh for the existing checkers (tests/native/numeric, tools/datetime/check, the native
float tests) and its own programs (tests/native/leakcheck/). Usage: wrap.py <main.loup in> <main.loup out> <passes>
"""
import re
import sys

WRAPPER = '''

# ---------------------------------------------------------------- tools/leakcheck/wrap.py
func leakcheckRssKb(): int {
    let text = runtime.fs().readText("/proc/self/status");
    for (line in text.split("\\n")) {
        if (line.startsWith("VmRSS:")) {
            var digits = "";
            for (c in line.scalars()) {
                let v = c.toInt();
                if (v >= 48 and v <= 57) { digits = digits + c.to_string(); }
            }
            return digits.toInt();
        }
    }
    return -1;
}

func main(): void {
    let passes = @PASSES@;
    var p = 1;
    while (p <= passes) {
        leakcheckOnce();
        println("leakcheck pass " + p.to_string() + " rss " + leakcheckRssKb().to_string());
        p = p + 1;
    }
}
'''


def main():
    src = open(sys.argv[1], encoding="utf-8").read()
    new, n = re.subn(r"^func main\(\)(\s*:\s*void)?\s*\{", "func leakcheckOnce(): void {", src, count=1, flags=re.M)
    if n != 1:
        sys.exit("wrap.py: no `func main()` in " + sys.argv[1])
    if "@mode(host.native)" not in new and "@mode(host.dual)" not in new:
        sys.exit("wrap.py: not a host.native or host.dual program: " + sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(new + WRAPPER.replace("@PASSES@", str(int(sys.argv[3]))))


if __name__ == "__main__":
    main()
