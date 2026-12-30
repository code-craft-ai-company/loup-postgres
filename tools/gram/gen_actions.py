#!/usr/bin/env python3
"""Translate the semantic actions of PostgreSQL 19.0's gram.y into Loup (roadmap E02.3 / E02.4 / E02.5).

    python3 -I tools/gram/gen_actions.py            # write source/backend/parser/gram_actions*.loup
    python3 -I tools/gram/gen_actions.py --check    # fail if the committed files are stale
    python3 -I tools/gram/gen_actions.py --stats    # translation statistics

Every rule's C action is parsed (cactions.py) and translated with the C types of its values: the %union
member of each grammar symbol (%type / %token), the node structs' fields (from the generated node classes of
source/backend/nodes/generated/, which keep upstream's C field types in comments), the signatures of the
functions the actions call (FUNCS below; gram.y's static helpers are hand-ported in
source/backend/parser/gram_support.loup, makefuncs.c's builders in source/backend/nodes/makefuncs.loup) and the
actions' own C locals. The few actions the translator cannot handle are written by hand in OVERRIDES
(action_overrides.py), keyed by the rule's text.

Values in the Loup code (see gram_support.loup):
  bison's YYSTYPE is GramNode (gram.loup): `ival` (int, char and enum members), `str` (char *, keyword),
  `boolean`, `node` (every pointer: nodes, Lists, and gram.y's private structs, which are Node subclasses here).
  C `T *` is `Node?` (NULL is None), or the class T itself where the value is known not to be NULL (a fresh
  makeNode); `List *` is `NodeList?`; `char *` is `string?`.

Output (source/backend/parser/):
  gram_actions.loup       NodeActions (the GramActions subclass that builds raw parse trees): token values,
                          the per-rule action table, the trivial actions, the dispatch to the modules below
  gram_actions_<n>.loup   one Loup function per remaining rule, `r<rule>_<lhs>`, with the rule's gram.y line
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gramreader import read_grammar, rule_text  # noqa: E402
import cactions  # noqa: E402
from action_overrides import OVERRIDES  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "nodes"))
from node_model import loup_class  # noqa: E402  (C node struct name -> Loup class name)

ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "source")
OUT = os.path.join(SRC, "backend", "parser")
NODES = os.path.join(SRC, "backend", "nodes", "generated")


def third_party():
    here = os.path.join(ROOT, "third_party", "postgresql-19.0")
    if os.path.isdir(here):
        return here
    dotgit = os.path.join(ROOT, ".git")
    if os.path.isfile(dotgit):
        with open(dotgit, encoding="utf-8") as f:
            gitdir = f.read().split(":", 1)[1].strip()
        main = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(os.path.join(ROOT, gitdir)))))
        cand = os.path.join(main, "third_party", "postgresql-19.0")
        if os.path.isdir(cand):
            return cand
    sys.exit("gen_actions: third_party/postgresql-19.0 not found")


GRAM_Y = os.path.join(third_party(), "src", "backend", "parser", "gram.y")

# Rules per generated module (a module's native build stays small).
RULES_PER_MODULE = 160

LOUP_KEYWORDS = {
    "func", "let", "var", "in", "match", "class", "struct", "enum", "interface", "and", "or", "not", "is", "as",
    "safe", "modifier", "edits", "reads", "takes", "shares", "unique", "borrow", "del", "defer", "with", "try",
    "catch", "finally", "throw", "return", "if", "else", "while", "for", "break", "continue", "true", "false",
    "None", "Some", "self", "super", "async", "await", "gen", "yield", "import", "from", "pub", "const", "static",
    "override", "abstract", "final", "operator", "portal", "attempt", "unreachable", "dynamic", "asm", "atomic",
    "synchronized", "unsafe", "lifetime", "noescape", "type", "this", "do", "loop", "typeof", "instanceof", "where",
    "impl", "trait", "fn", "use", "mod", "extern", "inline", "test", "bnot", "Any", "Option", "Result", "Ok", "Err",
}
# Names the generated functions use for their own parameters and results.
RESERVED_LOCALS = {"rhs", "at", "lloc", "ctx", "yyval"}

# ---------------------------------------------------------------- the model


class Field:
    __slots__ = ("cname", "lname", "ltype", "ctype")

    def __init__(self, cname, lname, ltype, ctype):
        self.cname, self.lname, self.ltype, self.ctype = cname, lname, ltype, ctype


class ClassInfo:
    def __init__(self, name, parent, module):
        self.name, self.parent, self.module = name, parent, module
        self.fields = {}        # C name -> Field (own fields)


def module_of(path):
    rel = os.path.relpath(path, SRC)
    return rel[:-5].replace(os.sep, ".")


CLASS_RE = re.compile(r"^pub (?:abstract )?class (\w+)(?: : (\w+))? \{", re.M)
FIELD_RE = re.compile(r"^    pub var (\w+): ([^=]+?) = [^;]*;\s*#\s*(.*)$")


def read_classes(paths):
    classes = {}
    for path in paths:
        mod = module_of(path)
        cur = None
        with open(path, encoding="utf-8") as f:
            for line in f:
                m = CLASS_RE.match(line)
                if m:
                    cur = ClassInfo(m.group(1), m.group(2), mod)
                    classes[cur.name] = cur
                    continue
                if line.startswith("}"):
                    cur = None
                    continue
                if cur is not None:
                    m = FIELD_RE.match(line)
                    if m:
                        lname, ltype, ctype = m.group(1), m.group(2).strip(), m.group(3).strip()
                        cname = lname[:-1] if lname.endswith("_") else lname
                        # a renamed field (reserved word, or one hiding an inherited field) keeps its C name
                        cur.fields.setdefault(cname, Field(cname, lname, ltype, ctype))
    return classes


def read_consts(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for m in re.finditer(r"^pub const (\w+): (\w+)", f.read(), re.M):
            out[m.group(1)] = m.group(2)
    return out


def read_pub_funcs(path):
    with open(path, encoding="utf-8") as f:
        return set(re.findall(r"^pub (?:safe )?func (\w+)", f.read(), re.M))


class Model:
    def __init__(self):
        self.g = read_grammar(GRAM_Y)
        with open(GRAM_Y, encoding="utf-8") as f:
            text = f.read()
        self.union = self.read_union(text)
        self.tags = self.read_tags(text)
        paths = [os.path.join(NODES, n) for n in sorted(os.listdir(NODES)) if n.endswith(".loup")]
        paths.append(os.path.join(OUT, "gram_support.loup"))
        self.classes = read_classes(paths)
        self.enums = read_consts(os.path.join(NODES, "node_enums.loup"))
        self.nodetags = read_consts(os.path.join(NODES, "nodetags.loup"))
        self.errcodes = read_consts(os.path.join(SRC, "backend", "utils", "errcodes.loup"))
        self.support_consts = read_consts(os.path.join(OUT, "gram_support.loup"))
        self.support_funcs = read_pub_funcs(os.path.join(OUT, "gram_support.loup"))
        self.makefuncs = read_pub_funcs(os.path.join(SRC, "backend", "nodes", "makefuncs.loup"))
        self.value_funcs = read_pub_funcs(os.path.join(SRC, "backend", "nodes", "value.loup"))
        enum_types = set()
        with open(os.path.join(NODES, "node_enums.loup"), encoding="utf-8") as f:
            enum_types |= set(re.findall(r"^# enum (\w+)", f.read(), re.M))
        self.typenames = set(self.classes) | enum_types | {"List", "Node", "ListCell", "NodeTag"}
        self.enum_types = enum_types

    @staticmethod
    def read_union(text):
        m = re.search(r"^%union\s*\{(.*?)^\}", text, re.M | re.S)
        out = {}
        for line in m.group(1).splitlines():
            line = re.sub(r"/\*.*?\*/", "", line).strip().rstrip(";")
            if not line:
                continue
            mm = re.match(r"(?:const\s+)?(?:struct\s+)?(\w+)\s*(\**)\s*(\w+)$", line)
            if mm:
                out[mm.group(3)] = (mm.group(1), len(mm.group(2)))
        return out

    @staticmethod
    def read_tags(text):
        decl = text[:text.index("\n%%\n")]
        decl = re.sub(r"/\*.*?\*/", " ", decl, flags=re.S)
        tags = {}
        for m in re.finditer(r"^%(type|token)\s*<(\w+)>([^%]*)", decl, re.M):
            for name in m.group(3).split():
                tags[name] = m.group(2)
        return tags


# ---------------------------------------------------------------- C types and Loup values

INT_BASES = {"int", "int16", "int32", "int64", "uint32", "bits32", "Oid", "Size", "ParseLoc", "long", "short",
             "char", "AttrNumber", "Index", "NodeTag"}


class CT:
    """A C type as the translator sees it: kind is int, bool, float, str, list, node (with struct), cell, void."""
    __slots__ = ("kind", "struct")

    def __init__(self, kind, struct=None):
        self.kind, self.struct = kind, struct

    def __repr__(self):
        return "CT(%s%s)" % (self.kind, ":" + self.struct if self.struct else "")


def ctype_of(model, ctype):
    base, depth = ctype
    if depth == 0:
        if base == "bool":
            return CT("bool")
        if base in ("double", "float"):
            return CT("float")
        if base == "void":
            return CT("void")
        if base in INT_BASES or base in model.enum_types or base.endswith("Type") or base.endswith("Kind"):
            return CT("int")
        raise TransError("unsupported C type %s" % base)
    if depth == 1:
        if base == "char":
            return CT("str")
        if base == "List":
            return CT("list")
        if base == "ListCell":
            return CT("cell")
        if base in ("Node", "void"):
            return CT("node", "Node")
        if loup_class(base) in model.classes:
            return CT("node", loup_class(base))
        if base == "Expr":
            return CT("node", "Node")
    raise TransError("unsupported C type %s%s" % (base, "*" * depth))


def union_ct(model, tag):
    return ctype_of(model, model.union[tag])


def field_ct(model, f):
    lt = f.ltype
    if lt == "Node?":
        c = f.ctype
        if c.startswith("union ValUnion"):
            return CT("node", "ValUnion")
        m = re.match(r"(?:const\s+)?(?:struct\s+)?(\w+)\s*\*", c)
        s = loup_class(m.group(1)) if m else "Node"
        if s not in model.classes:
            s = "Node"
        return CT("node", s)
    if lt == "NodeList?":
        return CT("list")
    if lt == "string?":
        return CT("str")
    if lt == "int":
        return CT("int")
    if lt == "bool":
        return CT("bool")
    if lt == "float":
        return CT("float")
    raise TransError("unsupported field type %s %s" % (f.cname, lt))


class V:
    """A translated expression: Loup code, its representation and C struct.

    rep: int bool float str strlit list opt obj null void
      opt  = Node? (struct: the C struct the value points to, for field access)
      obj  = the Loup class `struct` itself, not optional
      strlit = a string literal (code is the bare Loup literal)
    """
    __slots__ = ("code", "rep", "struct", "nonnull")

    def __init__(self, code, rep, struct=None, nonnull=False):
        self.code, self.rep, self.struct, self.nonnull = code, rep, struct, nonnull

    def __repr__(self):
        return "V(%r, %s, %s)" % (self.code, self.rep, self.struct)


def rep_of_ct(ct):
    return {"int": "int", "bool": "bool", "float": "float", "str": "str", "list": "list", "node": "opt",
            "cell": "opt", "void": "void"}[ct.kind]


class TransError(Exception):
    pass


class Retype(Exception):
    """A local assumed to be a non-optional object gets a value that may be NULL: translate again with it optional."""

    def __init__(self, name):
        super().__init__(name)
        self.name = name


def loup_str(b):
    out = ['"']
    for c in b:
        if c == 0x22:
            out.append('\\"')
        elif c == 0x5c:
            out.append("\\\\")
        elif c == 10:
            out.append("\\n")
        elif c == 9:
            out.append("\\t")
        elif c == 13:
            out.append("\\r")
        elif c < 32 or c >= 127:
            raise TransError("non-ASCII byte in a string literal")
        else:
            out.append(chr(c))
    out.append('"')
    return "".join(out)


# ---------------------------------------------------------------- function signatures
# name: (Loup name, [parameter kinds], result kind, result struct, module)
#   parameter kinds: node (Node?), list, str, int, bool, ctx (yyscanner), type (a node type name)
#   result kinds: obj (the class `struct`, never NULL), opt (Node?), list, str, int, bool, void

SUPPORT = "backend.parser.gram_support"
MAKEFUNCS = "backend.nodes.makefuncs"
VALUE = "backend.nodes.value"
LIST = "backend.nodes.list"

FUNCS = {
    # pg_list.h / list.c (NIL is None)
    "list_make1": ("list_make1", ["node"], "list", None, SUPPORT),
    "list_make2": ("list_make2", ["node", "node"], "list", None, SUPPORT),
    "list_make3": ("list_make3", ["node", "node", "node"], "list", None, SUPPORT),
    "list_make4": ("list_make4", ["node", "node", "node", "node"], "list", None, SUPPORT),
    "list_make5": ("list_make5", ["node", "node", "node", "node", "node"], "list", None, SUPPORT),
    # gram_support's lappend is gram_lappend: two top-level functions named alike (backend/nodes/list.loup has
    # lappend) leak every result natively (status/loup-asks/native-same-name-function-leak.md).
    "lappend": ("gram_lappend", ["list", "node"], "list", None, SUPPORT),
    "lcons": ("lcons", ["node", "list"], "list", None, SUPPORT),
    "list_concat": ("list_concat", ["list", "list"], "list", None, SUPPORT),
    # nodes/list.loup's, not a gram_support twin: same-named functions leak natively
    # (status/loup-asks/native-same-name-function-leak.md).
    "list_length": ("list_length", ["list"], "int", None, LIST),
    "linitial": ("linitial", ["list"], "opt", "Node", SUPPORT),
    "lsecond": ("lsecond", ["list"], "opt", "Node", SUPPORT),
    "lthird": ("lthird", ["list"], "opt", "Node", SUPPORT),
    "llast": ("llast", ["list"], "opt", "Node", SUPPORT),
    "list_nth": ("list_nth", ["list", "int"], "opt", "Node", LIST),
    "list_truncate": ("list_truncate", ["list", "int"], "list", None, SUPPORT),
    "list_copy_tail": ("list_copy_tail", ["list", "int"], "list", None, SUPPORT),
    # value.c
    "makeString": ("makeString", ["strnn"], "obj", "StringValue", VALUE),
    "makeInteger": ("makeInteger", ["int"], "obj", "Integer", VALUE),
    "makeFloat": ("makeFloat", ["strnn"], "obj", "Float", VALUE),
    "makeBoolean": ("makeBoolean", ["bool"], "obj", "Boolean", VALUE),
    "makeBitString": ("makeBitString", ["strnn"], "obj", "BitString", VALUE),
    "strVal": ("strVal", ["node"], "str", None, SUPPORT),
    "intVal": ("intVal", ["node"], "int", None, SUPPORT),
    "boolVal": ("boolVal", ["node"], "bool", None, SUPPORT),
    # makefuncs.c
    "makeA_Expr": ("makeA_Expr", ["int", "list", "node", "node", "int"], "obj", "A_Expr", MAKEFUNCS),
    "makeSimpleA_Expr": ("makeSimpleA_Expr", ["int", "str", "node", "node", "int"], "obj", "A_Expr", MAKEFUNCS),
    "makeBoolExpr": ("makeBoolExpr", ["int", "list", "int"], "obj", "BoolExpr", MAKEFUNCS),
    "makeAlias": ("makeAlias", ["str", "list"], "obj", "Alias", MAKEFUNCS),
    "makeRangeVar": ("makeRangeVar", ["str", "str", "int"], "obj", "RangeVar", MAKEFUNCS),
    "makeTypeName": ("makeTypeName", ["str"], "obj", "TypeName", MAKEFUNCS),
    "makeTypeNameFromNameList": ("makeTypeNameFromNameList", ["list"], "obj", "TypeName", MAKEFUNCS),
    "makeTypeNameFromOid": ("makeTypeNameFromOid", ["int", "int"], "obj", "TypeName", MAKEFUNCS),
    "makeStringConst": ("makeStringConst", ["str", "int"], "opt", "Node", MAKEFUNCS),
    "makeDefElem": ("makeDefElem", ["str", "node", "int"], "obj", "DefElem", MAKEFUNCS),
    "makeDefElemExtended": ("makeDefElemExtended", ["str", "str", "node", "int", "int"], "obj", "DefElem", MAKEFUNCS),
    "makeFuncCall": ("makeFuncCall", ["list", "list", "int", "int"], "obj", "FuncCall", MAKEFUNCS),
    "makeGroupingSet": ("makeGroupingSet", ["int", "list", "int"], "obj", "GroupingSet", MAKEFUNCS),
    "makeVacuumRelation": ("makeVacuumRelation", ["node", "int", "list"], "obj", "VacuumRelation", MAKEFUNCS),
    "makeJsonFormat": ("makeJsonFormat", ["int", "int", "int"], "obj", "JsonFormat", MAKEFUNCS),
    "makeJsonValueExpr": ("makeJsonValueExpr", ["node", "node", "node"], "obj", "JsonValueExpr", MAKEFUNCS),
    "makeJsonBehavior": ("makeJsonBehavior", ["int", "node", "int"], "obj", "JsonBehavior", MAKEFUNCS),
    "makeJsonKeyValue": ("makeJsonKeyValue", ["node", "node"], "opt", "Node", MAKEFUNCS),
    "makeJsonIsPredicate": ("makeJsonIsPredicate", ["node", "node", "int", "bool", "int", "int"], "opt", "Node",
                            MAKEFUNCS),
    "makeJsonTablePathSpec": ("makeJsonTablePathSpec", ["str", "str", "int", "int"], "obj", "JsonTablePathSpec",
                              MAKEFUNCS),
    # gram.y's static functions (gram_support.loup)
    "makeRawStmt": ("makeRawStmt", ["node", "int"], "obj", "RawStmt", SUPPORT),
    "updateRawStmtEnd": ("updateRawStmtEnd", ["node", "int"], "void", None, SUPPORT),
    "makeColumnRef": ("makeColumnRef", ["str", "list", "int", "ctx"], "opt", "Node", SUPPORT),
    "makeTypeCast": ("makeTypeCast", ["node", "node", "int"], "opt", "Node", SUPPORT),
    "makeStringConstCast": ("makeStringConstCast", ["str", "int", "node"], "opt", "Node", SUPPORT),
    "makeIntConst": ("makeIntConst", ["int", "int"], "opt", "Node", SUPPORT),
    "makeFloatConst": ("makeFloatConst", ["str", "int"], "opt", "Node", SUPPORT),
    "makeBoolAConst": ("makeBoolAConst", ["bool", "int"], "opt", "Node", SUPPORT),
    "makeBitStringConst": ("makeBitStringConst", ["str", "int"], "opt", "Node", SUPPORT),
    "makeNullAConst": ("makeNullAConst", ["int"], "opt", "Node", SUPPORT),
    "makeAConst": ("makeAConst", ["node", "int"], "opt", "Node", SUPPORT),
    "makeRoleSpec": ("makeRoleSpec", ["int", "int"], "obj", "RoleSpec", SUPPORT),
    "check_qualified_name": ("check_qualified_name", ["list", "ctx"], "void", None, SUPPORT),
    "check_func_name": ("check_func_name", ["list", "ctx"], "list", None, SUPPORT),
    "check_indirection": ("check_indirection", ["list", "ctx"], "list", None, SUPPORT),
    "extractArgTypes": ("extractArgTypes", ["list"], "list", None, SUPPORT),
    "extractAggrArgTypes": ("extractAggrArgTypes", ["list"], "list", None, SUPPORT),
    "makeOrderedSetArgs": ("makeOrderedSetArgs", ["list", "list", "ctx"], "list", None, SUPPORT),
    "insertSelectOptions": ("insertSelectOptions", ["node", "list", "list", "node", "node", "ctx"], "void", None,
                            SUPPORT),
    "makeSetOp": ("makeSetOp", ["int", "bool", "node", "node"], "opt", "Node", SUPPORT),
    "SystemFuncName": ("SystemFuncName", ["str"], "list", None, SUPPORT),
    "SystemTypeName": ("SystemTypeName", ["str"], "obj", "TypeName", SUPPORT),
    "doNegate": ("doNegate", ["node", "int"], "opt", "Node", SUPPORT),
    "doNegateFloat": ("doNegateFloat", ["node"], "void", None, SUPPORT),
    "makeAndExpr": ("makeAndExpr", ["node", "node", "int"], "opt", "Node", SUPPORT),
    "makeOrExpr": ("makeOrExpr", ["node", "node", "int"], "opt", "Node", SUPPORT),
    "makeNotExpr": ("makeNotExpr", ["node", "int"], "opt", "Node", SUPPORT),
    "makeAArrayExpr": ("makeAArrayExpr", ["list", "int", "int"], "opt", "Node", SUPPORT),
    "makeSQLValueFunction": ("makeSQLValueFunction", ["int", "int", "int"], "opt", "Node", SUPPORT),
    "makeXmlExpr": ("makeXmlExpr", ["int", "str", "list", "list", "int"], "opt", "Node", SUPPORT),
    "mergeTableFuncParameters": ("mergeTableFuncParameters", ["list", "list", "ctx"], "list", None, SUPPORT),
    "TableFuncTypeName": ("TableFuncTypeName", ["list"], "obj", "TypeName", SUPPORT),
    "makeRangeVarFromAnyName": ("makeRangeVarFromAnyName", ["list", "int", "ctx"], "obj", "RangeVar", SUPPORT),
    "makeRangeVarFromQualifiedName": ("makeRangeVarFromQualifiedName", ["str", "list", "int", "ctx"], "obj",
                                      "RangeVar", SUPPORT),
    "parsePartitionStrategy": ("parsePartitionStrategy", ["str", "int", "ctx"], "int", None, SUPPORT),
    "preprocess_pubobj_list": ("preprocess_pubobj_list", ["list", "ctx"], "void", None, SUPPORT),
    "makeRecursiveViewSelect": ("makeRecursiveViewSelect", ["str", "list", "node"], "opt", "Node", SUPPORT),
    "defGetInt32": ("defGetInt32", ["node"], "int", None, SUPPORT),
    "strcmp": ("strcmp", ["str", "str"], "int", None, SUPPORT),
    "pg_strcasecmp": ("pg_strcasecmp", ["str", "str"], "int", None, SUPPORT),
    "INTERVAL_MASK": ("INTERVAL_MASK", ["int"], "int", None, SUPPORT),
    "exprLocation": ("exprLocation", ["node"], "int", None, SUPPORT),
}

# ---------------------------------------------------------------- one action


def walk(x):
    if isinstance(x, tuple):
        yield x
        for y in x[1:]:
            yield from walk(y)
    elif isinstance(x, list):
        for y in x:
            yield from walk(y)


class Local:
    __slots__ = ("name", "lname", "ct", "rep", "struct", "assigned", "declared")

    def __init__(self, name, lname, ct):
        self.name, self.lname, self.ct = name, lname, ct
        self.rep = rep_of_ct(ct)
        self.struct = ct.struct
        self.assigned = 0      # assignments after the declaration
        self.declared = False


class Action:
    """The translation of one rule's action into the body of a Loup function."""

    def __init__(self, model, rule, uses, force_opt=()):
        self.m = model
        self.rule = rule
        self.uses = uses            # module -> set of names to import
        self.force_opt = set(force_opt)
        self.locals = {}
        self.scopes = [{}]
        self.lines = []
        self.indent = 1
        self.lhs_tag = model.tags.get(rule.lhs.name)
        self.lhs_ct = union_ct(model, self.lhs_tag) if self.lhs_tag else None
        self.yy = None              # the $$ local, when one is needed
        self.cells = {}             # foreach cell name -> loop variable

    # -- bookkeeping
    def use(self, module, name):
        self.uses.setdefault(module, set()).add(name)

    def emit(self, line):
        self.lines.append("    " * self.indent + line)

    def lookup(self, name):
        for sc in reversed(self.scopes):
            if name in sc:
                return sc[name]
        return None

    def struct_class(self, name):
        c = self.m.classes.get(name)
        if c is None:
            raise TransError("unknown struct " + name)
        self.use(c.module, name)
        return c

    def find_field(self, struct, fname):
        c = self.m.classes.get(struct)
        while c is not None:
            f = c.fields.get(fname)
            if f is not None:
                return f
            c = self.m.classes.get(c.parent) if c.parent else None
        return None

    def is_subclass(self, a, b):
        if b == "Node":
            return True
        while a is not None:
            if a == b:
                return True
            c = self.m.classes.get(a)
            a = c.parent if c else None
        return False

    # -- values
    def coerce(self, v, rep, struct=None):
        r = v.rep
        if rep == "opt":
            if r in ("opt", "list"):
                return v.code
            if r == "obj":
                return "Some(%s)" % v.code
            if r == "null" or (r == "int" and v.code == "0"):
                return "None"
        elif rep == "list":
            if r == "list":
                return v.code
            if r == "opt":
                self.use(SUPPORT, "asList")
                return "asList(%s)" % v.code
            if r == "null":
                return "None"
        elif rep == "str":
            if r == "str":
                return v.code
            if r == "strlit":
                return "Some(%s)" % v.code
            if r == "null":
                return "None"
        elif rep == "strnn":
            # a char * that must not be NULL (the value.c builders: makeString(NULL) would crash later)
            if r == "str":
                return "%s!" % v.code
            if r == "strlit":
                return v.code
        elif rep == "int":
            if r == "int":
                return v.code
            if r == "bool":
                return "(if (%s) { 1 } else { 0 })" % v.code
        elif rep == "float":
            if r == "float":
                return v.code
            if r == "int":
                return "(%s).to_float()" % v.code
        elif rep == "bool":
            return self.cond(v)
        elif rep == "obj":
            if r == "obj" and self.is_subclass(v.struct, struct):
                return v.code
            if r == "obj":
                self.struct_class(struct)
                return "(%s as %s)" % (v.code, struct)
            if r == "opt":
                self.struct_class(struct)
                return "(%s! as %s)" % (v.code, struct)
        raise TransError("cannot convert %s (%s) to %s" % (v.code, r, rep))

    def cond(self, v):
        r = v.rep
        if r == "bool":
            return v.code
        if r == "int":
            return "(%s != 0)" % v.code
        if r in ("opt", "list", "str"):
            return "(%s != None)" % v.code
        if r == "obj":
            return "true"
        if r == "null":
            return "false"
        raise TransError("not a condition: %r" % (v,))

    def target(self, ct):
        """(rep, struct) for storing a value of C type ct."""
        return rep_of_ct(ct), ct.struct

    # -- $k and @k
    def dollar(self, k):
        rhs = self.rule.rhs
        if k < 1 or k > len(rhs):
            raise TransError("$%d out of range" % k)
        tag = self.m.tags.get(rhs[k - 1].name)
        if tag is None:
            raise TransError("$%d has no type" % k)
        ct = union_ct(self.m, tag)
        base = "rhs[%d]" % (k - 1)
        if ct.kind in ("node", "cell"):
            return V(base + ".node", "opt", ct.struct)
        if ct.kind == "list":
            self.use(SUPPORT, "asList")
            return V("asList(%s.node)" % base, "list")
        if ct.kind == "str":
            return V(base + ".str", "str")
        if ct.kind == "bool":
            return V(base + ".boolean", "bool")
        if ct.kind == "int":
            return V(base + ".ival", "int")
        raise TransError("$%d of kind %s" % (k, ct.kind))

    def yy_value(self):
        if self.yy is None:
            raise TransError("$$ read before it is set")
        return V(self.yy.lname, self.yy.rep, self.yy.struct)

    # -- expressions
    def ex(self, e):
        k = e[0]
        if k == "id":
            return self.ident(e[1])
        if k == "num":
            return V(str(e[1]), "int")
        if k == "chr":
            c = e[1]
            return V("%d" % c, "int")
        if k == "str":
            return V(loup_str(e[1]), "strlit")
        if k == "dollar":
            if e[1] == 0:
                return self.yy_value()
            return self.dollar(e[1])
        if k == "at":
            if e[1] == 0:
                return V("lloc", "int")
            if e[1] > len(self.rule.rhs):
                raise TransError("@%d out of range" % e[1])
            return V("at[%d]" % (e[1] - 1), "int")
        if k == "cast":
            return self.cast(e[1], self.ex(e[2]))
        if k == "call":
            return self.call(e)
        if k == "field":
            return self.field(e)
        if k == "unop":
            return self.unop(e)
        if k == "bin":
            return self.binop(e)
        if k == "cond":
            c = self.cond(self.ex(e[1]))
            a = self.ex(e[2])
            b = self.ex(e[3])
            rep, struct = self.join(a, b)
            return V("(if (%s) { %s } else { %s })" % (c, self.coerce(a, rep, struct), self.coerce(b, rep, struct)),
                     rep, struct)
        raise TransError("unsupported expression " + k)

    def join(self, a, b):
        reps = {a.rep, b.rep}
        if reps <= {"str", "strlit", "null"}:
            return "str", None
        if reps <= {"int"}:
            return "int", None
        if reps <= {"bool"}:
            return "bool", None
        if reps <= {"opt", "obj", "null", "list"} and "list" not in reps:
            s = a.struct if a.rep in ("opt", "obj") else b.struct
            return "opt", s
        if reps <= {"list", "null"}:
            return "list", None
        raise TransError("cannot join %s and %s" % (a.rep, b.rep))

    def ident(self, name):
        if name in ("NULL", "NIL"):
            return V("None", "null")
        if name in ("true", "false"):
            return V(name, "bool")
        loc = self.lookup(name)
        if loc is not None:
            return V(loc.lname, loc.rep, loc.struct)
        if name in self.cells:
            return V(self.cells[name], "opt", "Node")
        if name in self.m.enums:
            self.use("backend.nodes.generated.node_enums", name)
            return V(name, "int")
        if name in self.m.nodetags:
            self.use("backend.nodes.generated.nodetags", name)
            return V(name, "int")
        if name in self.m.support_consts:
            self.use(SUPPORT, name)
            return V(name, "strlit" if self.m.support_consts[name] == "string" else "int")
        if name in self.m.errcodes:
            self.use("backend.utils.errcodes", name)
            return V(name, "strlit")
        raise TransError("unknown identifier " + name)

    def cast(self, ctype, v):
        ct = ctype_of(self.m, ctype)
        if ct.kind == "void":
            return V(v.code, "void")
        if ct.kind == "node":
            if v.rep == "obj":
                if ct.struct == "Node" or self.is_subclass(v.struct, ct.struct):
                    return v
                return V(v.code, "opt", ct.struct) if False else V("Some(%s)" % v.code, "opt", ct.struct)
            if v.rep in ("opt", "list"):
                return V(v.code, "opt", ct.struct if v.rep == "opt" else "Node")
            if v.rep == "null":
                return v
        if ct.kind == "list":
            if v.rep == "list" or v.rep == "null":
                return v
            if v.rep == "opt":
                self.use(SUPPORT, "asList")
                return V("asList(%s)" % v.code, "list")
        if ct.kind == "int":
            if v.rep == "int":
                return v
            if v.rep == "bool":
                return V(self.coerce(v, "int"), "int")
        if ct.kind == "bool":
            return V(self.cond(v), "bool")
        if ct.kind == "str" and v.rep in ("str", "strlit", "null"):
            return v
        raise TransError("unsupported cast of %s to %r" % (v.rep, ct))

    def field(self, e):
        _, base_e, name, arrow = e
        base = self.ex(base_e)
        if base.rep not in ("opt", "obj"):
            raise TransError("field %s of a %s" % (name, base.rep))
        s = base.struct or "Node"
        if s == "ValUnion":
            m = {"ival": "Integer", "fval": "Float", "boolval": "Boolean", "sval": "StringValue", "bsval": "BitString",
                 "node": "Node"}
            if name not in m:
                raise TransError("ValUnion member " + name)
            return V(base.code, base.rep, m[name])
        if name == "type" and (s == "Node" or self.find_field(s, "type") is None):
            if base.rep == "obj":
                return V(base.code + ".tag", "int")
            self.use("backend.nodes.nodes", "nodeTag")
            return V("nodeTag(%s)" % base.code, "int")
        f = self.find_field(s, name)
        if f is None:
            c = self.m.classes.get(s)
            if c is not None and c.parent and name in ("base", "xpr", "plan", "scan", "join", "path"):
                return V(base.code, base.rep, c.parent)
            raise TransError("no field %s in %s" % (name, s))
        ct = field_ct(self.m, f)
        if base.rep == "obj":
            prefix = base.code
        else:
            self.struct_class(s)
            prefix = "(%s! as %s)" % (base.code, s)
        rep, struct = self.target(ct)
        return V("%s.%s" % (prefix, f.lname), rep, struct)

    def unop(self, e):
        op, a = e[1], e[2]
        if op == "!":
            return V("(not %s)" % self.cond(self.ex(a)), "bool")
        v = self.ex(a)
        if op == "-":
            if v.rep != "int" and v.rep != "float":
                raise TransError("negation of " + v.rep)
            return V("(-%s)" % v.code, v.rep)
        if op == "+":
            return v
        if op == "~":
            return V("(bnot %s)" % v.code, "int")
        raise TransError("unary " + op)

    def binop(self, e):
        op, a, b = e[1], e[2], e[3]
        if op in ("&&", "||"):
            return V("(%s %s %s)" % (self.cond(self.ex(a)), "and" if op == "&&" else "or", self.cond(self.ex(b))),
                     "bool")
        # strcmp(x, y) == 0 / != 0
        if op in ("==", "!=") and a[0] == "call" and a[1] in ("strcmp",) and b == ("num", 0, "0"):
            x = self.coerce(self.ex(a[2][0]), "str")
            y = self.coerce(self.ex(a[2][1]), "str")
            self.use(SUPPORT, "streq")
            r = "streq(%s, %s)" % (x, y)
            return V(r if op == "==" else "(not %s)" % r, "bool")
        va, vb = self.ex(a), self.ex(b)
        if op in ("==", "!="):
            if va.rep == "null" or vb.rep == "null":
                x = vb if va.rep == "null" else va
                if x.rep in ("opt", "list", "str"):
                    return V("(%s %s None)" % (x.code, op), "bool")
                if x.rep == "obj":
                    return V("false" if op == "==" else "true", "bool")
            if va.rep in ("int", "bool") and vb.rep == va.rep:
                return V("(%s %s %s)" % (va.code, op, vb.code), "bool")
            if {va.rep, vb.rep} <= {"int", "bool"}:
                return V("(%s %s %s)" % (self.coerce(va, "int"), op, self.coerce(vb, "int")), "bool")
            raise TransError("comparison of %s and %s" % (va.rep, vb.rep))
        if op in ("<", ">", "<=", ">="):
            return V("(%s %s %s)" % (self.coerce(va, "int"), op, self.coerce(vb, "int")), "bool")
        if op in ("+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>"):
            x, y = self.coerce(va, "int"), self.coerce(vb, "int")
            lop = {"/": "//"}.get(op, op)
            return V("(%s %s %s)" % (x, lop, y), "int")
        raise TransError("binary " + op)

    def args_for(self, name, params, args):
        out = []
        ai = 0
        for p in params:
            if p == "ctx":
                out.append("ctx")
                continue
            if ai >= len(args):
                raise TransError("too few arguments to " + name)
            a = args[ai]
            ai += 1
            if a[0] == "id" and a[1] == "yyscanner":
                raise TransError("yyscanner passed where %s expected in %s" % (p, name))
            v = self.ex(a)
            out.append(self.coerce(v, {"node": "opt"}.get(p, p)))
        # trailing yyscanner arguments
        while ai < len(args) and args[ai] == ("id", "yyscanner"):
            ai += 1
        if ai != len(args):
            raise TransError("too many arguments to " + name)
        return out

    def call(self, e):
        _, name, args, line = e
        if name == "makeNode" or name == "palloc_object" or name == "palloc0_object":
            s = loup_class(args[0][1])
            self.struct_class(s)
            return V("%s()" % s, "obj", s, True)
        if name in ("castNode", "linitial_node", "lsecond_node", "llast_node", "lfirst_node", "list_nth_node"):
            s = args[0][1]
            if name == "castNode":
                v = self.ex(args[1])
            elif name == "lfirst_node":
                v = self.ex(args[1])
            else:
                v = self.call(("call", name[:-5], args[1:], line))
            if s == "List":
                return self.cast(("List", 1), v)
            return self.cast((s, 1), v)   # cast() maps the C name through ctype_of
        if name == "lfirst":
            return self.ex(args[0])
        if name == "IsA":
            v = self.ex(args[0])
            tag = "T_" + args[1][1]
            self.use("backend.nodes.generated.nodetags", tag)
            if v.rep == "obj":
                return V("(%s.tag == %s)" % (v.code, tag), "bool")
            self.use("backend.nodes.nodes", "isA")
            return V("isA(%s, %s)" % (self.coerce(v, "opt"), tag), "bool")
        if name == "pstrdup":
            v = self.ex(args[0])
            if v.rep not in ("str", "strlit"):
                raise TransError("pstrdup of " + v.rep)
            return v
        if name == "psprintf":
            return V(self.format(args), "strlit")
        if name in FUNCS:
            lname, params, res, struct, mod = FUNCS[name]
            self.use(mod, lname)
            code = "%s(%s)" % (lname, ", ".join(self.args_for(name, params, args)))
            if res == "obj":
                self.struct_class(struct)
                return V(code, "obj", struct, True)
            if res == "opt":
                return V(code, "opt", struct)
            return V(code, res)
        raise TransError("unknown function " + name)

    def format(self, args):
        """A printf-style format and its arguments as a Loup string expression."""
        if args[0][0] != "str":
            raise TransError("non-literal format")
        fmt = args[0][1].decode("ascii")
        rest = list(args[1:])
        parts = []
        lit = ""
        i = 0
        while i < len(fmt):
            c = fmt[i]
            if c != "%":
                lit += c
                i += 1
                continue
            m = re.match(r"%(-?\d*)(l*)([sdcu%])", fmt[i:])
            if not m:
                raise TransError("format " + fmt)
            i += len(m.group(0))
            conv = m.group(3)
            if conv == "%":
                lit += "%"
                continue
            if m.group(1):
                raise TransError("format width " + fmt)
            if lit:
                parts.append(loup_str(lit.encode()))
                lit = ""
            v = self.ex(rest.pop(0))
            if conv == "s":
                if v.rep == "strlit":
                    parts.append(v.code)
                else:
                    self.use(SUPPORT, "cstr")
                    parts.append("cstr(%s)" % self.coerce(v, "str"))
            elif conv in ("d", "u"):
                parts.append("(%s).to_string()" % self.coerce(v, "int"))
            else:
                raise TransError("format %" + conv)
        if lit or not parts:
            parts.append(loup_str(lit.encode()))
        if rest:
            raise TransError("too many format arguments")
        return " + ".join(parts) if len(parts) > 1 else parts[0]

    # -- statements
    def stmts(self, ss):
        for s in ss:
            self.stmt(s)

    def block(self, s):
        """A sub-statement as a block body."""
        self.indent += 1
        self.scopes.append({})
        if s[0] == "block":
            self.stmts(s[1])
        else:
            self.stmt(s)
        self.scopes.pop()
        self.indent -= 1

    def stmt(self, s):
        k = s[0]
        if k == "empty":
            return
        if k == "block":
            self.emit("{")
            self.block(s)
            self.emit("}")
            return
        if k == "decl":
            for (ctype, name, init) in s[1]:
                self.decl(ctype, name, init)
            return
        if k == "expr":
            self.expr_stmt(s[1])
            return
        if k == "if":
            self.if_stmt(s, "if")
            return
        if k == "foreach":
            _, cell, lst, body = s
            lv = self.coerce(self.ex(lst), "list")
            var = self.fresh(cell)
            self.use("backend.nodes.list", "listCells")
            self.emit("for (%s in listCells(%s)) {" % (var, lv))
            self.cells[cell] = var
            self.block(body)
            del self.cells[cell]
            self.emit("}")
            return
        if k == "switch":
            self.switch(s)
            return
        if k == "while":
            self.emit("while (%s) {" % self.cond(self.ex(s[1])))
            self.block(s[2])
            self.emit("}")
            return
        if k == "break":
            self.emit("break;")
            return
        if k == "continue":
            self.emit("continue;")
            return
        raise TransError("unsupported statement " + k)

    def fresh(self, name):
        lname = name + "_" if name in LOUP_KEYWORDS or name in RESERVED_LOCALS else name
        return lname

    def if_stmt(self, s, word):
        _, c, then, els = s
        self.emit("%s (%s) {" % (word, self.cond(self.ex(c))))
        self.block(then)
        while els is not None and els[0] == "if":
            self.lines.append("    " * self.indent + "} else if (%s) {" % self.cond(self.ex(els[1])))
            self.block(els[2])
            els = els[3]
        if els is not None:
            self.emit("} else {")
            self.block(els)
        self.emit("}")

    def switch(self, s):
        _, e, cases = s
        v = self.coerce(self.ex(e), "int")
        self.emit("let sw = %s;" % v)
        first = True
        default = None
        for labels, body in cases:
            if body and body[-1] == ("break",):
                body = body[:-1]
            if None in labels:
                default = body
                continue
            conds = " or ".join("sw == %s" % self.coerce(self.ex(l), "int") for l in labels)
            self.emit(("if (%s) {" if first else "} else if (%s) {") % conds)
            first = False
            self.block(("block", body))
        if default is not None:
            if first:
                self.emit("{")
            else:
                self.emit("} else {")
            self.block(("block", default))
        self.emit("}")

    def decl(self, ctype, name, init):
        if ctype[0] == "ListCell":
            return          # a foreach cell
        ct = ctype_of(self.m, ctype)
        lname = self.fresh(name)
        loc = Local(name, lname, ct)
        loc.declared = True
        info = self.local_info.get(name, {})
        if init is not None:
            v = self.ex(init)
            if ct.kind == "node":
                if v.rep == "obj" and name not in self.force_opt and v.struct is not None:
                    loc.rep, loc.struct = "obj", v.struct if self.is_subclass(v.struct, ct.struct) else ct.struct
                elif (v.rep == "opt" and name not in self.force_opt and info.get("deref") and not info.get("nulltest")
                      and ct.struct != "Node"):
                    # a cast that is dereferenced and never tested for NULL: narrowed once, bound to a let
                    loc.rep, loc.struct = "obj", ct.struct
                else:
                    loc.rep, loc.struct = "opt", ct.struct
            code = self.coerce(v, loc.rep, loc.struct)
            kw = "var" if info.get("assigned") else "let"
            if loc.rep == "obj":
                self.emit("%s %s = %s;" % (kw, lname, code))
            else:
                self.emit("%s %s: %s = %s;" % (kw, lname, self.loup_type(loc), code))
        else:
            loc.rep = rep_of_ct(ct)
            self.emit("var %s: %s = %s;" % (lname, self.loup_type(loc), self.default(loc)))
        self.scopes[-1][name] = loc

    def loup_type(self, loc):
        return {"int": "int", "bool": "bool", "float": "float", "str": "string?", "list": "NodeList?",
                "opt": "Node?"}[loc.rep] if loc.rep != "obj" else loc.struct

    def default(self, loc):
        return {"int": "0", "bool": "false", "float": "0.0", "str": "None", "list": "None", "opt": "None"}[loc.rep]

    def expr_stmt(self, e):
        k = e[0]
        if k == "assign":
            self.assign(e)
            return
        if k == "comma":
            self.expr_stmt(e[1])
            self.expr_stmt(e[2])
            return
        if k == "cast" and e[1] == ("void", 0):
            return          # (void) yynerrs
        if k in ("post", "unop") and e[1] in ("++", "--", "++pre", "--pre"):
            op = "+" if e[1].startswith("++") else "-"
            target = e[2]
            self.assign(("assign", "=", target, ("bin", op, target, ("num", 1, "1"))))
            return
        if k == "call":
            name = e[1]
            if name == "ereport":
                self.ereport(e)
                return
            if name == "parser_yyerror":
                v = self.ex(e[2][0])
                self.emit("throw ctx.yyerror(%s);" % v.code)
                return
            if name == "elog":
                raise TransError("elog in an action")
            if name in ("SplitColQualList", "processCASbits", "preprocess_pub_all_objtype_list"):
                self.out_param_call(e)
                return
            if name == "Assert":
                return
            v = self.call(e)
            if v.rep == "void":
                self.emit(v.code + ";")
            else:
                self.emit("let _ = %s;" % v.code if False else v.code + ";")
            return
        raise TransError("unsupported expression statement " + k)

    def lvalue_target(self, lhs):
        """(code, rep, struct) of an assignable C expression."""
        k = lhs[0]
        if k == "id":
            loc = self.lookup(lhs[1])
            if loc is None:
                raise TransError("assignment to unknown " + lhs[1])
            return loc.lname, loc.rep, loc.struct, loc
        if k == "field":
            v = self.field(lhs)
            return v.code, v.rep, v.struct, None
        raise TransError("unsupported assignment target " + k)

    def assign(self, e):
        _, op, lhs, rhs = e
        if op != "=":
            bop = op[:-1]
            rhs = ("bin", bop, lhs, rhs)
        # pg_yyget_extra(yyscanner)->parsetree = X   is   $$ = X  (parse_toplevel)
        if lhs[0] == "field" and lhs[2] == "parsetree" and lhs[1][0] == "call" and lhs[1][1] == "pg_yyget_extra":
            lhs = ("dollar", 0)
        if rhs[0] == "assign" and rhs[1] == "=":
            # a = b = v: assign b, then a from b
            self.assign(rhs)
            rhs = rhs[2]
        if lhs[0] == "dollar":
            if lhs[1] != 0:
                raise TransError("assignment to $%d" % lhs[1])
            self.assign_yy(rhs)
            return
        if lhs[0] == "call" and lhs[1] in ("linitial", "lsecond", "llast"):
            lst = self.coerce(self.ex(lhs[2][0]), "list")
            idx = {"linitial": "0", "lsecond": "1", "llast": "-1"}[lhs[1]]
            self.use(SUPPORT, "list_set")
            self.emit("list_set(%s, %s, %s);" % (lst, idx, self.coerce(self.ex(rhs), "opt")))
            return
        code, rep, struct, loc = self.lvalue_target(lhs)
        v = self.ex(rhs)
        if loc is not None and rep == "obj" and v.rep != "obj":
            raise Retype(loc.name)
        self.emit("%s = %s;" % (code, self.coerce(v, rep, struct)))

    def assign_yy(self, rhs):
        v = self.ex(rhs)
        if self.yy is None:
            raise TransError("$$ assigned without a $$ local")
        if self.yy.rep == "obj" and v.rep != "obj":
            raise Retype("$$")
        self.emit("%s = %s;" % (self.yy.lname, self.coerce(v, self.yy.rep, self.yy.struct)))

    def ereport(self, e):
        _, _, args, line = e
        level = args[0]
        items = []

        def flat(x):
            if x[0] == "comma":
                flat(x[1])
                flat(x[2])
            else:
                items.append(x)
        for a in args[1:]:
            flat(a)
        code = None
        msg = detail = hint = None
        pos = "-1"
        for it in items:
            if it[0] != "call":
                raise TransError("ereport item")
            n = it[1]
            if n == "errcode":
                code = self.ex(it[2][0]).code
            elif n in ("errmsg", "errmsg_internal"):
                msg = self.format(it[2])
            elif n in ("errdetail", "errdetail_internal"):
                detail = self.format(it[2])
            elif n == "errhint":
                hint = self.format(it[2])
            elif n == "parser_errposition":
                pos = self.coerce(self.ex(it[2][0]), "int")
            else:
                raise TransError("ereport item " + n)
        gline = self.rule.action_line + line
        lev = level[1]
        if lev == "ERROR":
            if code is None:
                raise TransError("ereport(ERROR) without errcode")
            self.emit("throw ctx.error(%s, %s, %s, %s, %s, %d);" % (code, msg, detail or '""', hint or '""', pos,
                                                                     gline))
        elif lev in ("WARNING", "NOTICE"):
            self.use("backend.utils.errcodes", "ERRCODE_WARNING")
            self.emit("ctx.notice(\"%s\", %s, %s, %s, %d);" % (lev, code or "ERRCODE_WARNING", msg, pos, gline))
        else:
            raise TransError("ereport level " + lev)

    def out_param_call(self, e):
        _, name, args, line = e

        def target(a):
            if a[0] == "unop" and a[1] == "&":
                return a[2]
            if a == ("id", "NULL"):
                return None
            raise TransError("out parameter of " + name)
        if name == "SplitColQualList":
            q = self.coerce(self.ex(args[0]), "list")
            self.use(SUPPORT, "SplitColQualList")
            tmp = "split%d" % len(self.lines)
            self.emit("let %s = SplitColQualList(%s, ctx);" % (tmp, q))
            for a, f, rep in ((args[1], "constraints", "list"), (args[2], "collClause", "opt")):
                t = target(a)
                code, trep, tstruct, loc = self.lvalue_target(t)
                self.emit("%s = %s;" % (code, self.coerce(V("%s.%s" % (tmp, f), rep, "Node"), trep, tstruct)))
            return
        if name == "processCASbits":
            bits = self.coerce(self.ex(args[0]), "int")
            loc = self.coerce(self.ex(args[1]), "int")
            ctyp = self.coerce(self.ex(args[2]), "str")
            outs = [target(a) for a in args[3:8]]
            self.use(SUPPORT, "processCASbits")
            tmp = "cas%d" % len(self.lines)
            flags = ", ".join("true" if t is not None else "false" for t in outs)
            self.emit("let %s = processCASbits(%s, %s, %s, %s, ctx);" % (tmp, bits, loc, ctyp, flags))
            for t, f in zip(outs, ("deferrable", "initdeferred", "is_enforced", "not_valid", "no_inherit")):
                if t is not None:
                    code, trep, tstruct, l2 = self.lvalue_target(t)
                    if f == "no_inherit":
                        # processCASbits sets *no_inherit only when the bit is given (no default)
                        self.emit("if (%s.no_inherit) { %s = true; }" % (tmp, code))
                    else:
                        self.emit("%s = %s.%s;" % (code, tmp, f))
            return
        if name == "preprocess_pub_all_objtype_list":
            lst = self.coerce(self.ex(args[0]), "list")
            outs = [target(a) for a in args[1:4]]
            cur = []
            for t in outs:
                code, trep, tstruct, l2 = self.lvalue_target(t)
                cur.append((code, trep))
            self.use(SUPPORT, "preprocess_pub_all_objtype_list")
            tmp = "pub%d" % len(self.lines)
            self.emit("let %s = preprocess_pub_all_objtype_list(%s, %s, %s, %s, ctx);" % (
                tmp, lst, cur[0][0], cur[1][0], cur[2][0]))
            for (code, trep), f in zip(cur, ("pubobjects", "all_tables", "all_sequences")):
                self.emit("%s = %s.%s;" % (code, tmp, f))
            return
        raise TransError(name)

    # -- the whole action
    def analyze_locals(self, body):
        """Per C local: assigned after its declaration? dereferenced (->)? tested for NULL?"""
        info = {}
        for node in walk(body):
            if node[0] == "decl":
                for (ct, name, init) in node[1]:
                    info.setdefault(name, {})
            elif node[0] == "assign" and node[2][0] == "id":
                info.setdefault(node[2][1], {})["assigned"] = True
            elif node[0] in ("post", "unop") and node[1] in ("++", "--", "++pre", "--pre") and node[2][0] == "id":
                info.setdefault(node[2][1], {})["assigned"] = True
            elif node[0] == "field" and node[1][0] == "id":
                info.setdefault(node[1][1], {})["deref"] = True
            elif node[0] == "unop" and node[1] == "&" and node[2][0] == "id":
                info.setdefault(node[2][1], {})["assigned"] = True
        # NULL tests: x == NULL, x != NULL, !x, if (x), x ? :, x && ..., x || ...
        def nulltest(x):
            if x[0] == "id":
                info.setdefault(x[1], {})["nulltest"] = True
        for node in walk(body):
            if node[0] == "bin" and node[1] in ("==", "!="):
                if node[3] == ("id", "NULL"):
                    nulltest(node[2])
                if node[2] == ("id", "NULL"):
                    nulltest(node[3])
            elif node[0] == "bin" and node[1] in ("&&", "||"):
                nulltest(node[2])
                nulltest(node[3])
            elif node[0] == "unop" and node[1] == "!":
                nulltest(node[2])
            elif node[0] in ("if", "while", "cond"):
                nulltest(node[1])
        return info

    def translate(self, body):
        self.local_info = self.analyze_locals(body)
        assigns_yy = any(n[0] == "assign" and (n[2] == ("dollar", 0) or (n[2][0] == "field" and n[2][2] == "parsetree"))
                         for n in walk(body))
        top = list(body)
        tail = None
        # The common shape: ...; $$ = expr;  with $$ not used elsewhere: return the value directly.
        if (top and top[-1][0] == "expr" and top[-1][1][0] == "assign" and top[-1][1][1] == "=" and
                (top[-1][1][2] == ("dollar", 0) or (top[-1][1][2][0] == "field" and top[-1][1][2][2] == "parsetree"))):
            others = sum(1 for n in walk(top[:-1]) if n == ("dollar", 0) or
                         (n[0] == "field" and n[2] == "parsetree")) + sum(
                1 for n in walk(top[-1][1][3]) if n == ("dollar", 0))
            if others == 0:
                tail = top.pop()[1][3]
        if tail is None and assigns_yy:
            self.setup_yy(top)
        if tail is None and not assigns_yy and self.lhs_ct is not None and any(
                n == ("dollar", 0) for n in walk(body)):
            # $$ read (bison set it to $1) but never assigned
            self.setup_yy(top)
        self.stmts(top)
        if tail is not None:
            self.emit("return %s;" % self.result(self.ex(tail)))
        elif self.yy is not None:
            self.emit("return %s;" % self.result(V(self.yy.lname, self.yy.rep, self.yy.struct)))
        else:
            if self.rule.rhs:
                self.emit("return rhs[0];")
            else:
                self.use("backend.parser.gram", "GramNode")
                self.emit("return GramNode();")
        return self.lines

    def setup_yy(self, top):
        if self.lhs_ct is None:
            raise TransError("$$ of an untyped nonterminal")
        ct = self.lhs_ct
        loc = Local("$$", "yyval", ct)
        loc.rep = rep_of_ct(ct)
        # first statement assigns $$ with a fresh object: keep it as that class
        first = top[0] if top else None
        if (first is not None and first[0] == "expr" and first[1][0] == "assign" and first[1][1] == "=" and
                first[1][2] == ("dollar", 0) and ct.kind == "node" and "$$" not in self.force_opt):
            v = self.ex(first[1][3])
            if v.rep == "obj":
                loc.rep, loc.struct = "obj", v.struct
                self.yy = loc
                top.pop(0)
                self.emit("var yyval = %s;" % v.code)
                return
        if self.rule.rhs and self.m.tags.get(self.rule.rhs[0].name) and not self.always_assigns(top):
            # bison's default: $$ starts as $1 (when $1 has another type, the value would be garbage)
            v = self.dollar(1)
            try:
                init = self.coerce(v, loc.rep, loc.struct)
            except TransError:
                init = self.default(loc)
        else:
            init = self.default(loc)
        self.yy = loc
        self.emit("var yyval: %s = %s;" % (self.loup_type(loc), init))

    def always_assigns(self, ss):
        for s in ss:
            if self.stmt_assigns(s):
                return True
        return False

    def stmt_assigns(self, s):
        k = s[0]
        if k == "expr":
            e = s[1]
            if e[0] == "assign" and (e[2] == ("dollar", 0) or (e[2][0] == "field" and e[2][2] == "parsetree")):
                return True
            if e[0] == "call" and e[1] in ("ereport", "parser_yyerror") and (
                    e[1] == "parser_yyerror" or e[2][0] == ("id", "ERROR")):
                return True
            return False
        if k == "block":
            return self.always_assigns(s[1])
        if k == "if":
            return s[3] is not None and self.stmt_assigns(s[2]) and self.stmt_assigns(s[3])
        return False

    def result(self, v):
        """`return` value for $$ = v."""
        ct = self.lhs_ct
        if ct is None:
            raise TransError("$$ of an untyped nonterminal")
        self.use(SUPPORT, {"node": "gNode", "list": "gNode", "str": "gStr", "int": "gInt", "bool": "gBool"}[ct.kind])
        if ct.kind in ("node", "list"):
            return "gNode(%s)" % self.coerce(v, "opt" if ct.kind == "node" else "list")
        if ct.kind == "str":
            return "gStr(%s)" % self.coerce(v, "str")
        if ct.kind == "int":
            return "gInt(%s)" % self.coerce(v, "int")
        return "gBool(%s)" % self.coerce(v, "bool")


# Natively (Loup 1.36.0) the object a downcast yields is kept alive only when the cast initialises a `let` / `var`
# or is read through (`(x! as T).field`): assigned to an existing variable, or stored inline (`Some(x as T)`,
# `push(x as T)`, a field or argument), it is freed with its source (status/loup-asks/native-downcast-not-retained.md).
def check_native_safe(lines):
    for line in lines:
        code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', line)
        init = code.lstrip().startswith(("let ", "var "))
        for m in re.finditer(r"\bas [A-Z][A-Za-z_0-9]*", code):
            rest = code[m.end():].lstrip(")")
            if rest.startswith("."):
                continue            # read through
            if init and rest.strip() == ";":
                continue            # the whole initialiser of a let / var
            raise TransError("a downcast stored without a let (not kept alive natively): " + line.strip())


def is_call(src):
    """`src` is one call expression `name(...)` (the parenthesis after the name closes at its end)."""
    m = re.match(r"[A-Za-z_][A-Za-z_0-9]*\(", src)
    if not m:
        return False
    depth = 0
    for i in range(m.end() - 1, len(src)):
        if src[i] == "(":
            depth += 1
        elif src[i] == ")":
            depth -= 1
            if depth == 0:
                return i == len(src) - 1
    return False


CALL_CAST = (re.compile(r"^(\s*)let (\w+) = \((.*)! as ([A-Z][A-Za-z_0-9]*)\);$"),
             re.compile(r"^(\s*)let (\w+) = (.*)! as ([A-Z][A-Za-z_0-9]*);$"))


def hoist_call_casts(lines):
    """`let x = f(...)! as T;` becomes `let x_v = f(...); let x = x_v! as T;`: natively a downcast of a call's
    result never releases that result (status/loup-asks/native-downcast-call-result-leak.md)."""
    out = []
    for line in lines:
        m = None
        for pat in CALL_CAST:
            m = pat.match(line)
            if m:
                break
        if m and is_call(m.group(3)):
            ind, name, src, typ = m.groups()
            out.append("%slet %s_v = %s;" % (ind, name, src))
            out.append("%slet %s = %s_v! as %s;" % (ind, name, name, typ))
        else:
            out.append(line)
    return out


def translate_rule(model, rule):
    """(Loup body lines, imports) of rule's action, or raises TransError."""
    body = cactions.parse_action(rule.action, model.typenames)
    force = set()
    for _ in range(10):
        uses = {}
        a = Action(model, rule, uses, force)
        try:
            lines = hoist_call_casts(a.translate(body))
            check_native_safe(lines)
            return lines, uses
        except Retype as r:
            force.add(r.name)
    raise TransError("retyping did not converge")


# ---------------------------------------------------------------- trivial actions (table driven)

# Kinds of the per-rule table (gram_actions.loup): 0 no action (bison's $$ = $1), 1 a generated function,
# 2 $$ = NULL / NIL / false / 0 (an empty value), 3 $$ = true, 4..12 $$ = $1 .. $9, 13 $$ = list_make1($1),
# 14 $$ = lappend($1, $2), 15 $$ = lappend($1, $3).
K_NONE, K_FUNC, K_EMPTY, K_TRUE, K_COPY1 = 0, 1, 2, 3, 4
K_MAKE1, K_APPEND2, K_APPEND3 = 13, 14, 15
POINTER_KINDS = ("node", "list", "cell")


def trivial_kind(model, rule):
    if rule.action is None:
        return K_NONE
    a = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", rule.action, flags=re.S)).strip()
    if not (a.startswith("{") and a.endswith("}")):
        return None
    a = a[1:-1].strip()
    lt = model.tags.get(rule.lhs.name)
    lk = union_ct(model, lt).kind if lt else None

    def tag_kind(k):
        t = model.tags.get(rule.rhs[k - 1].name) if 0 < k <= len(rule.rhs) else None
        return union_ct(model, t).kind if t else None
    if a in ("$$ = NULL;", "$$ = NIL;") and lk in POINTER_KINDS + ("str",):
        return K_EMPTY
    if a == "$$ = false;" and lk == "bool":
        return K_EMPTY
    if a == "$$ = 0;" and lk == "int":
        return K_EMPTY
    if a == "$$ = true;" and lk == "bool":
        return K_TRUE
    m = re.fullmatch(r"\$\$ = \$(\d);", a)
    if m:
        k = int(m.group(1))
        tk = tag_kind(k)
        same = (lk == tk) or (lk in POINTER_KINDS and tk in POINTER_KINDS)
        if same and lk is not None:
            return K_COPY1 + k - 1
    if a == "$$ = list_make1($1);" and lk == "list" and tag_kind(1) in POINTER_KINDS:
        return K_MAKE1
    if a == "$$ = lappend($1, $2);" and lk == "list" and tag_kind(1) == "list" and tag_kind(2) in POINTER_KINDS:
        return K_APPEND2
    if a == "$$ = lappend($1, $3);" and lk == "list" and tag_kind(1) == "list" and tag_kind(3) in POINTER_KINDS:
        return K_APPEND3
    return None


# ---------------------------------------------------------------- output

HEADER = """@mode(host.dual)

# GENERATED by tools/gram/gen_actions.py from PostgreSQL 19.0 src/backend/parser/gram.y. Do not edit;
# regenerate (and check with --check).
"""

DIGITS = "".join(chr(c) for c in range(35, 127))   # base 92, as gram_tables.loup


def func_name(rule):
    return "r%d_%s" % (rule.number, re.sub(r"\W", "_", rule.lhs.name))


def render_imports(uses, skip=()):
    out = []
    for mod in sorted(uses):
        if mod in skip:
            continue
        names = sorted(uses[mod])
        line = "from %s import (" % mod
        cur = line
        rows = []
        for i, n in enumerate(names):
            piece = n + (", " if i < len(names) - 1 else ");")
            if len(cur) + len(piece) > 118:
                rows.append(cur.rstrip())
                cur = "    "
            cur += piece
        rows.append(cur)
        out.extend(rows)
    return out


def build(model):
    rules = model.g.rules
    kinds = []
    funcs = []          # (rule, lines, uses)
    failures = []
    for r in rules:
        if r.number == 0:
            kinds.append(K_NONE)
            continue
        key = rule_text(r)
        if key in OVERRIDES:
            body, uses = OVERRIDES[key]
            funcs.append((r, ["    " + l if l else "" for l in body.strip("\n").split("\n")], dict(uses), True))
            kinds.append(K_FUNC)
            continue
        k = trivial_kind(model, r)
        if k is not None:
            kinds.append(k)
            continue
        try:
            lines, uses = translate_rule(model, r)
        except (TransError, SyntaxError) as e:
            failures.append((r, str(e)))
            kinds.append(K_FUNC)
            continue
        funcs.append((r, lines, uses, False))
        kinds.append(K_FUNC)
    return kinds, funcs, failures


def emit_modules(model, kinds, funcs):
    files = {}
    groups = [funcs[i:i + RULES_PER_MODULE] for i in range(0, len(funcs), RULES_PER_MODULE)]
    bounds = []
    for gi, group in enumerate(groups, 1):
        uses = {"backend.parser.gram": {"GramNode"}, SUPPORT: {"GramContext"}}
        body = []
        for (r, lines, u, manual) in group:
            for mod, names in u.items():
                uses.setdefault(mod, set()).update(names)
            body.append("")
            body.append("# gram.y:%d%s  %s" % (r.action_line or r.line, " (hand-written: action_overrides.py)" if manual
                                              else "", rule_text(r)))
            body.append("safe func %s(rhs: list[GramNode], at: list[int], lloc: int, ctx: GramContext): GramNode {"
                        % func_name(r))
            body.extend(lines)
            body.append("}")
        lo, hi = group[0][0].number, group[-1][0].number
        bounds.append((gi, lo, hi))
        disp = ["", "## The actions of rules %d .. %d (bison's numbering) that are not table driven." % (lo, hi),
                "pub safe func reduce%d(rule: int, rhs: list[GramNode], at: list[int], lloc: int, ctx: GramContext): "
                "GramNode {" % gi]
        disp.extend(dispatch_tree([r for (r, _, _, _) in group], 1))
        disp.append("    throw Exception(\"gram_actions_%d: no action for rule \" + rule.to_string());" % gi)
        disp.append("}")
        head = HEADER + "# The actions of gram.y rules %d .. %d: one function per rule, named r<rule>_<lhs>, with the\n" \
                        "# rule's gram.y line (see gen_actions.py for the value representation).\n\n" % (lo, hi)
        text = head + "\n".join(render_imports(uses)) + "\n" + "\n".join(disp) + "\n" + "\n".join(body) + "\n"
        files["gram_actions_%d.loup" % gi] = text
    files["gram_actions.loup"] = emit_main(model, kinds, bounds)
    return files


def dispatch_tree(rules, depth):
    ind = "    " * depth
    if len(rules) <= 4:
        out = []
        for r in rules:
            out.append("%sif (rule == %d) { return %s(rhs, at, lloc, ctx); }" % (ind, r.number, func_name(r)))
        return out
    mid = len(rules) // 2
    out = ["%sif (rule < %d) {" % (ind, rules[mid].number)]
    out.extend(dispatch_tree(rules[:mid], depth + 1))
    out.append("%s} else {" % ind)
    out.extend(dispatch_tree(rules[mid:], depth + 1))
    out.append("%s}" % ind)
    return out


def emit_main(model, kinds, bounds):
    table = "".join(DIGITS[k] for k in kinds)
    mods = ["from backend.parser.gram_actions_%d import (reduce%d);" % (gi, gi) for (gi, _, _) in bounds]
    disp = []
    for gi, lo, hi in bounds:
        disp.append("        if (rule <= %d) { return reduce%d(rule, rhs, at, lloc, ctx); }" % (hi, gi))
    text = HEADER + """# NodeActions: the semantic actions of gram.y, building raw parse trees (bison's YYSTYPE is GramNode, see
# gen_actions.py). The actions of most rules are generated functions in gram_actions_<n>.loup; the trivial ones
# are table driven here (ACTION_KIND: one base-92 digit per rule, bison's numbering):
#   0 no action ($$ = $1, as bison does), 1 a generated function, 2 $$ = NULL / NIL / false / 0, 3 $$ = true,
#   4 .. 12 $$ = $1 .. $9, 13 $$ = list_make1($1), 14 $$ = lappend($1, $2), 15 $$ = lappend($1, $3).

from backend.parser.gram import (GramActions, GramNode);
from backend.parser.gram_support import (GramContext, gNode, gBool, asList, list_make1, gram_lappend);
from backend.parser.parser import (BaseScanner);
from backend.parser.scan import (CoreToken);
""" + "\n".join(mods) + """

const ACTION_KIND: string = "%s";

## The kind of rule's action (see above).
pub func actionKind(rule: int): int {
    return ACTION_KIND.byteAt(rule) - 35;
}

## The GramActions that build upstream's raw parse trees: a token's value is its yylval (core_YYSTYPE: `str`
## holds the keyword or the string value, `ival` the integer), a reduction's value is $$ of the rule's action.
pub class NodeActions : GramActions {
    pub let ctx: GramContext;

    pub func constructor() {
        super();
        self.ctx = GramContext();
    }

    override pub modifier func begin(scanner: BaseScanner): void {
        let c = self.ctx;
        safe { c.scanner = Some(scanner); }
    }

    override pub modifier func noteToken(tok: CoreToken): void {
        let c = self.ctx;
        safe { c.lastToken = tok; }
    }

    override pub modifier func shift(tok: CoreToken, symbol: int): GramNode {
        let g = GramNode();
        safe {
            g.location = tok.location;
            g.ival = tok.ival;
            if (tok.keyword != "") {
                g.str = Some(tok.keyword);
            } else {
                g.str = Some(tok.str);
            }
        }
        return g;
    }

    override pub func passedValue(rule: int): int {
        let kind = actionKind(rule);
        if (kind == 0) { return 0; }
        if (kind >= 4 and kind <= 12) { return kind - 4; }
        return -1;
    }

    override pub safe modifier func reduce(rule: int, values: list[GramNode], locations: list[int], location: int): GramNode {
        let kind = actionKind(rule);
        if (kind == 0) {
            if (values.length() > 0) { return values[0]; }
            return GramNode();
        }
        if (kind == 2) { return GramNode(); }
        if (kind == 3) {
            return gBool(true);
        }
        if (kind >= 4 and kind <= 12) { return values[kind - 4]; }
        if (kind == 13) {
            let one = list_make1(values[0].node);
            return gNode(one);
        }
        if (kind == 14) {
            let l = gram_lappend(asList(values[0].node), values[1].node);
            return gNode(l);
        }
        if (kind == 15) {
            let l = gram_lappend(asList(values[0].node), values[2].node);
            return gNode(l);
        }
        return self.generated(rule, values, locations, location);
    }

    safe func generated(rule: int, rhs: list[GramNode], at: list[int], lloc: int): GramNode {
        let ctx = self.ctx;
%s
        throw Exception("gram_actions: no action for rule " + rule.to_string());
    }
}
""" % (table.replace("\\", "\\\\").replace('"', '\\"'), "\n".join(disp))
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--fail-list", action="store_true", help="list the rules the translator cannot handle")
    args = ap.parse_args()
    model = Model()
    kinds, funcs, failures = build(model)
    if args.stats or args.fail_list:
        counts = {}
        for k in kinds[1:]:
            counts[k] = counts.get(k, 0) + 1
        print("rules: %d; table driven: %d (no action %d); generated functions: %d (hand-written overrides %d); "
              "untranslated: %d" % (len(kinds) - 1, sum(v for k, v in counts.items() if k != K_FUNC),
                                    counts.get(K_NONE, 0), len(funcs) - sum(1 for f in funcs if f[3]),
                                    sum(1 for f in funcs if f[3]), len(failures)))
        if args.fail_list:
            reasons = {}
            for r, why in failures:
                reasons.setdefault(why, []).append(r)
            for why, rs in sorted(reasons.items(), key=lambda kv: -len(kv[1])):
                print("%4d  %s   e.g. gram.y:%d %s" % (len(rs), why, rs[0].action_line, rule_text(rs[0])))
        return
    if failures:
        for r, why in failures[:50]:
            print("gram.y:%d %s: %s" % (r.action_line, rule_text(r), why))
        sys.exit("gen_actions: %d actions not translated (add them to action_overrides.py)" % len(failures))
    files = emit_modules(model, kinds, funcs)
    stale = []
    for name, text in sorted(files.items()):
        path = os.path.join(OUT, name)
        old = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = f.read()
        if old != text:
            stale.append(name)
            if not args.check:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
    existing = [n for n in os.listdir(OUT) if re.fullmatch(r"gram_actions_\d+\.loup", n) and n not in files]
    for n in existing:
        stale.append(n + " (obsolete)")
        if not args.check:
            os.remove(os.path.join(OUT, n))
    if args.check:
        if stale:
            sys.exit("gen_actions: stale: " + ", ".join(stale))
        print("gen_actions: up to date (%d files)" % len(files))
    else:
        print("gen_actions: wrote %d of %d files" % (len(stale), len(files)))


if __name__ == "__main__":
    main()
