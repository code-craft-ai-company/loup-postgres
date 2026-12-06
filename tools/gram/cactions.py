"""A parser for the C of gram.y's semantic actions (the subset they use), for gen_actions.py.

parse_action(text) turns an action body ("{ ... }", as gramreader keeps it) into a list of statements.
Nodes are tuples whose first element is the kind:

  expressions
    ('id', name)            ('num', int value, text)      ('str', bytes)      ('chr', int)
    ('dollar', k)           $$ is k = 0, $1 is 1, ...
    ('at', k)               @$ is k = 0, @1 is 1, ...
    ('call', name, [args], line)  a call of a named function or macro (a type argument stays an ('id', ...));
                            `line`: the line of the name within the action text, counted from 0
    ('field', e, name, arrow)
    ('index', e, i)
    ('unop', op, e)         op: - + ! ~ * & ++pre --pre
    ('post', op, e)         op: ++ --
    ('bin', op, a, b)
    ('assign', op, lhs, rhs)  op: = += -= |= &=
    ('cond', c, a, b)
    ('cast', ctype, e)
    ('comma', a, b)
  statements
    ('decl', [(ctype, name, init or None)])
    ('expr', e)
    ('if', cond, then, else or None)
    ('block', [stmts])
    ('foreach', cellname, listexpr, body)
    ('while', cond, body)
    ('for', init, cond, step, body)
    ('switch', e, [(labels, [stmts])])   labels: list of exprs, None for default
    ('break',) ('continue',) ('return', e or None) ('empty',)

A C type is (base name, pointer depth), `struct X` and `const` dropped.
"""
import re

_TOKEN = re.compile(r"""
    (?P<ws>\s+)
  | (?P<comment>/\*.*?\*/|//[^\n]*)
  | (?P<dollar>\$\$|\$\d+)
  | (?P<at>@\$|@\d+)
  | (?P<num>0[xX][0-9a-fA-F]+[uUlL]*|\d+[uUlL]*)
  | (?P<ident>[A-Za-z_]\w*)
  | (?P<str>"(?:\\.|[^"\\])*")
  | (?P<chr>'(?:\\.|[^'\\])+')
  | (?P<punct>->|\+\+|--|<<=|>>=|<<|>>|<=|>=|==|!=|&&|\|\||\+=|-=|\*=|/=|\|=|&=|\^=|\.\.\.|[-+*/%<>=!~&|^?:;,.()\[\]{}])
""", re.X | re.S)

TYPE_WORDS = {"int", "char", "bool", "void", "long", "short", "unsigned", "signed", "double", "float", "const",
              "struct", "int16", "int32", "int64", "uint32", "bits32", "Oid", "Size", "ParseLoc"}

_ESC = {"n": 10, "t": 9, "r": 13, "\\": 92, "'": 39, '"': 34, "0": 0, "a": 7, "b": 8, "f": 12, "v": 11}


def _unescape(body):
    out = bytearray()
    i = 0
    raw = body.encode("utf-8")
    while i < len(raw):
        c = raw[i]
        if c == 92:
            n = chr(raw[i + 1])
            if n in _ESC:
                out.append(_ESC[n])
                i += 2
                continue
            raise ValueError("unsupported escape \\" + n)
        out.append(c)
        i += 1
    return bytes(out)


def tokenize(text):
    """(kind, text, line) triples; `line` counts the newlines before the token (0 on the first line)."""
    toks = []
    pos = 0
    line = 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise SyntaxError("cannot tokenize at %r" % text[pos:pos + 30])
        k = m.lastgroup
        v = m.group(k)
        if k not in ("ws", "comment"):
            toks.append((k, v, line))
        line += v.count("\n")
        pos = m.end()
    return toks


class Parser:
    def __init__(self, text, typenames):
        self.toks = tokenize(text)
        self.i = 0
        self.typenames = typenames

    # -- token helpers
    def peek(self, off=0):
        j = self.i + off
        return self.toks[j][:2] if j < len(self.toks) else ("eof", "")

    def line(self):
        return self.toks[self.i][2] if self.i < len(self.toks) else -1

    def at(self, v, off=0):
        t = self.peek(off)
        return t[1] == v and t[0] in ("punct", "ident")

    def next(self):
        t = self.peek()
        self.i += 1
        return t

    def expect(self, v):
        t = self.next()
        if t[1] != v:
            raise SyntaxError("expected %r, found %r" % (v, t[1]))
        return t

    # -- types
    def is_type_start(self, off=0):
        k, v = self.peek(off)
        if k != "ident":
            return False
        if v in TYPE_WORDS:
            return True
        if v in self.typenames:
            # `Type *x` / `Type x` (a declaration), not `x * y` or a call
            k2, v2 = self.peek(off + 1)
            if k2 == "ident":
                return True
            if v2 == "*":
                j = off + 1
                while self.peek(j)[1] == "*":
                    j += 1
                return self.peek(j)[0] == "ident"
        return False

    def parse_type(self):
        base = None
        while True:
            k, v = self.peek()
            if k == "ident" and v in ("const", "struct", "unsigned", "signed"):
                self.next()
                if v == "unsigned" and base is None and not (self.peek()[0] == "ident" and
                                                             self.peek()[1] in ("int", "char", "long", "short")):
                    base = "int"
                continue
            if k == "ident" and base is None:
                base = v
                self.next()
                continue
            break
        depth = 0
        while self.at("*"):
            self.next()
            depth += 1
        while self.at("const"):
            self.next()
        return (base, depth)

    def is_cast(self):
        # '(' type ')' followed by an operand
        if not self.at("("):
            return False
        k, v = self.peek(1)
        if k != "ident" or not (v in TYPE_WORDS or v in self.typenames):
            return False
        j = 2
        while self.peek(j)[1] in ("*", "const") or (self.peek(j)[0] == "ident" and v in ("struct", "const", "unsigned")
                                                    and j == 2):
            j += 1
        return self.peek(j)[1] == ")"

    # -- statements
    def parse_body(self):
        self.expect("{")
        stmts = []
        while not self.at("}"):
            stmts.append(self.statement())
        self.expect("}")
        if self.peek()[0] != "eof":
            raise SyntaxError("trailing tokens after action")
        return stmts

    def block(self):
        self.expect("{")
        stmts = []
        while not self.at("}"):
            stmts.append(self.statement())
        self.expect("}")
        return ("block", stmts)

    def statement(self):
        k, v = self.peek()
        if v == "{" and k == "punct":
            return self.block()
        if v == ";" and k == "punct":
            self.next()
            return ("empty",)
        if k == "ident":
            if v == "if":
                self.next()
                self.expect("(")
                c = self.expr()
                self.expect(")")
                then = self.statement()
                els = None
                if self.at("else"):
                    self.next()
                    els = self.statement()
                return ("if", c, then, els)
            if v in ("foreach", "foreach_ptr", "foreach_node"):
                self.next()
                self.expect("(")
                if v == "foreach":
                    cell = self.next()[1]
                    self.expect(",")
                    lst = self.assign_expr()
                    self.expect(")")
                    return ("foreach", cell, lst, self.statement())
                typ = self.next()[1]
                self.expect(",")
                var = self.next()[1]
                self.expect(",")
                lst = self.assign_expr()
                self.expect(")")
                return ("foreach_ptr", typ, var, lst, self.statement())
            if v == "while":
                self.next()
                self.expect("(")
                c = self.expr()
                self.expect(")")
                return ("while", c, self.statement())
            if v == "for":
                self.next()
                self.expect("(")
                init = None if self.at(";") else self.expr()
                self.expect(";")
                cond = None if self.at(";") else self.expr()
                self.expect(";")
                step = None if self.at(")") else self.expr()
                self.expect(")")
                return ("for", init, cond, step, self.statement())
            if v == "switch":
                self.next()
                self.expect("(")
                e = self.expr()
                self.expect(")")
                self.expect("{")
                cases = []
                while not self.at("}"):
                    labels = []
                    while self.at("case") or self.at("default"):
                        if self.next()[1] == "case":
                            labels.append(self.cond_expr())
                        else:
                            labels.append(None)
                        self.expect(":")
                    body = []
                    while not (self.at("case") or self.at("default") or self.at("}")):
                        body.append(self.statement())
                    cases.append((labels, body))
                self.expect("}")
                return ("switch", e, cases)
            if v == "break":
                self.next()
                self.expect(";")
                return ("break",)
            if v == "continue":
                self.next()
                self.expect(";")
                return ("continue",)
            if v == "return":
                self.next()
                e = None if self.at(";") else self.expr()
                self.expect(";")
                return ("return", e)
            if self.is_type_start():
                return self.declaration()
        e = self.expr()
        self.expect(";")
        return ("expr", e)

    def declaration(self):
        base, depth0 = self.parse_type()
        items = []
        first = True
        while True:
            depth = depth0 if first else 0
            if not first:
                while self.at("*"):
                    self.next()
                    depth += 1
            first = False
            name = self.next()
            if name[0] != "ident":
                raise SyntaxError("bad declarator %r" % (name,))
            init = None
            if self.at("="):
                self.next()
                init = self.assign_expr()
            items.append(((base, depth), name[1], init))
            if self.at(","):
                self.next()
                continue
            break
        self.expect(";")
        return ("decl", items)

    # -- expressions (C precedence)
    def expr(self):
        e = self.assign_expr()
        while self.at(","):
            self.next()
            e = ("comma", e, self.assign_expr())
        return e

    def assign_expr(self):
        lhs = self.cond_expr()
        k, v = self.peek()
        if k == "punct" and v in ("=", "+=", "-=", "|=", "&=", "*=", "/=", "^=", "<<=", ">>="):
            self.next()
            rhs = self.assign_expr()
            return ("assign", v, lhs, rhs)
        return lhs

    def cond_expr(self):
        c = self.binary(0)
        if self.at("?"):
            self.next()
            a = self.expr()
            self.expect(":")
            b = self.cond_expr()
            return ("cond", c, a, b)
        return c

    LEVELS = [["||"], ["&&"], ["|"], ["^"], ["&"], ["==", "!="], ["<", ">", "<=", ">="], ["<<", ">>"],
              ["+", "-"], ["*", "/", "%"]]

    def binary(self, level):
        if level == len(self.LEVELS):
            return self.unary()
        e = self.binary(level + 1)
        while True:
            k, v = self.peek()
            if k == "punct" and v in self.LEVELS[level]:
                self.next()
                e = ("bin", v, e, self.binary(level + 1))
            else:
                return e

    def unary(self):
        k, v = self.peek()
        if k == "punct" and v in ("-", "+", "!", "~", "*", "&"):
            self.next()
            return ("unop", v, self.unary())
        if k == "punct" and v in ("++", "--"):
            self.next()
            return ("unop", v + "pre", self.unary())
        if k == "ident" and v == "sizeof":
            self.next()
            self.expect("(")
            t = self.parse_type()
            self.expect(")")
            return ("sizeof", t)
        if self.is_cast():
            self.next()
            t = self.parse_type()
            self.expect(")")
            return ("cast", t, self.unary())
        return self.postfix()

    def postfix(self):
        line = self.line()
        e = self.primary()
        while True:
            k, v = self.peek()
            if k != "punct":
                return e
            if v == "(":
                if e[0] != "id":
                    raise SyntaxError("call of a non-name")
                self.next()
                args = []
                while not self.at(")"):
                    args.append(self.assign_expr())
                    if self.at(","):
                        self.next()
                self.expect(")")
                e = ("call", e[1], args, line)
            elif v in ("->", "."):
                self.next()
                name = self.next()
                e = ("field", e, name[1], v == "->")
            elif v == "[":
                self.next()
                i = self.expr()
                self.expect("]")
                e = ("index", e, i)
            elif v in ("++", "--"):
                self.next()
                e = ("post", v, e)
            else:
                return e

    def primary(self):
        k, v = self.next()
        if k == "ident":
            return ("id", v)
        if k == "num":
            return ("num", int(v.rstrip("uUlL"), 0), v)
        if k == "str":
            s = _unescape(v[1:-1])
            while self.peek()[0] == "str":
                s += _unescape(self.next()[1][1:-1])
            return ("str", s)
        if k == "chr":
            b = _unescape(v[1:-1])
            if len(b) != 1:
                raise SyntaxError("multi-character constant " + v)
            return ("chr", b[0])
        if k == "dollar":
            return ("dollar", 0 if v == "$$" else int(v[1:]))
        if k == "at":
            return ("at", 0 if v == "@$" else int(v[1:]))
        if v == "(":
            e = self.expr()
            self.expect(")")
            return e
        raise SyntaxError("unexpected %r" % v)


def parse_action(text, typenames):
    return Parser(text, typenames).parse_body()
