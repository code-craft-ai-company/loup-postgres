#!/usr/bin/env python3
"""Check the upstream source locations (LOCATION: routine, file.c:line) that error sites in source/ claim.

Upstream's ErrorResponse carries the file, line and function of the `ereport(` / `elog(` / `ereturn(` /
`errsave(` call: its __LINE__ is the line where that call STARTS, not the line of `errmsg(`. Every error site in
source/ that names an upstream file and a literal line must therefore point at a line of that file (in
third_party/postgresql-19.0) where one of those calls starts, inside the routine it names.

Sites recognised (Loup tokens, so formatting does not matter):
  * three consecutive positional arguments  "file.c", <int>, "routine"   (makeError, notice, planError, ...)
    (the file may also be a module const such as `const FILE: string = "parse_expr.c"`)
  * named arguments  file = "file.c", line = <int>, routine = "routine"   (ErrorData(...))
  * calls to helpers that fix the file and take the line (and usually the routine) as parameters, e.g.
    `func heapError(sqlstate, message, line: int, routine: string)` passing `"heap.c", line, routine` on;
    found to a fixpoint, so helpers of helpers count too. `line + 4` in a helper body is honoured.
A use of a function-like macro whose body reports, a function defined by such a macro (readfuncs.c's
READ_SCALAR_ARRAY(readIntCols, ...)) and a routine renamed by a sibling file's #define (like.c's
`#define MatchText SB_MatchText`) are accepted as upstream's __LINE__ / __func__ make them.
A literal line 0 marks a report with no upstream counterpart (a Loup "not supported yet", an internal check):
no LOCATION line is sent for it. Those are not findings; --line0 lists them, --areas counts them.

Usage:
    python3 -I tools/lint/error_locations.py [PATH...]        list findings (exit 1 if any); PATHs filter them
    python3 -I tools/lint/error_locations.py --storage         only the storage files (STORAGE_FILES)
    python3 -I tools/lint/error_locations.py --line0 [PATH...] list the line-0 sites
    python3 -I tools/lint/error_locations.py --areas           findings and line-0 sites counted per area
    python3 -I tools/lint/error_locations.py --check           exit 1 on findings not in the baseline (and on
                                                               baseline entries that no longer occur)
    python3 -I tools/lint/error_locations.py --write-baseline  record the current findings as the baseline
    python3 -I tools/lint/error_locations.py --fix [PATH...]   rewrite lines that sit inside an ereport whose
                                                               start is known (errmsg-line mistakes)
Options: --upstream DIR (default third_party/postgresql-19.0, or the main checkout's from a worktree),
         --source DIR (default source/).
"""
import argparse
import collections
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASELINE = os.path.join(ROOT, "tools", "lint", "error_locations.baseline")

FILE_RE = re.compile(r"^[A-Za-z0-9_]+\.[chyl]$")
REPORT_RE = re.compile(r"\b(ereport|elog|ereturn|errsave)\s*\(")


# ---------------------------------------------------------------------------------------------- upstream side

def default_upstream():
    here = os.path.join(ROOT, "third_party", "postgresql-19.0")
    if os.path.isdir(os.path.join(here, "src")):
        return here
    dotgit = os.path.join(ROOT, ".git")
    if os.path.isfile(dotgit):
        # A worktree: .git holds "gitdir: <main>/.git/worktrees/<name>".
        with open(dotgit, encoding="utf-8") as f:
            gitdir = f.read().split(":", 1)[1].strip()
        main = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(os.path.join(ROOT, gitdir)))))
        cand = os.path.join(main, "third_party", "postgresql-19.0")
        if os.path.isdir(os.path.join(cand, "src")):
            return cand
    raise SystemExit("error_locations: third_party/postgresql-19.0 not found (run tools/fetch-upstream.sh)")


class CFile:
    """One upstream C/yacc/lex file: its lines, the report-call starts and the function spans."""

    def __init__(self, path):
        self.path = path
        with open(path, encoding="utf-8", errors="replace") as f:
            self.lines = f.read().split("\n")
        self.funcs = []  # (name, first body line, last body line), 1-based
        open_name = None
        start = 0
        for i, text in enumerate(self.lines, 1):
            if text.startswith("{") and open_name is None:
                name = self._name_before(i)
                if name:
                    open_name, start = name, i
            elif text.startswith("}") and open_name is not None:
                self.funcs.append((open_name, start, i))
                open_name = None
        # Function-like macros whose body makes a report: a use of one inside a routine reports at the line of
        # the use (__LINE__ expands there), e.g. readfuncs.c's READ_SCALAR_ARRAY(readIntCols, ...).
        # A module of contrib/ has such macros in its headers, too (intarray's CHECKARRVALID).
        self.report_macros = set()
        object_macros = set()
        lines = list(self.lines)
        if "/contrib/" in self.path:
            for h in sorted(glob.glob(os.path.join(os.path.dirname(self.path), "*.h"))):
                with open(h, encoding="utf-8", errors="replace") as f:
                    lines += [""] + f.read().split("\n")
        i = 0
        while i < len(lines):
            m = re.match(r"^#\s*define\s+([A-Za-z_][A-Za-z0-9_]*)(\(|\s)", lines[i])
            if m:
                body = lines[i]
                while body.endswith("\\") and i + 1 < len(lines):
                    i += 1
                    body += lines[i]
                if REPORT_RE.search(body):
                    if m.group(2) == "(":
                        self.report_macros.add(m.group(1))
                    else:
                        object_macros.add(m.group(1))
            i += 1
        # object-like ones too (formatting.c's INVALID_FOR_INTERVAL): a use is the bare name
        uses = [r"\b%s\s*\(" % re.escape(n) for n in sorted(self.report_macros)] + \
            [r"\b%s\b" % re.escape(n) for n in sorted(object_macros)]
        self.macro_use_re = re.compile("|".join(uses)) if uses else None

    def _name_before(self, brace_line):
        for j in range(brace_line - 1, max(0, brace_line - 60), -1):
            text = self.lines[j - 1]
            if text.startswith("}") or text.startswith("#"):
                return None
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*\(", text)
            if m:
                return m.group(1)
            if text.rstrip().endswith(";") and not text.startswith(("\t", " ")):
                return None
        return None

    def routine_at(self, line):
        for name, a, b in self.funcs:
            if a <= line <= b:
                return name
        base = os.path.basename(self.path)
        if base.endswith(".y"):
            return "*yyparse"
        if base.endswith(".l"):
            return "*yylex"
        return None

    def span_of(self, routine):
        for name, a, b in self.funcs:
            if name == routine:
                return a, b
        return None

    def starts_report(self, line):
        if not 1 <= line <= len(self.lines):
            return False
        text = self.lines[line - 1]
        if REPORT_RE.search(text):
            return True
        return self.macro_use_re is not None and not text.lstrip().startswith("#") \
            and self.macro_use_re.search(text) is not None

    def macro_function_at(self, line):
        """`NAME(routine, ...)` at column 0 on `line`: a function defined by a macro that reports, or None."""
        if not 1 <= line <= len(self.lines):
            return None
        m = re.match(r"^([A-Z_][A-Z0-9_]*)\(\s*([A-Za-z_][A-Za-z0-9_]*)", self.lines[line - 1])
        if m and m.group(1) in self.report_macros:
            return m.group(2)
        return None

    def report_spanning(self, line):
        """The start line of the ereport/elog/... call whose argument list covers `line`, or None."""
        for start in range(line, max(0, line - 40), -1):
            text = self.lines[start - 1]
            m = REPORT_RE.search(text)
            if not m:
                continue
            depth = 0
            j = start
            col = m.end() - 1
            while j <= len(self.lines):
                seg = self.lines[j - 1][col:] if j == start else self.lines[j - 1]
                for ch in seg:
                    if ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                        if depth == 0:
                            return start if start <= line <= j else None
                j += 1
            return None
        return None


def routine_matches(found, wanted, aliases=()):
    if found is None:
        return False
    if found.startswith("*"):
        return wanted.endswith(found[1:])
    return found == wanted or wanted in aliases


class Upstream:
    def __init__(self, root):
        self.root = root
        self.index = {}
        for top in ("src", "contrib"):
            for d, dirs, files in os.walk(os.path.join(root, top)):
                dirs.sort()
                for f in sorted(files):
                    if FILE_RE.match(f):
                        self.index.setdefault(f, []).append(os.path.join(d, f))
        self.cache = {}
        self.alias_cache = {}

    def aliases(self, cf, name):
        """Names `name` is #defined to by the files that #include cf (like.c: `#define MatchText SB_MatchText`)."""
        key = (os.path.dirname(cf.path), name)
        if key not in self.alias_cache:
            out = set()
            pat = re.compile(r"^#\s*define\s+%s\s+([A-Za-z_][A-Za-z0-9_]*)\s*$" % re.escape(name), re.M)
            d = os.path.dirname(cf.path)
            for f in sorted(os.listdir(d)):
                if f.endswith(".c") and f != os.path.basename(cf.path):
                    with open(os.path.join(d, f), encoding="utf-8", errors="replace") as fh:
                        text = fh.read()
                    if os.path.basename(cf.path) in text:
                        out.update(pat.findall(text))
            self.alias_cache[key] = out
        return self.alias_cache[key]

    def in_routine(self, cf, line, routine):
        """Whether `line` of cf lies in `routine` (directly, via a renaming #define, or macro-defined)."""
        if routine is None:
            return True
        if cf.macro_function_at(line) == routine:
            return True
        found = cf.routine_at(line)
        return found is not None and routine_matches(found, routine,
                                                     () if found.startswith("*") else self.aliases(cf, found))

    def files(self, base):
        out = []
        for p in self.index.get(base, []):
            if p not in self.cache:
                self.cache[p] = CFile(p)
            out.append(self.cache[p])
        return out


# ------------------------------------------------------------------------------------------------ Loup side

TOKEN_RE = re.compile(r"""
    (?P<ws>[ \t\r\n]+)
  | (?P<comment>\#[^\n]*)
  | (?P<string>"(?:[^"\\\n]|\\.)*")
  | (?P<number>\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)
  | (?P<ident>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>==|!=|<=|>=|=>|->|\+=|-=|::|&&|\|\||.)
""", re.VERBOSE | re.DOTALL)


class Tok:
    __slots__ = ("kind", "text", "line", "pos")

    def __init__(self, kind, text, line, pos):
        self.kind, self.text, self.line, self.pos = kind, text, line, pos

    def __repr__(self):
        return "%s:%r@%d" % (self.kind, self.text, self.line)


def tokenize(text):
    toks = []
    line = 1
    for m in TOKEN_RE.finditer(text):
        kind = m.lastgroup
        s = m.group()
        if kind not in ("ws", "comment"):
            toks.append(Tok(kind, s, line, m.start()))
        line += s.count("\n")
    return toks


def string_value(tok):
    return tok.text[1:-1] if tok.kind == "string" else None


class Call:
    """A call `name(args)`: args as token lists split at top-level commas."""

    def __init__(self, name, name_tok, args, enclosing):
        self.name, self.name_tok, self.args, self.enclosing = name, name_tok, args, enclosing

    def named(self):
        out = {}
        for a in self.args:
            if len(a) >= 3 and a[0].kind == "ident" and a[1].text == "=":
                out[a[0].text] = a[2:]
        return out


class Func:
    def __init__(self, name, params, body_start, body_end):
        self.name, self.params, self.body_start, self.body_end = name, params, body_start, body_end


class Module:
    def __init__(self, path, rel):
        self.path = path
        self.rel = rel
        with open(path, encoding="utf-8") as f:
            self.text = f.read()
        self.toks = tokenize(self.text)
        self.consts = {}    # module const NAME -> "x.c"
        self.imports = {}   # local name -> (module dotted path, original name)
        self.funcs = []
        self.calls = []
        self._scan()

    def _match(self, i):
        """Index of the token closing the bracket at toks[i]."""
        pairs = {"(": ")", "[": "]", "{": "}"}
        opener = self.toks[i].text
        closer = pairs[opener]
        depth = 0
        for j in range(i, len(self.toks)):
            t = self.toks[j].text
            if self.toks[j].kind != "op":
                continue
            if t in pairs:
                depth += 1
            elif t in (")", "]", "}"):
                depth -= 1
                if depth == 0:
                    return j
        return len(self.toks) - 1

    def _split(self, a, b):
        """Split toks[a:b] at top-level commas."""
        out, cur, depth = [], [], 0
        for t in self.toks[a:b]:
            if t.kind == "op" and t.text in "([{":
                depth += 1
            elif t.kind == "op" and t.text in ")]}":
                depth -= 1
            if depth == 0 and t.kind == "op" and t.text == ",":
                out.append(cur)
                cur = []
            else:
                cur.append(t)
        if cur:
            out.append(cur)
        return out

    def _scan(self):
        toks = self.toks
        n = len(toks)
        i = 0
        while i < n:
            t = toks[i]
            if t.kind == "ident" and t.text == "from" and i + 1 < n and (i == 0 or toks[i - 1].text == ";"):
                j = i + 1
                mod = []
                while j < n and toks[j].text != "import":
                    mod.append(toks[j].text)
                    j += 1
                if j + 1 < n and toks[j + 1].text == "(":
                    e = self._match(j + 1)
                    for part in self._split(j + 2, e):
                        names = [p.text for p in part if p.kind == "ident"]
                        if len(names) == 3 and names[1] == "as":
                            self.imports[names[2]] = ("".join(mod), names[0])
                        elif names:
                            self.imports[names[0]] = ("".join(mod), names[0])
                    i = e
            elif (t.kind == "ident" and t.text == "const" and i + 5 < n and toks[i + 1].kind == "ident"
                  and toks[i + 2].text == ":" and toks[i + 4].text == "=" and toks[i + 5].kind == "string"):
                v = string_value(toks[i + 5])
                if FILE_RE.match(v):
                    self.consts[toks[i + 1].text] = v
            elif t.kind == "ident" and t.text == "func" and i + 2 < n and toks[i + 1].kind == "ident" \
                    and toks[i + 2].text == "(":
                e = self._match(i + 2)
                params = []
                for part in self._split(i + 3, e):
                    for k in range(len(part) - 1):
                        if part[k].kind == "ident" and part[k + 1].text == ":":
                            params.append(part[k].text)
                            break
                    else:
                        params.append(None)
                j = e + 1
                while j < n and toks[j].text not in ("{", ";"):
                    j += 1
                if j < n and toks[j].text == "{":
                    self.funcs.append(Func(toks[i + 1].text, params, j, self._match(j)))
                i = e
            i += 1
        # Calls (anywhere, including nested ones).
        for i in range(n - 1):
            t = toks[i]
            if t.kind == "ident" and toks[i + 1].text == "(" and (i == 0 or toks[i - 1].text != "func"):
                e = self._match(i + 1)
                args = self._split(i + 2, e)
                self.calls.append(Call(t.text, t, args, self.func_at(i)))

    def func_at(self, idx):
        best = None
        for f in self.funcs:
            if f.body_start < idx < f.body_end and (best is None or f.body_start > best.body_start):
                best = f
        return best

    def file_value(self, arg):
        if len(arg) == 1:
            if arg[0].kind == "string":
                v = string_value(arg[0])
                return v if FILE_RE.match(v) else None
            if arg[0].kind == "ident":
                return self.consts.get(arg[0].text)
        return None


def int_literal(arg):
    """(value, token) when the argument is an integer literal, else None."""
    if len(arg) == 1 and arg[0].kind == "number" and arg[0].text.replace("_", "").isdigit():
        return int(arg[0].text.replace("_", "")), arg[0]
    return None


def param_ref(arg, func):
    """(param index, offset) when the argument is `p`, `p + k` or `p - k` for a parameter p of func."""
    if func is None or not arg or arg[0].kind != "ident" or arg[0].text not in func.params:
        return None
    idx = func.params.index(arg[0].text)
    if len(arg) == 1:
        return idx, 0
    if len(arg) == 3 and arg[1].text in "+-" and int_literal([arg[2]]):
        k = int_literal([arg[2]])[0]
        return idx, k if arg[1].text == "+" else -k
    return None


class Helper:
    """A function that reports at a fixed upstream file, taking the line (and maybe the routine) as parameters."""

    def __init__(self, module, func, file, line_idx, offset, routine):
        self.module, self.func, self.file, self.line_idx, self.offset = module, func, file, line_idx, offset
        self.routine = routine  # ("lit", "name") | ("param", idx) | None

    def key(self):
        return (self.module.rel, self.func.name)


class Site:
    def __init__(self, module, tok, file, line, routine):
        self.module, self.tok, self.file, self.line, self.routine = module, tok, file, line, routine
        self.problem = None
        self.suggest = None   # the start of the report this line sits in: safe for --fix
        self.hint = None      # the only report in the named routine: shown, never applied
        self.line0 = False    # line 0: no upstream counterpart claimed

    def where(self):
        return "%s:%d" % (self.module.rel, self.tok.line)

    def key(self):
        return "%s: %s:%d %s" % (self.module.rel, self.file, self.line, self.routine or "?")


class Analysis:
    def __init__(self, source_dir):
        self.modules = {}
        self.by_dotted = {}
        for d, dirs, files in os.walk(source_dir):
            dirs.sort()
            for f in sorted(files):
                if f.endswith(".loup"):
                    p = os.path.join(d, f)
                    rel = os.path.relpath(p, ROOT) if p.startswith(ROOT) else p
                    m = Module(p, rel)
                    self.modules[rel] = m
                    dotted = os.path.relpath(p, source_dir)[:-5].replace(os.sep, ".")
                    self.by_dotted[dotted] = m
        self.helpers = {}
        self.sites = []
        self.unchecked = 0
        self._find_helpers()
        self._find_sites()

    def _resolve(self, module, name):
        """The helper a call of `name` in module means, if any."""
        h = self.helpers.get((module.rel, name))
        if h:
            return h
        if name in module.imports:
            dotted, orig = module.imports[name]
            target = self.by_dotted.get(dotted)
            if target:
                return self.helpers.get((target.rel, orig))
            return None
        return None

    def _triples(self, module, call):
        """(file, line arg, routine arg, file arg) for each file/line/routine group in the call's arguments."""
        out = []
        args = call.args
        for k in range(len(args) - 1):
            f = module.file_value(args[k])
            if f is None or (len(args[k]) >= 2):
                continue
            # positional: file, line, routine (routine optional at the end)
            if k >= 1 and len(args[k - 1]) >= 2 and args[k - 1][1].text == "=":
                pass
            rarg = args[k + 2] if k + 2 < len(args) else None
            if rarg is not None and len(rarg) >= 2 and rarg[0].kind == "ident" and rarg[1].text == "=":
                rarg = None
            larg = args[k + 1]
            if len(larg) >= 2 and larg[0].kind == "ident" and larg[1].text == "=":
                continue
            out.append((f, larg, rarg))
        named = call.named()
        if "file" in named:
            f = module.file_value(named["file"])
            if f is not None and "line" in named:
                out.append((f, named["line"], named.get("routine")))
        return out

    def _routine_of(self, rarg, func):
        if rarg is None:
            return None
        if len(rarg) == 1 and rarg[0].kind == "string":
            return ("lit", string_value(rarg[0]))
        pr = param_ref(rarg, func)
        if pr and pr[1] == 0:
            return ("param", pr[0])
        return None

    def _find_helpers(self):
        changed = True
        while changed:
            changed = False
            for m in self.modules.values():
                for c in m.calls:
                    fn = c.enclosing
                    if fn is None or (m.rel, fn.name) in self.helpers:
                        continue
                    found = None
                    for f, larg, rarg in self._triples(m, c):
                        pr = param_ref(larg, fn)
                        if pr:
                            found = Helper(m, fn, f, pr[0], pr[1], self._routine_of(rarg, fn))
                            break
                    if found is None:
                        h = self._resolve(m, c.name)
                        if h is not None:
                            larg = self._helper_arg(c, h, h.line_idx)
                            pr = param_ref(larg, fn) if larg else None
                            if pr:
                                routine = h.routine
                                if routine and routine[0] == "param":
                                    routine = self._routine_of(self._helper_arg(c, h, routine[1]), fn)
                                found = Helper(m, fn, h.file, pr[0], pr[1] + h.offset, routine)
                    if found:
                        self.helpers[found.key()] = found
                        changed = True

    def _helper_arg(self, call, h, idx):
        pname = h.func.params[idx] if idx < len(h.func.params) else None
        named = call.named()
        if pname in named:
            return named[pname]
        positional = [a for a in call.args if not (len(a) >= 2 and a[0].kind == "ident" and a[1].text == "=")]
        return positional[idx] if idx < len(positional) else None

    def _find_sites(self):
        for m in self.modules.values():
            for c in m.calls:
                for f, larg, rarg in self._triples(m, c):
                    lit = int_literal(larg)
                    if lit:
                        r = self._routine_of(rarg, None)
                        self.sites.append(Site(m, lit[1], f, lit[0], r[1] if r else None))
                    elif not param_ref(larg, c.enclosing):
                        self.unchecked += 1
                h = self._resolve(m, c.name)
                if h is None:
                    continue
                larg = self._helper_arg(c, h, h.line_idx)
                lit = int_literal(larg) if larg else None
                if not lit:
                    if larg is not None and not param_ref(larg, c.enclosing):
                        self.unchecked += 1
                    continue
                routine = None
                if h.routine and h.routine[0] == "lit":
                    routine = h.routine[1]
                elif h.routine and h.routine[0] == "param":
                    r = self._routine_of(self._helper_arg(c, h, h.routine[1]), None)
                    routine = r[1] if r else None
                self.sites.append(Site(m, lit[1], h.file, lit[0] + h.offset, routine))
        # one site per token (a helper call may also look like a direct triple)
        seen = set()
        uniq = []
        for s in self.sites:
            k = (s.module.rel, s.tok.pos)
            if k not in seen:
                seen.add(k)
                uniq.append(s)
        self.sites = uniq


def check_site(site, upstream):
    cands = upstream.files(site.file)
    if not cands:
        site.problem = "no upstream file %s" % site.file
        return
    def only_report_in(cf):
        span = cf.span_of(site.routine) if site.routine else None
        if span:
            starts = [i for i in range(span[0], span[1] + 1) if cf.starts_report(i)]
            if len(starts) == 1:
                site.hint = starts[0]

    if site.line <= 0:
        site.line0 = True
        for cf in cands:
            only_report_in(cf)
        return
    for cf in cands:
        if cf.starts_report(site.line) and upstream.in_routine(cf, site.line, site.routine):
            return
        # pseudotypes.c defines its dummy I/O functions with a macro: __LINE__ is the macro use's line
        if site.line <= len(cf.lines):
            m = re.match(r"PSEUDOTYPE_DUMMY_\w+\((\w+)\);", cf.lines[site.line - 1])
            if m and re.sub(r"_(in|out|recv|send)$", "", site.routine) == m.group(1):
                return
    problems = []
    for cf in cands:
        rel = os.path.relpath(cf.path, upstream.root)
        found = cf.routine_at(site.line)
        start = cf.report_spanning(site.line) if site.line <= len(cf.lines) else None
        if start is not None and start != site.line and upstream.in_routine(cf, start, site.routine):
            site.suggest = start
            problems.append("%s:%d is inside the report that starts on line %d" % (rel, site.line, start))
        elif not upstream.in_routine(cf, site.line, site.routine):
            span = cf.span_of(site.routine)
            where = ("%s is lines %d-%d" % (site.routine, span[0], span[1])) if span else \
                "no function %s" % site.routine
            problems.append("%s:%d is in %s, not %s (%s)" % (rel, site.line, found or "no function",
                                                              site.routine, where))
            only_report_in(cf)
        else:
            problems.append("%s:%d does not start ereport/elog/ereturn/errsave" % (rel, site.line))
    site.problem = "; ".join(problems)


# ---------------------------------------------------------------------------------------------- reporting

STORAGE_FILES = {
    "source/backend/access/common/heaptuple.loup", "source/backend/access/heap/heapam.loup",
    "source/backend/access/heap/heapam_visibility.loup", "source/backend/access/heap/hio.loup",
    "source/backend/access/heap/pruneheap.loup", "source/backend/access/table/tableam.loup",
    "source/backend/access/transam/transam.loup", "source/backend/access/transam/xact.loup",
    "source/backend/catalog/catstore.loup", "source/backend/catalog/catxact.loup",
    "source/backend/catalog/heap.loup", "source/backend/catalog/storage.loup",
    "source/backend/commands/copy.loup", "source/backend/commands/dbcommands.loup",
    "source/backend/commands/tablecmds.loup", "source/backend/executor/execMain.loup",
    "source/backend/executor/nodeModifyTable.loup", "source/backend/parser/analyze_dml.loup",
    "source/backend/rewrite/rewriteHandler.loup", "source/backend/storage/buffer/bufmgr.loup",
    "source/backend/storage/page/bufpage.loup", "source/backend/storage/smgr/smgr.loup",
    "source/backend/tcop/utility.loup", "source/backend/utils/adt/tid.loup",
    "source/backend/utils/cache/relcache.loup", "source/backend/utils/time/snapmgr.loup",
}


def area_of(rel):
    if rel in STORAGE_FILES:
        return "storage"
    parts = rel.split("/")
    if len(parts) >= 4 and parts[1] == "backend":
        return "/".join(parts[1:4]) if parts[2] == "utils" else "/".join(parts[1:3])
    return "/".join(parts[1:-1]) or rel


def apply_fixes(sites):
    by_file = {}
    for s in sites:
        if s.problem and s.suggest is not None:
            by_file.setdefault(s.module.path, []).append(s)
    n = 0
    for path, ss in by_file.items():
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for s in sorted(ss, key=lambda s: -s.tok.pos):
            assert text[s.tok.pos:s.tok.pos + len(s.tok.text)] == s.tok.text
            new = str(s.suggest - (s.line - int(s.tok.text.replace("_", ""))))
            text = text[:s.tok.pos] + new + text[s.tok.pos + len(s.tok.text):]
            n += 1
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    return n


def run(source_dir, upstream_dir):
    an = Analysis(source_dir)
    up = Upstream(upstream_dir)
    for s in an.sites:
        check_site(s, up)
    return an


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="*", help="only report findings in these files/directories")
    ap.add_argument("--upstream")
    ap.add_argument("--source", default=os.path.join(ROOT, "source"))
    ap.add_argument("--baseline", default=BASELINE)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--areas", action="store_true")
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--storage", action="store_true", help="only the storage files")
    ap.add_argument("--line0", action="store_true", help="list the line-0 sites instead")
    ap.add_argument("-q", "--quiet", action="store_true")
    a = ap.parse_args(argv)
    an = run(a.source, a.upstream or default_upstream())

    def wanted(s):
        if a.storage and s.module.rel not in STORAGE_FILES:
            return False
        if not a.paths:
            return True
        p = os.path.abspath(s.module.path)
        return any(p == os.path.abspath(x) or p.startswith(os.path.abspath(x).rstrip(os.sep) + os.sep)
                   for x in a.paths)

    found = [s for s in an.sites if s.problem and wanted(s)]
    line0 = [s for s in an.sites if s.line0 and wanted(s)]
    if a.line0:
        for s in line0:
            hint = ("  [only report in routine: %d]" % s.hint) if s.hint is not None else ""
            print("%s: %s:0 %s%s" % (s.where(), s.file, s.routine or "?", hint))
        return 0
    if a.fix:
        n = apply_fixes(found)
        print("error_locations: fixed %d site(s)" % n)
        return 0
    if a.write_baseline:
        keys = sorted(s.key() for s in an.sites if s.problem)
        with open(a.baseline, "w", encoding="utf-8") as f:
            f.write("# Known error-location findings (tools/lint/error_locations.py --write-baseline), owned by the\n")
            f.write("# areas that wrote them. --check fails on findings missing here and on entries that no longer\n")
            f.write("# occur (one line per site: a key may repeat).\n")
            for k in keys:
                f.write(k + "\n")
        print("error_locations: %d baseline entries" % len(keys))
        return 0
    if a.check:
        known = collections.Counter()
        if os.path.exists(a.baseline):
            with open(a.baseline, encoding="utf-8") as f:
                known.update(l.rstrip("\n") for l in f if l.strip() and not l.startswith("#"))
        now = collections.Counter(s.key() for s in an.sites if s.problem)
        seen = collections.Counter()
        new = []
        for s in found:
            seen[s.key()] += 1
            if seen[s.key()] > known[s.key()]:
                new.append(s)
        gone = sorted((known - now).elements())
        for s in new:
            print("%s: %s:%d %s: %s" % (s.where(), s.file, s.line, s.routine or "?", s.problem))
        for k in gone:
            print("fixed, remove from baseline: %s" % k)
        return 1 if new or gone else 0
    if a.areas:
        counts, zeros = {}, {}
        for s in found:
            counts[area_of(s.module.rel)] = counts.get(area_of(s.module.rel), 0) + 1
        for s in line0:
            zeros[area_of(s.module.rel)] = zeros.get(area_of(s.module.rel), 0) + 1
        print("findings  line-0  area")
        for k in sorted(set(counts) | set(zeros), key=lambda k: (-counts.get(k, 0), k)):
            print("%8d  %6d  %s" % (counts.get(k, 0), zeros.get(k, 0), k))
        print("%8d  %6d  total (%d sites with a literal line, %d with a computed one)" % (
            len(found), len(line0), len(an.sites), an.unchecked))
        return 1 if found else 0
    for s in found:
        sug = ("  [fix: %d]" % s.suggest) if s.suggest is not None else \
            ("  [only report in routine: %d]" % s.hint) if s.hint is not None else ""
        print("%s: %s:%d %s: %s%s" % (s.where(), s.file, s.line, s.routine or "?", s.problem, sug))
    if not a.quiet:
        print("error_locations: %d finding(s) in %d site(s) checked" % (len(found), len(an.sites)),
              file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
