"""Bison's own outputs for gram.y: the yy* tables of the generated parser (gram.c) and the automaton
of its XML report (--xml), and the logical action table each describes.

The logical table of a state is a dict {terminal symbol number: action} plus a default action, with
actions ("s", state), ("r", bison rule number), ("e",) for an explicit (%nonassoc) error, and
("acc",). `needs_lookahead` says whether yyparse reads a lookahead token in the state (yypact is not
YYPACT_NINF); a state without one performs its default reduction without reading.
"""
import os
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def third_party_dir():
    """third_party/ of this checkout; in a git worktree (where it is absent) that of the main checkout."""
    here = os.path.join(ROOT, "third_party")
    if os.path.isdir(os.path.join(here, "postgresql-19.0")):
        return here
    dotgit = os.path.join(ROOT, ".git")
    if os.path.isfile(dotgit):
        # A worktree: .git holds "gitdir: <main>/.git/worktrees/<name>".
        with open(dotgit, encoding="utf-8") as f:
            gitdir = f.read().split(":", 1)[1].strip()
        main = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(os.path.join(ROOT, gitdir)))))
        cand = os.path.join(main, "third_party")
        if os.path.isdir(os.path.join(cand, "postgresql-19.0")):
            return cand
    raise SystemExit("third_party/postgresql-19.0 not found (run tools/fetch-upstream.sh)")


BISON_ROOT = os.path.join(third_party_dir(), "buildtools", "root", "usr")


def run_bison(gram_y, outdir):
    """Run the vendored bison 3.8.2 on gram_y: writes gram.c, gram.h and gram.xml into outdir."""
    env = dict(os.environ)
    env["BISON_PKGDATADIR"] = os.path.join(BISON_ROOT, "share", "bison")
    env["M4"] = os.path.join(BISON_ROOT, "bin", "m4")
    cmd = [os.path.join(BISON_ROOT, "bin", "bison"), "-Wno-deprecated", "-d",
           "--xml=" + os.path.join(outdir, "gram.xml"), "-o", os.path.join(outdir, "gram.c"), gram_y]
    subprocess.run(cmd, check=True, env=env)
    return os.path.join(outdir, "gram.c"), os.path.join(outdir, "gram.xml")


def bison_version():
    out = subprocess.run([os.path.join(BISON_ROOT, "bin", "bison"), "--version"], check=True,
                         capture_output=True, text=True).stdout
    return out.splitlines()[0]


class CTables:
    """The yy* arrays and YY* constants of a bison 3.8 yacc.c parser."""

    ARRAYS = ("yytranslate", "yyrline", "yypact", "yydefact", "yypgoto", "yydefgoto", "yytable", "yycheck",
              "yystos", "yyr1", "yyr2")
    DEFINES = ("YYFINAL", "YYLAST", "YYNTOKENS", "YYNNTS", "YYNRULES", "YYNSTATES", "YYMAXUTOK",
               "YYPACT_NINF", "YYTABLE_NINF")

    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.version = re.search(r"A Bison parser, made by GNU Bison ([\d.]*\d)", text).group(1)
        self.d = {}
        for name in self.DEFINES:
            m = re.search(r"#define %s\s+\(?(-?\d+)\)?" % name, text)
            self.d[name] = int(m.group(1))
        self.a = {}
        for name in self.ARRAYS:
            m = re.search(r"static const \w+ %s\[\] =\s*\{(.*?)\};" % name, text, re.S)
            self.a[name] = [int(x) for x in m.group(1).replace("\n", " ").split(",") if x.strip()]
        m = re.search(r"static const char \*const yytname\[\] =\s*\{(.*?)\};", text, re.S)
        self.yytname = [_c_string(s) for s in re.findall(r'"((?:\\.|[^"\\])*)"', m.group(1))]

    def __getattr__(self, name):
        if name.startswith("yy"):
            return self.a[name]
        return self.d[name]

    def logical(self, state):
        """The logical action row of `state` (as yyparse executes it) for every terminal symbol."""
        ntok = self.d["YYNTOKENS"]
        defact = self.a["yydefact"][state]
        default = ("r", defact - 1) if defact else ("e",)
        if state == self.d["YYFINAL"]:
            default = ("acc",)
        base = self.a["yypact"][state]
        if base == self.d["YYPACT_NINF"]:
            return {}, default, False
        row = {}
        last = self.d["YYLAST"]
        for t in range(ntok):
            i = base + t
            if 0 <= i <= last and self.a["yycheck"][i] == t:
                v = self.a["yytable"][i]
                if v > 0:
                    row[t] = ("s", v)
                elif v == self.d["YYTABLE_NINF"]:
                    row[t] = ("e",)
                else:
                    row[t] = ("r", -v - 1)
        return row, default, True

    def goto(self, state, nonterminal):
        nt = nonterminal - self.d["YYNTOKENS"]
        i = self.a["yypgoto"][nt] + state
        if 0 <= i <= self.d["YYLAST"] and self.a["yycheck"][i] == state:
            return self.a["yytable"][i]
        return self.a["yydefgoto"][nt]


def _c_string(s):
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), s)


class XmlReport:
    """The grammar and automaton of bison's --xml report."""

    def __init__(self, path):
        root = ET.parse(path).getroot()
        g = root.find("grammar")
        self.terminals = {}     # name -> (symbol number, token code, prec, assoc)
        self.symbol_names = {}  # number -> name
        for t in g.find("terminals"):
            num = int(t.get("symbol-number"))
            self.terminals[t.get("name")] = (num, int(t.get("token-number")), int(t.get("prec") or 0), t.get("assoc"))
            self.symbol_names[num] = t.get("name")
        self.nonterminals = {}
        for t in g.find("nonterminals"):
            num = int(t.get("symbol-number"))
            self.nonterminals[t.get("name")] = num
            self.symbol_names[num] = t.get("name")
        self.number = {n: k for k, n in self.symbol_names.items()}
        self.rules = []         # (lhs name, [rhs names], usefulness)
        for r in g.find("rules"):
            rhs = [s.text for s in r.find("rhs") if s.tag == "symbol"]
            self.rules.append((r.find("lhs").text, rhs))
            assert int(r.get("number")) == len(self.rules) - 1
        self.states = []
        for s in root.find("automaton"):
            st = {"kernel": [], "lookaheads": {}, "shifts": {}, "gotos": {}, "errors": set(), "reductions": {},
                  "default": None, "solved": []}
            for item in s.find("itemset"):
                st["kernel"].append((int(item.get("rule-number")), int(item.get("dot"))))
                la = item.find("lookaheads")
                if la is not None:
                    st["lookaheads"][(int(item.get("rule-number")), int(item.get("dot")))] = {x.text for x in la}
            acts = s.find("actions")
            for tr in acts.find("transitions"):
                (st["shifts"] if tr.get("type") == "shift" else st["gotos"])[tr.get("symbol")] = int(tr.get("state"))
            for e in acts.find("errors"):
                st["errors"].add(e.get("symbol"))
            for red in acts.find("reductions"):
                assert red.get("enabled") == "true", "disabled reduction (unresolved conflict)"
                rule = red.get("rule")
                act = ("acc",) if rule == "accept" else ("r", int(rule))
                if red.get("symbol") == "$default":
                    st["default"] = act
                else:
                    st["reductions"][red.get("symbol")] = act
            for res in s.find("solved-conflicts"):
                st["solved"].append((int(res.get("rule")), res.get("symbol"), res.get("type")))
            assert int(s.get("number")) == len(self.states)
            self.states.append(st)

    def logical(self, k):
        st = self.states[k]
        row = {}
        for name, to in st["shifts"].items():
            row[self.number[name]] = ("s", to)
        for name in st["errors"]:
            row[self.number[name]] = ("e",)
        for name, act in st["reductions"].items():
            row[self.number[name]] = act
        default = st["default"] or ("e",)
        needs = bool(row)
        return row, default, needs


def normalize(row, default, ntokens):
    """Expand a row to every terminal: what yyparse does on each lookahead symbol."""
    full = []
    for t in range(ntokens):
        a = row.get(t, default)
        if a == ("e",):
            a = ("e",)
        full.append(a)
    return full
