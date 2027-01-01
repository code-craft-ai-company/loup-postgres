# The module _ast: the classes of Python's syntax trees, and trees made of what the interpreter's parser gives.

from _loup import tree as _tree

PyCF_ONLY_AST = 1024
PyCF_TYPE_COMMENTS = 4096
PyCF_ALLOW_TOP_LEVEL_AWAIT = 8192


class AST:
    __module__ = 'ast'
    _fields = ()
    _attributes = ()
    __match_args__ = ()

    def __init__(self, *args, **kwargs):
        fields = self._fields
        if len(args) > len(fields):
            raise TypeError('%s constructor takes at most %d positional argument%s' % (
                type(self).__name__, len(fields), '' if len(fields) == 1 else 's'))
        for name, v in zip(fields, args):
            setattr(self, name, v)
        for name, v in kwargs.items():
            if name in fields[:len(args)]:
                raise TypeError("%s got multiple values for argument '%s'" % (type(self).__name__, name))
            setattr(self, name, v)

    def __reduce__(self):
        return type(self), (), self.__dict__


_place = ('lineno', 'col_offset', 'end_lineno', 'end_col_offset')


def _classes():
    # name, base, fields, fields that may be missing
    for line in """
mod AST - -
Module mod body,type_ignores -
Interactive mod body -
Expression mod body -
FunctionType mod argtypes,returns -
stmt AST - -
FunctionDef stmt name,args,body,decorator_list,returns,type_comment,type_params returns,type_comment
AsyncFunctionDef stmt name,args,body,decorator_list,returns,type_comment,type_params returns,type_comment
ClassDef stmt name,bases,keywords,body,decorator_list,type_params -
Return stmt value value
Delete stmt targets -
Assign stmt targets,value,type_comment type_comment
TypeAlias stmt name,type_params,value -
AugAssign stmt target,op,value -
AnnAssign stmt target,annotation,value,simple value
For stmt target,iter,body,orelse,type_comment type_comment
AsyncFor stmt target,iter,body,orelse,type_comment type_comment
While stmt test,body,orelse -
If stmt test,body,orelse -
With stmt items,body,type_comment type_comment
AsyncWith stmt items,body,type_comment type_comment
Match stmt subject,cases -
Raise stmt exc,cause exc,cause
Try stmt body,handlers,orelse,finalbody -
TryStar stmt body,handlers,orelse,finalbody -
Assert stmt test,msg msg
Import stmt names -
ImportFrom stmt module,names,level module,level
Global stmt names -
Nonlocal stmt names -
Expr stmt value -
Pass stmt - -
Break stmt - -
Continue stmt - -
expr AST - -
BoolOp expr op,values -
NamedExpr expr target,value -
BinOp expr left,op,right -
UnaryOp expr op,operand -
Lambda expr args,body -
IfExp expr test,body,orelse -
Dict expr keys,values -
Set expr elts -
ListComp expr elt,generators -
SetComp expr elt,generators -
DictComp expr key,value,generators -
GeneratorExp expr elt,generators -
Await expr value -
Yield expr value value
YieldFrom expr value -
Compare expr left,ops,comparators -
Call expr func,args,keywords -
FormattedValue expr value,conversion,format_spec format_spec
JoinedStr expr values -
Constant expr value,kind kind
Attribute expr value,attr,ctx -
Subscript expr value,slice,ctx -
Starred expr value,ctx -
Name expr id,ctx -
List expr elts,ctx -
Tuple expr elts,ctx -
Slice expr lower,upper,step lower,upper,step
expr_context AST - -
Load expr_context - -
Store expr_context - -
Del expr_context - -
boolop AST - -
And boolop - -
Or boolop - -
operator AST - -
Add operator - -
Sub operator - -
Mult operator - -
MatMult operator - -
Div operator - -
Mod operator - -
Pow operator - -
LShift operator - -
RShift operator - -
BitOr operator - -
BitXor operator - -
BitAnd operator - -
FloorDiv operator - -
unaryop AST - -
Invert unaryop - -
Not unaryop - -
UAdd unaryop - -
USub unaryop - -
cmpop AST - -
Eq cmpop - -
NotEq cmpop - -
Lt cmpop - -
LtE cmpop - -
Gt cmpop - -
GtE cmpop - -
Is cmpop - -
IsNot cmpop - -
In cmpop - -
NotIn cmpop - -
comprehension AST target,iter,ifs,is_async -
excepthandler AST - -
ExceptHandler excepthandler type,name,body type,name
arguments AST posonlyargs,args,vararg,kwonlyargs,kw_defaults,kwarg,defaults vararg,kwarg
arg AST arg,annotation,type_comment annotation,type_comment
keyword AST arg,value arg
alias AST name,asname asname
withitem AST context_expr,optional_vars optional_vars
match_case AST pattern,guard,body guard
pattern AST - -
MatchValue pattern value -
MatchSingleton pattern value -
MatchSequence pattern patterns -
MatchMapping pattern keys,patterns,rest rest
MatchClass pattern cls,patterns,kwd_attrs,kwd_patterns -
MatchStar pattern name name
MatchAs pattern pattern,name pattern,name
MatchOr pattern patterns -
type_ignore AST - -
TypeIgnore type_ignore lineno,tag -
type_param AST - -
TypeVar type_param name,bound bound
ParamSpec type_param name -
TypeVarTuple type_param name -
""".split('\n'):
        if not line:
            continue
        name, base, fields, optional = line.split()
        d = {'__module__': 'ast', '__match_args__': (), '_fields': ()}
        if fields != '-':
            d['_fields'] = d['__match_args__'] = tuple(fields.split(','))
        if name in ('stmt', 'expr', 'excepthandler', 'pattern', 'type_param', 'arg', 'keyword', 'alias'):
            d['_attributes'] = _place
            d['end_lineno'] = d['end_col_offset'] = None
        if optional != '-':
            d.update(dict.fromkeys(optional.split(',')))
        globals()[name] = type(name, (globals()[base],), d)


_classes()
_ops = Add(), Sub(), Mult(), Div(), FloorDiv(), Mod(), Pow(), LShift(), RShift(), BitAnd(), BitOr(), BitXor(), MatMult()
_cmps = Lt(), LtE(), Eq(), NotEq(), Gt(), GtE(), In(), NotIn(), Is(), IsNot()
_unaries = USub(), UAdd(), Invert()
_not, _and, _or = Not(), And(), Or()
_load, _store, _del = Load(), Store(), Del()


# What _loup.tree() gives for a node: (kind, line, column, i, s, t, v, a, b, c, d, kids, more, names); see py_ast.loup.

def _at(node, n):
    node.lineno = node.end_lineno = n[1]
    node.col_offset = node.end_col_offset = max(n[2], 0)
    return node


def _all(nodes, ctx=_load):
    return [_expr(x, ctx) for x in nodes]


def _opt(n, ctx=_load):
    return None if n is None else _expr(n, ctx)


def _keywords(nodes):
    return [_at(keyword(x[4] or None, _expr(x[7])), x) for x in nodes]


def _generators(nodes):
    return [comprehension(_expr(x[7], _store), _expr(x[8]), _all(x[11]), x[3]) for x in nodes]


def _args(n):
    r = arguments([], [], None, [], [], None, [])
    if n is None:
        return r
    for x in n[11]:
        v = _at(arg(x[4], _opt(x[7])), x)
        kind = x[3]
        if kind == 2:
            r.vararg = v
        elif kind == 4:
            r.kwarg = v
        elif kind == 3:
            r.kwonlyargs.append(v)
            r.kw_defaults.append(_opt(x[8]))
        else:
            (r.args if kind else r.posonlyargs).append(v)
            if x[8] is not None:
                r.defaults.append(_expr(x[8]))
    return r


def _expr(n, ctx=_load):
    return _at(_exprs[n[0]](n, ctx), n)


def _pairs(n, ctx):
    keys, values = [], []
    for k, v in zip(n[11], n[12]):
        keys.append(None if k[0] == 29 else _expr(k))
        values.append(_expr(v))
    return Dict(keys, values)


def _joined(n, spec=False):
    values = _all(n[11])
    if spec and values and isinstance(values[-1], FormattedValue):
        values.append(Constant(''))
    return JoinedStr(values)


def _spec(n):
    if n is None:
        return None
    return _at(_joined(n, True), n) if n[0] == 31 else _expr(n)


_exprs = {
    1: lambda n, c: Constant(n[6]),
    2: lambda n, c: Name(n[4], c),
    3: lambda n, c: Tuple(_all(n[11], c), c),
    4: lambda n, c: List(_all(n[11], c), c),
    5: lambda n, c: Set(_all(n[11])),
    6: _pairs,
    7: lambda n, c: BinOp(_expr(n[7]), _ops[n[3]], _expr(n[8])),
    8: lambda n, c: UnaryOp(_unaries[n[3]], _expr(n[7])),
    9: lambda n, c: UnaryOp(_not, _expr(n[7])),
    10: lambda n, c: BoolOp(_and, _all(n[11])),
    11: lambda n, c: BoolOp(_or, _all(n[11])),
    12: lambda n, c: Compare(_expr(n[7]), [_cmps[x[3]] for x in n[11]], [_expr(x[7]) for x in n[11]]),
    14: lambda n, c: Call(_expr(n[7]), _all(n[11]), _keywords(n[12])),
    16: lambda n, c: Attribute(_expr(n[7]), n[4], c),
    17: lambda n, c: Subscript(_expr(n[7]), _expr(n[8]), c),
    18: lambda n, c: Slice(_opt(n[7]), _opt(n[8]), _opt(n[9])),
    19: lambda n, c: Lambda(_args(n[10]), _expr(n[7])),
    20: lambda n, c: IfExp(_expr(n[7]), _expr(n[8]), _expr(n[9])),
    21: lambda n, c: ListComp(_expr(n[7]), _generators(n[11])),
    22: lambda n, c: SetComp(_expr(n[7]), _generators(n[11])),
    23: lambda n, c: GeneratorExp(_expr(n[7]), _generators(n[11])),
    24: lambda n, c: DictComp(_expr(n[7]), _expr(n[8]), _generators(n[11])),
    26: lambda n, c: Yield(_opt(n[7])),
    27: lambda n, c: YieldFrom(_expr(n[7])),
    28: lambda n, c: Await(_expr(n[7])),
    29: lambda n, c: Starred(_expr(n[7], c), c),
    30: lambda n, c: NamedExpr(_expr(n[7], _store), _expr(n[8])),
    31: lambda n, c: _joined(n),
    32: lambda n, c: FormattedValue(_expr(n[7]), n[3] or -1, _spec(n[8])),
}


def _body(n):
    return [] if n is None else [_stmt(x) for x in n[11]]


def _stmt(n):
    return _at(_stmts[n[0]](n), n)


def _items(nodes):
    return [withitem(_expr(x[7]), _opt(x[8], _store)) for x in nodes]


def _handlers(nodes):
    return [_at(ExceptHandler(_opt(x[7]), x[4] or None, _body(x[8])), x) for x in nodes]


def _aliases(nodes):
    return [_at(alias(x[4], x[5] or None), x) for x in nodes]


def _params(n):
    return [_at((TypeVar(x[4], _opt(x[7])) if x[3] == 0 else (TypeVarTuple if x[3] == 1 else ParamSpec)(x[4])), x)
            for x in n[14]]


_stmts = {
    40: lambda n: Expr(_expr(n[7])),
    41: lambda n: Assign(_all(n[11], _store), _expr(n[7])),
    42: lambda n: AugAssign(_expr(n[7], _store), _ops[n[3]], _expr(n[8])),
    43: lambda n: AnnAssign(_expr(n[7], _store), _expr(n[8]), _opt(n[9]), n[3]),
    44: lambda n: Delete(_all(n[11], _del)),
    45: lambda n: Pass(),
    46: lambda n: Break(),
    47: lambda n: Continue(),
    48: lambda n: Return(_opt(n[7])),
    49: lambda n: Raise(_opt(n[7]), _opt(n[8])),
    50: lambda n: Global(n[13]),
    51: lambda n: Nonlocal(n[13]),
    52: lambda n: Import(_aliases(n[11])),
    53: lambda n: ImportFrom(n[4] or None, _aliases(n[11]), n[3]),
    55: lambda n: Assert(_expr(n[7]), _opt(n[8])),
    57: lambda n: If(_expr(n[7]), _body(n[8]), _body(n[9])),
    58: lambda n: While(_expr(n[7]), _body(n[8]), _body(n[9])),
    59: lambda n: (AsyncFor if n[3] else For)(_expr(n[7], _store), _expr(n[8]), _body(n[9]), _body(n[10])),
    60: lambda n: (TryStar if n[3] else Try)(_body(n[7]), _handlers(n[11]), _body(n[8]), _body(n[9])),
    62: lambda n: (AsyncWith if n[3] else With)(_items(n[11]), _body(n[7])),
    64: lambda n: (AsyncFunctionDef if n[3] else FunctionDef)(
        n[4], _args(n[10]), _body(n[7]), _all(n[11]), _opt(n[8]), None, _params(n)),
    65: lambda n: ClassDef(n[4], _all(n[11]), _keywords(n[12]), _body(n[7]), _all(n[10][11]) if n[10] else [], _params(n)),
    66: lambda n: Match(_expr(n[7]), [match_case(_pattern(x[7]), _opt(x[8]), _body(x[9])) for x in n[11]]),
    68: lambda n: TypeAlias(_at(Name(n[4], _store), n), _params(n), _expr(n[7])),
}


def _pattern(n):
    return _at(_patterns[n[0]](n), n)


_patterns = {
    80: lambda n: MatchValue(_expr(n[7])),
    81: lambda n: MatchSingleton(n[7][6]),
    82: lambda n: MatchSequence([_pattern(x) for x in n[11]]),
    83: lambda n: MatchStar(n[4] or None),
    84: lambda n: MatchMapping(_all(n[11]), [_pattern(x) for x in n[12]], n[4] or None),
    85: lambda n: MatchClass(_expr(n[7]), [_pattern(x) for x in n[11]], [x[4] for x in n[12]],
                             [_pattern(x[7]) for x in n[12]]),
    86: lambda n: MatchAs(n[7] and _pattern(n[7]), n[4] or None),
    87: lambda n: MatchOr([_pattern(x) for x in n[11]]),
}


def _parse(source, file, mode):
    """The tree of a program; compile() with PyCF_ONLY_AST."""
    n = _tree(source, file, mode)
    if mode == 'eval':
        return Expression(_expr(n))
    return Interactive(_body(n)) if mode == 'single' else Module(_body(n), [])


def _source(tree, mode):
    """The text of a tree, for compile()."""
    import ast
    want = {'exec': Module, 'eval': Expression, 'single': Interactive}[mode]
    if not isinstance(tree, want):
        raise TypeError('expected %s node, got %s' % (want.__name__, type(tree).__name__))
    if mode == 'single':
        tree = Module(tree.body, [])
    return ast.unparse(tree)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
