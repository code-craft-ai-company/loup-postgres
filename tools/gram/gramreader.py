"""Read a bison grammar file (upstream src/backend/parser/gram.y) into a Grammar.

Only what the LR construction needs is interpreted: the token and precedence declarations
(%token, %left, %right, %nonassoc, %precedence, %type, %start) and the rules with their %prec
annotations. Action bodies are kept as text, attached to the rule they belong to, and not
interpreted. Symbol and rule numbering follow bison 3.8:

  * rule 0 is `$accept: <start> $end`; the grammar's rules follow in source order (a mid-rule
    action becomes an empty rule for a `$@N` nonterminal, placed before the rule that contains it);
  * terminals are numbered `$end` 0, `error` 1, `$undefined` 2, then in order of first appearance
    (a %token or precedence declaration, else a use in a rule); nonterminals follow (`$accept`
    first) in order of their first definition as a left-hand side (bison sorts symbols by
    location, and a nonterminal's location is that of its first rule);
  * a named token's code counts from 258 in order of first declaration; a character literal's code
    is its byte value;
  * a rule's precedence is that of its %prec symbol, else of the last terminal in its right-hand side.
"""
import re


class Symbol:
    __slots__ = ("name", "terminal", "number", "code", "prec", "assoc", "order", "nullable")

    def __init__(self, name, terminal, order):
        self.name = name
        self.terminal = terminal
        self.number = -1
        self.code = -1
        self.prec = 0
        self.assoc = None
        self.order = order      # sort key: offset of the first declaration (terminal) / first rule (nonterminal)
        self.nullable = False


class Rule:
    __slots__ = ("number", "lhs", "rhs", "prec", "line", "action", "action_line")

    def __init__(self, number, lhs, rhs, prec, line, action, action_line=None):
        self.number = number    # bison's rule number (0 = $accept)
        self.lhs = lhs          # Symbol
        self.rhs = rhs          # [Symbol]
        self.prec = prec        # Symbol or None
        self.line = line        # source line of the rule's first rhs element (bison's yyrline)
        self.action = action    # action text or None
        self.action_line = action_line  # source line of the action's '{' (None without an action)


class Grammar:
    def __init__(self):
        self.symbols = []       # by number after finish()
        self.terminals = []
        self.nonterminals = []
        self.rules = []
        self.expect = None
        self.start = None


_TOKEN_RE = re.compile(r"""
    (?P<ws>\s+)
  | (?P<comment>/\*.*?\*/|//[^\n]*)
  | (?P<directive>%[A-Za-z][-\w]*)
  | (?P<sep>%%)
  | (?P<pbrace>%\{)
  | (?P<tag><[^>\s]*>)
  | (?P<char>'(?:\\.|[^'\\])+')
  | (?P<string>"(?:\\.|[^"\\])*")
  | (?P<ident>[A-Za-z_.][\w.]*)
  | (?P<number>\d+)
  | (?P<brace>\{)
  | (?P<punct>[:|;=])
""", re.X | re.S)


def _char_code(lit):
    body = lit[1:-1]
    if body.startswith("\\"):
        esc = {"n": 10, "t": 9, "r": 13, "\\": 92, "'": 39, '"': 34, "0": 0}
        if body[1] in esc and len(body) == 2:
            return esc[body[1]]
        raise ValueError("unsupported character literal " + lit)
    if len(body) != 1:
        raise ValueError("bad character literal " + lit)
    return ord(body)


def _skip_braced(text, pos):
    """`pos` is at '{'; return the index just past the matching '}' (C strings, chars, comments aware)."""
    depth = 0
    i = pos
    n = len(text)
    while i < n:
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        elif c in "\"'":
            j = i + 1
            while text[j] != c:
                j += 2 if text[j] == "\\" else 1
            i = j
        elif c == "/" and text.startswith("/*", i):
            i = text.index("*/", i + 2) + 1
        elif c == "/" and text.startswith("//", i):
            i = text.index("\n", i)
        i += 1
    raise ValueError("unterminated braced code at offset %d" % pos)


def _tokens(text, pos, end):
    """Yield (kind, value, offset) for the bison-level tokens of text[pos:end]."""
    while pos < end:
        m = _TOKEN_RE.match(text, pos)
        if not m:
            raise ValueError("gram.y: cannot tokenize at line %d: %r" % (text.count("\n", 0, pos) + 1, text[pos:pos + 40]))
        kind = m.lastgroup
        if kind == "brace":
            close = _skip_braced(text, pos)
            yield ("code", text[pos:close], pos)
            pos = close
            continue
        if kind == "pbrace":
            close = text.index("%}", pos) + 2
            pos = close
            continue
        pos = m.end()
        if kind in ("ws", "comment"):
            continue
        yield (kind, m.group(kind), m.start())


def read_grammar(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    g = Grammar()
    by_name = {}

    def line_of(off):
        return text.count("\n", 0, off) + 1

    # Section boundaries: the first '%%' outside %{ %} and braces ends the declarations.
    toks = []
    seps = []
    for t in _tokens(text, 0, len(text)):
        if t[0] == "sep":
            seps.append(t[2])
            if len(seps) == 2:
                break
            continue
        toks.append((t, len(seps)))

    next_code = 258
    prec_level = 0
    decl = [t for (t, sec) in toks if sec == 0]
    rules_toks = [t for (t, sec) in toks if sec == 1]

    # Declarations.
    i = 0
    while i < len(decl):
        kind, val, off = decl[i]
        i += 1
        if kind != "directive":
            raise ValueError("gram.y: unexpected %r at line %d" % (val, line_of(off)))
        args = []
        while i < len(decl) and decl[i][0] != "directive":
            args.append(decl[i])
            i += 1
        if val in ("%token", "%left", "%right", "%nonassoc", "%precedence"):
            if val != "%token":
                prec_level += 1
            for (k, v, o) in args:
                if k == "tag":
                    continue
                if k == "number":
                    raise ValueError("explicit token numbers are not supported")
                s = by_name.get(v)
                if s is None:
                    s = Symbol(v, True, o)
                    by_name[v] = s
                    if k == "char":
                        s.code = _char_code(v)
                    else:
                        s.code = next_code
                        next_code += 1
                s.terminal = True
                if val != "%token":
                    s.prec = prec_level
                    s.assoc = val[1:]
        elif val == "%type":
            for (k, v, o) in args:
                if k == "ident":
                    # %type names nonterminals; their order is decided by their first rule.
                    by_name.setdefault(v, Symbol(v, False, None))
        elif val == "%expect":
            g.expect = int(args[0][1])
        elif val == "%start":
            g.start = args[0][1]
        # %union, %pure-parser, %locations, %parse-param, %lex-param, %name-prefix: no effect on the tables.

    # Rules.
    raw_rules = []      # (lhs name, lhs offset, [(kind, text, offset)], %prec name, offset of the first rhs element)
    i = 0
    lhs = None
    n = len(rules_toks)

    while i < n:
        kind, val, off = rules_toks[i]
        if kind == "ident" and i + 1 < n and rules_toks[i + 1][1] == ":":
            lhs = val
            lhs_off = off
            sep_off = rules_toks[i + 1][2]
            i += 2
        elif kind == "punct" and val == "|":
            sep_off = off
            i += 1
        elif kind == "punct" and val == ";":
            i += 1
            continue
        else:
            raise ValueError("gram.y: rule syntax at line %d: %r" % (line_of(off), val))
        items = []
        prec = None
        first_off = None
        while i < n:
            k, v, o = rules_toks[i]
            if k == "punct" and v in "|;":
                break
            if k == "ident" and i + 1 < n and rules_toks[i + 1][1] == ":":
                break
            if k == "directive" and v == "%prec":
                prec = rules_toks[i + 1][1]
                i += 2
                continue
            if k == "directive" and v == "%empty":
                i += 1
                continue
            if k in ("ident", "char", "code"):
                items.append((k, v, o))
                if first_off is None:
                    first_off = o
                i += 1
                continue
            raise ValueError("gram.y: unexpected %r at line %d" % (v, line_of(o)))
        if first_off is None:
            # An empty rule is located at the ':' or '|' before it (bison's yyrline).
            first_off = sep_off
        raw_rules.append((lhs, lhs_off, items, prec, first_off))

    if g.start is None:
        g.start = raw_rules[0][0]

    # Assign nonterminal locations (first lhs) and number rules, expanding mid-rule actions.
    acc = Symbol("$accept", False, -1)
    end = Symbol("$end", True, -3)
    end.code = 0
    err = Symbol("error", True, -2)
    err.code = 256
    undef = Symbol("$undefined", True, -1)
    undef.code = 257
    rules = [None]
    midrule = 0
    for (lhs_name, lhs_off, items, prec, first_off) in raw_rules:
        L = by_name.get(lhs_name)
        if L is None:
            L = Symbol(lhs_name, False, lhs_off)
            by_name[lhs_name] = L
        L.terminal = False
        if L.order is None:
            L.order = lhs_off
        rhs = []
        action = None
        action_line = None
        for idx, (k, v, o) in enumerate(items):
            if k == "code":
                if idx == len(items) - 1:
                    action = v
                    action_line = line_of(o)
                    continue
                midrule += 1
                M = Symbol("$@%d" % midrule, False, o)
                by_name[M.name] = M
                rules.append(Rule(-1, M, [], None, line_of(o), v, line_of(o)))
                rhs.append(M)
                continue
            s = by_name.get(v)
            if s is None:
                # An undeclared character literal is a terminal located here; an undeclared name is a
                # nonterminal, located at its first rule.
                s = Symbol(v, k == "char", o if k == "char" else None)
                if k == "char":
                    s.code = _char_code(v)
                by_name[v] = s
            rhs.append(s)
        rules.append(Rule(-1, L, rhs, by_name[prec] if prec else None, line_of(first_off), action, action_line))
    start = by_name[g.start]
    rules[0] = Rule(0, acc, [start, end], None, 0, None)
    for k, r in enumerate(rules):
        r.number = k

    # Symbols that never got a location (a %type name with no rule) are errors in bison.
    for s in by_name.values():
        if s.order is None:
            raise ValueError("gram.y: symbol %s is used but not defined" % s.name)
        if not s.terminal and not any(r.lhs is s for r in rules):
            raise ValueError("gram.y: nonterminal %s has no rules" % s.name)
    # Undeclared character literals used in rules get their code already; an undeclared
    # identifier used only on a rhs and never defined would be an error in bison.
    terms = [end, err, undef] + sorted((s for s in by_name.values() if s.terminal), key=lambda s: s.order)
    nonterms = [acc] + sorted((s for s in by_name.values() if not s.terminal), key=lambda s: s.order)
    for k, s in enumerate(terms + nonterms):
        s.number = k
    for s in terms:
        if s.code < 0:
            raise ValueError("gram.y: token %s has no code" % s.name)
    # Rule precedence: %prec, else the last terminal of the rhs (whether or not it has a precedence).
    for r in rules:
        if r.prec is None:
            for s in r.rhs:
                if s.terminal:
                    r.prec = s

    g.terminals = terms
    g.nonterminals = nonterms
    g.symbols = terms + nonterms
    g.rules = rules
    g.start_symbol = start
    # Nullable nonterminals.
    changed = True
    while changed:
        changed = False
        for r in rules:
            if not r.lhs.nullable and all((not s.terminal) and s.nullable for s in r.rhs):
                r.lhs.nullable = True
                changed = True
    return g


def rule_text(r):
    return "%s: %s" % (r.lhs.name, " ".join(s.name for s in r.rhs) if r.rhs else "%empty")
