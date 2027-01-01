import collections, sys
# generators, closures, scopes
def g():
    try:
        x = yield 1
        print('got', x)
        yield from (i * 2 for i in range(2))
        return 'end'
    finally: print('closed')
i = g(); print(next(i), i.send('a'), next(i))
try: next(i)
except StopIteration as e: print(e.value)
i = g(); next(i); i.close()
def h():
    while True:
        try: yield
        except ValueError as e: print('caught', e)
j = h(); next(j); j.throw(ValueError('v')); j.close()
try: next(j)
except StopIteration: print('done')
%%%
class M(type):
    def __new__(m, n, b, d, **k): print('new', n, k); return super().__new__(m, n, b, d)
    def __init__(c, n, b, d, **k): print('init', n); super().__init__(n, b, d)
    def __call__(c, *a): print('call', a); return super().__call__(*a)
    @classmethod
    def __prepare__(m, n, b, **k): print('prepare', n, k); return {}
class A(metaclass=M, flag=1):
    def __init_subclass__(cls, **k): print('sub', cls.__name__, k)
    def __set_name__(s, o, n): print('name', n)
class B(A, z=3): x = 5
print(B(), type(B), B.__mro__) if False else print(type(B), B.__mro__)
class D:
    def __get__(s, o, t): return 'got' if o else s
    def __set__(s, o, v): print('set', v)
    def __delete__(s, o): print('del')
    def __set_name__(s, o, n): print('name', o.__name__, n)
class E: d = D()
e = E(); print(e.d); e.d = 3; del e.d
%%%
def f(a, b=2, /, c=3, *args, d, e=5, **kw): return a, b, c, args, d, e, kw
print(f(1, d=4), f(1, 2, 3, 4, 5, d=6, z=7), f(*[1, 2], **{'d': 3, 'q': 4}))
for c in ("f()", "f(1)", "f(1, d=1, a=2, b=3)", "f(1, 2, c=3, d=4, **{'d': 5})", "(lambda x: x)(1, 2)", "(lambda: 0)(1)", "(lambda *, k: k)()", "len()", "len(1, 2)", "int(x=1)", "sorted()", "print(foo=1)", "[].append()", "''.join(1)", "{}.get()", "abs('a')", "ord('ab')", "chr(-1)", "range()", "iter(1)", "next(1)", "isinstance(1, 2)", "1 + 'a'", "'a' + 1", "[] + ()", "1 < 'a'", "None.x", "(1).foo", "[][0]", "{}['k']", "(1,)[5]", "'abc'['a']", "undefined", "1/0", "1//0", "1%0", "1.0/0", "0**-1", "int('x')", "float('x')", "int('1', 99)", "[1, 2].index(3)", "[].pop()", "{}.popitem()", "set().pop()", "{1}.remove(2)", "a, b = 1" if 0 else "max([])", "sum(['a'])", "divmod(1, 0)", "round('a')", "hash([])", "{[]: 1}", "5()", "'%d' % 'a'", "'%s %s' % 1", "'%q' % 1", "'{}'.format()", "'{a}'.format()", "format(1, 'z')", "'a' * 'b'", "-'a'", "~1.5", "1 @ 2", "b'a' + 'a'", "bytes([300])", "bytearray(-1)", "'a'.encode('ascii', 1)", "1 if 1 else 0 in 5", "1 in 5", "object().x", "type('X', (1,), {})", "super()", "open(1.5)", "slice(1)[0]", "complex('a')", "memoryview(1)", "'x'.center()", "zip(1)", "list(map(int, ['a']))", "__import__('nope')", "exec('x = ')", "eval('1 +')", "reversed({1})", "enumerate()", "bin('a')", "pow(2, -1, 4)", "pow(2, 3, 0)", "1 << -1", "(1).to_bytes(0, 'big')", "(300).to_bytes(1, 'big')", "int.from_bytes('a', 'big')", "'a'.replace('b')", "[3, 'a'].sort()", "getattr(1, 'x')", "setattr(1, 'x', 2)", "delattr(1, 'x')", "vars(1)", "dict([1])", "dict([(1, 2, 3)])", "{}.update(1)", "{**1}", "[*1]", "f(**1)", "f(*1)"):
    try: print(c, '->', eval(c))
    except Exception as e: print(c, '->', type(e).__name__, e)
%%%
for s in ("a b", "x = ", "if 1:\npass", "def f(:", "1 = 2", "f() = 1", "a + 1 = 2", "(", ")", "[1, 2", "{1: }", "'abc", '"""abc', "return 1", "yield 1", "break", "continue", "for x in y: pass\n  z", "class", "import", "from x import", "def f(a, a): pass", "def f(a=1, b): pass", "f(a=1, 2)", "f(**a, *b)", "x = 1 +", "print 'a'", "exec 'a'", "lambda x=: 1", "nonlocal x", "def f():\n  global x\n  x = 1\n  nonlocal x", "def f():\n  x = 1\n  global x", "del f()", "del 1", "a, b += 1", "with a as 1: pass", "try: pass", "try: pass\nexcept: pass\nexcept A: pass", "@a\nx = 1", "0777", "1__0", "0x", "1_", "1a", "$", "a ? b", "a && b", "!a", "a = b = ", "assert", "raise a from", "async x", "await x", "[x for x in 1, 2]", "{a for a in b, c}", "f'{a'", "f'{}'", "f'{a!x}'", "f'}'", "'\\x1'", "'\\u12'", "b'é'", "x: int: 3", "if x = 1: pass", "while x = 1: pass", "None = 1", "def None(): pass", "True = 1", "import a.b as c.d", "from . import *; x", "def f(): from a import *", "else: pass", "elif x: pass", "\tif 1:\n        x", "if 1:\n\tx\n        y", "  x", "a\\b", "(a, b): int = 1", "[a]: int", "*a", "*a = 1", "a = *b", "print(*a, b=1, *c, 2)", "match x:\n  case 1: pass\n  case a | b: pass", "x = {1, **a}", "x = {'a': 1, *b}", "(yield) = 1", "def f(*): pass", "def f(*, **k): pass", "def f(/, a): pass", "f(a for a in b, c)", "a.1", "1.a", "a..b", "class A: return", "__debug__ = 1", "x = (1 for 1 in 2)", "a not b", "is a"):
    try: compile(s, 'f', 'exec'); print(repr(s), 'OK')
    except SyntaxError as e: print(repr(s), type(e).__name__, e.msg, e.lineno, e.offset)
%%%
print('%5d|%-5d|%05d|%+d|% d|%x|%X|%#x|%o|%#o|%e|%.2e|%g|%G|%f|%.3f|%c|%c|%r|%a|%s|%%' % (42, 42, 42, 42, 42, 255, 255, 255, 8, 8, 1.5, 1234.5, 1e10, 1e-10, 1.5, 2.0005, 'a', 98, 'x', 'é', None))
print('%(a)s %(b)05.1f %*d %.*f' % {'a': 1, 'b': 2} if 0 else '%*d|%.*f|%-*d|' % (5, 1, 2, 3.14159, 4, 7))
for v, fs in ((42, ('d', '5', '<5', '>5', '^5', '=+5', '05', '+', ' ', ',', '_', 'b', '#b', 'o', 'x', '#X', 'e', '.2f', '%', 'c', 'n', '*^9', '08,')), (-1234567.891, ('', '.2f', ',.1f', 'e', '.3g', 'g', '%', '015.2f', '_', '+.0f', '#.0f', 'n', '.10', 'z.1f')), ('abc', ('5', '>5', '^6', '.2', '*<5', 's', '-^7.1')), (1e100, ('', 'f', 'g', ',')), (0.1, ('.20f', 'r<5' if 0 else '', '.0%', '.1e')), (1 + 2j, ('', '.1f', '>10')), (True, ('', 'd', '5')), (10 ** 30, (',', 'x', 'e', '_d')), (float('nan'), ('', '5', 'f', 'F')), (float('-inf'), ('', '08', 'e'))):
    for f in fs: print(repr(v), f, '|' + format(v, f) + '|')
for v, f in ((1, 's'), ('a', 'd'), (1.5, 'd'), (1, '.2d'), ('a', '+'), ('a', ','), (1, 'zz'), (1, ',n'), (1, ',_'), ([], 'x'), (1, '5c,'), (-1, 'c')):
    try: print(format(v, f))
    except Exception as e: print(type(e).__name__, e)
x = 3.14159; w = 10; n = 'q'
print(f'{x:.2f} {x:{w}.3f} {n!r:>5} {x=} {x = :.1f} {{}} {"a" "b"} {n.upper()}', f'{1:{"0"}{5}}', f'{ {1: 2}[1] }', f"{'nested ' + f'{n}'}", rf'\{n}')
print('{0} {1} {0} {a[0]} {b.real} {c!r:>4}'.format(1, 2, a=[9], b=5, c='z'), '{:{}}|{:>{w}}'.format(1, 5, 2, w=4), '{{}}'.format())
%%%
class V:
    def __init__(s, v): s.v = v
    def __repr__(s): return f'V({s.v})'
    def __add__(s, o): return V(s.v + (o.v if isinstance(o, V) else o))
    __radd__ = __add__
    def __iadd__(s, o): s.v += 100; return s
    def __eq__(s, o): return isinstance(o, V) and s.v == o.v
    def __hash__(s): return hash(s.v)
    def __lt__(s, o): return s.v < o.v
    def __getitem__(s, k): return k
    def __call__(s, *a, **k): return a, k
    def __contains__(s, x): return x == s.v
    def __len__(s): return 3
    def __bool__(s): return False
    def __enter__(s): print('enter'); return s
    def __exit__(s, *e): print('exit', e[0]); return True
    def __iter__(s): yield from range(s.v)
    def __getattr__(s, n): return 'attr ' + n
    def __neg__(s): return V(-s.v)
    def __index__(s): return s.v
    def __format__(s, f): return 'F' + f
    def __matmul__(s, o): return 'mat'
    def __divmod__(s, o): return 'dm'
    def __pow__(s, o, m=None): return o, m
    def __round__(s, n=None): return 'r', n
    def __reversed__(s): return iter('rev')
    def __missing__(s, k): return 0
v = V(2); print(v + 1, 1 + v, v + v, v == V(2), v != V(2), v < V(3), sorted([V(3), V(1)]), v[1:2, ::3, ...], v(1, a=2), 2 in v, len(v), bool(v), list(v), v.foo, -v, [5, 6, 7][v], f'{v:x}', v @ 1, divmod(v, 1), pow(v, 2, 3), v ** 4, round(v), round(v, 1), list(reversed(v)), {v: 1}[V(2)], hex(v), sum([v, v], V(0)))
v += 1; print(v)
with v as q: raise KeyError
with V(1), V(2): print('in')
%%%
def trace():
    try:
        try: 1 / 0
        except ZeroDivisionError as e: raise ValueError('x') from e
    except ValueError as e: return e
e = trace(); print(repr(e), repr(e.__cause__), repr(e.__context__), e.__suppress_context__, e.args)
class MyE(Exception):
    def __init__(s, a, b): super().__init__(a, b); s.a = a
    def __str__(s): return 'my ' + str(s.a)
try: raise MyE(1, 2)
except MyE as x: print(x, repr(x), x.args)
try: raise ExceptionGroup('g', [ValueError(1), TypeError(2), ExceptionGroup('h', [ValueError(3)])])
except* ValueError as g: print(repr(g))
except* TypeError as g: print(repr(g))
def f():
    for i in range(3):
        try:
            if i == 1: continue
            if i == 2: return 'r'
        finally: print('f', i)
print(f())
def g():
    try: return 1
    finally: return 2
print(g())
e = ValueError('a'); e.add_note('n'); print(e.__notes__, e.with_traceback(None) is e)
try: raise
except RuntimeError as x: print(x)
try: assert 0, 'msg'
except AssertionError as x: print(x)
try: raise 5
except TypeError as x: print(x)
print(OSError(2, 'No', 'f'), repr(OSError(2, 'No')), type(OSError(2, 'x')), KeyError('a'), UnicodeDecodeError('utf-8', b'a\xff', 1, 2, 'bad'), SystemExit(3).code, StopIteration(4).value)
%%%
m = {'a': 1, 'b': [1, 2, {'c': 3}], 'k': (1, 2)}
def t(x):
    match x:
        case 0 | 1: return 'small'
        case int(n) if n > 100: return f'big {n}'
        case int(): return 'int'
        case str() as s: return 'str ' + s
        case []: return 'empty'
        case [a]: return f'one {a}'
        case [a, *r]: return f'list {a} {r}'
        case {'a': a, **rest}: return f'map {a} {rest}'
        case float(real=r): return f'f {r}'
        case None: return 'none'
        case complex(real=r, imag=i): return f'c {r} {i}'
        case _: return '?'
for x in (0, 1, 5, 500, 'q', [], [1], (1, 2, 3), m, 2.5, None, 1j, {1}, b'ab', {}): print(t(x))
class P:
    __match_args__ = ('x', 'y')
    def __init__(s, x, y): s.x, s.y = x, y
match P(1, [2, 3]):
    case P(0, _): print('no')
    case P(x, [y, z]): print(x, y, z)
%%%
s = 'Hello, Wörld! ß ǆ ﬁ İ'
print(s.upper(), s.lower(), s.title(), s.swapcase(), s.casefold(), s.capitalize(), len(s), s.encode(), s[::-1], s.find('W'), s.partition(', '), s.rpartition(' '), s.split(), s.rsplit(' ', 1), s.center(30, '*'), s.zfill(30))
print('a,b,,c'.split(','), ' a  b '.split(), ' a  b '.split(' '), 'a\nb\r\nc\x0bd\u2028e'.splitlines(), 'a\nb'.splitlines(True), 'abc'.translate({97: 'X', 98: None}), str.maketrans('ab', 'xy', 'z'), 'aXbX'.replace('X', '-', 1), 'tab\tx'.expandtabs(4), 'abcabc'.count('bc'), 'abc'.startswith(('x', 'ab')), 'x'.join(['a', 'b']), 'www.x.com'.strip('w.'), 'abc'.removeprefix('a').removesuffix('c'))
print('12'.isdigit(), '²'.isdigit(), '²'.isdecimal(), '½'.isnumeric(), 'aB'.isalpha(), 'a1'.isalnum(), 'if'.isidentifier(), ' \n'.isspace(), 'Ab Cd'.istitle(), 'AB'.isupper(), ''.isprintable(), '\n'.isprintable(), 'é'.isascii())
print(repr('a\'b"c\n\t\\\x00\x7f\x80\xa0\u200b\ud800é😀'), ascii('é😀'), 'a' 'b', r'\n', '\101\x41\u0041\U00000041', 'a\
b')
b = b'Hello\x00\xff'; print(b, b.hex(), b.hex(':', 2), bytes.fromhex('00 ff'), b.find(b'l'), b[0], b[1:3], b.split(b'l'), b.upper(), b + b'a', b * 2, list(b), b.decode('latin-1'), b.translate(None, b'l'), b'%d %s %b' % (1, b'x', b'y'), bytes(3), bytes([1, 2]), b'a' in b, 72 in b)
a = bytearray(b'abc'); a[1] = 120; a += b'd'; a.insert(0, 65); del a[2]; a.extend([1]); a.reverse(); print(a, a.pop(), len(a), a[:2])
%%%
print(2 ** 200, -7 // 2, -7 % 3, 7 % -3, -7.5 // 2, -7.5 % 2, divmod(-7, 2), divmod(7.5, -2), 10 ** -2, 1_000, 0b101, 0o17, 0xff, 1e3, .5, 5., 1e400, 0.1 + 0.2, 1 / 3, 2 ** 0.5, (-8) ** (1 / 3), 3 & 5, 3 | 5, 3 ^ 5, ~3, 1 << 70, -1 >> 1, 2 ** 70 >> 68, True + True, round(2.5), round(-3.5), round(2.675, 2), round(1234, -2), int(-3.9), float(2 ** 53 + 1), int('0x1f', 16), int('0b11', 0), int(' 42 '), int('1_0'), (255).bit_length(), (7).bit_count(), (2.5).as_integer_ratio(), (0.1).hex(), float.fromhex('0x1.8p1'), (3.0).is_integer(), 5 .__add__(3), hash(2 ** 61 - 1), hash(1.5), hash(-1), hash('') == 0, 1 == 1.0 == True, 0.1 + 0.7, 1e16, 1e-5, 123456789012345678.0, -0.0, 1e22, 1e23)
print(12345678901234567890 * 98765432109876543210, 12345678901234567890123 // 987654321, 12345678901234567890123 % 987654321, pow(3, 1000, 10 ** 20), str(3 ** 500)[:50], int('9' * 60) + 1, (1 << 100) ^ (1 << 99), -(1 << 100) >> 98, (1 << 100) - 1 & 0xff, float(10 ** 25), 10 ** 25 / 3, (10 ** 25).to_bytes(12, 'big'), int.from_bytes(b'\xff' * 9, 'big', signed=True), hash(10 ** 30), 10 ** 30 == 1e30, 10 ** 15 < 1e15 + 0.5)
%%%
l = [3, 1, 2]; l.sort(reverse=True); print(l, sorted(l), l[::-1], l * 2, l + [4], l.copy() is l); l[1:2] = [7, 8, 9]; print(l); del l[::2]; print(l); l[::2] = [0] * len(l[::2]); print(l); l.insert(-1, 'i'); l.extend('ab'); print(l, l.index('a'), l.count(0)); l.clear(); print(l)
a, *b, c = range(5); print(a, b, c); (x, y), z = [1, 2], 3; print(x, y, z); [p, q] = 'pq'; print(p, q)
d = {'a': 1, **{'b': 2}, 'c': 3}; d |= {'z': 9}; print(d, d | {'a': 0}, list(d.items()), d.pop('a'), d.setdefault('n', []), d.keys() & {'b', 'x'}, d.keys() - {'b'}, dict.fromkeys('ab', 0), dict(a=1), {k: v for k, v in zip('ab', range(2))}, list(reversed(d)), d.popitem())
s = {3, 1, 2}; print(s, s | {5}, s & {1}, s - {1}, s ^ {1, 9}, s <= {1, 2, 3, 4}, s.isdisjoint({8}), frozenset([1]), {1} < {1, 2}, set('a'), set(), s.union([7], (8,)))
print([x * y for x in range(3) for y in range(3) if x != y], {x % 3 for x in range(9)}, list(x for x in 'ab'), [[i, j] for i, j in enumerate('ab', 1)], list(zip([1, 2], 'ab', strict=True)), list(map(lambda a, b: a + b, [1, 2], [3, 4])), list(filter(None, [0, 1, '', 'a'])), any([0, 1]), all([]), min(3, 1, 2), max('a', 'bb', key=len), sum([1, 2], 10), list(range(10, 0, -3)), range(5)[1:3], range(0, 10, 2) == range(0, 9, 2), 4 in range(0, 10, 2))
r = [1]; r.append(r); print(r); d = {}; d['d'] = d; print(d); t = (1, [2]); print(t + (3,), t * 2, t.index(1), (1, 2) < (1, 3), () < (1,), hash((1, 2)))
n = 5; print((n := n + 1), n, [y := 1, y ** 2], 1 < 2 < 3, 1 < 3 > 2, not 1, 1 and 0 or 5, None or 'x', 'a' if 0 else 'b', 1 is 1, [] is not [])
%%%
class A:
    c = 0
    def __init__(s): s._x = 1
    @property
    def x(s): "doc"; return s._x
    @x.setter
    def x(s, v): s._x = v
    @x.deleter
    def x(s): del s._x
    @staticmethod
    def st(a): return a
    @classmethod
    def cm(cls, a): return cls.__name__, a
    def __private(s): return 'p'
    def call(s): return s.__private()
class B(A):
    __slots__ = ('q',)
    def __init__(s): super().__init__(); s.q = 2
    def call(s): return 'B' + super().call()
a = B(); print(a.x, a.q, a.st(1), B.cm(2), a.call(), A.x.__doc__, a.__dict__, B.__bases__, a._A__private(), isinstance(a, A), issubclass(B, A)); a.x = 5; print(a.x); del a.x
for f in (lambda: a.x, lambda: a.zz, lambda: A.zz, lambda: setattr(type('S', (), {'__slots__': ()})(), 'z', 1), lambda: A().x.y, lambda: A.call(), lambda: a.st(), lambda: object.__new__(1), lambda: type('T', (A, object, A), {}), lambda: type('T', (bool,), {}), lambda: type('T', (object, A), {})):
    try: print(f())
    except Exception as e: print(type(e).__name__, e)
print(sorted(x for x in dir(a) if not x.startswith('__')), A.__name__, A.__qualname__, A.__module__, A().__class__, type(a).__mro__, vars(A)['st'], A.call, callable(A), A.cm.__self__, A.cm.__func__.__name__)
class L(list):
    def __getitem__(s, i): return 'L' + str(super().__getitem__(i))
class I(int):
    def __add__(s, o): return I(int(s) + o + 1)
    def __repr__(s): return f'I{int(s)}'
class Dd(dict):
    def __missing__(s, k): return k * 2
print(L([1, 2])[0], L([1]), I(3) + 4, I(5) * 2, [I(1)], Dd()['ab'], Dd(a=1), type(I(1) + 1), L([3, 1]) == [3, 1], isinstance(I(1), int))
%%%
import sys, types, builtins, io
print(type(print), type(len), type(f := lambda: 0), type(''.join), type(str.join), type(object.__init__), type(object().__str__), type(type), type(None), type(...), type(NotImplemented), type(int.real), type(types), type((i for i in ())), type(iter([])), type({}.keys()), type(range(1)), type(int | str))
print(f.__code__.co_name, f.__name__, f.__defaults__, sys._getframe().f_code.co_name, (lambda a, b=1: 0).__code__.co_varnames, print.__name__, len.__doc__, [].append.__name__, repr(len), repr([].append)[:40], repr(str.join), repr(f)[:21], repr(type('X', (), {})), repr(sys), repr(object())[:16], repr(int.real))
ns = {}; exec('def q(a): return a + k\nk = 3', ns); print(ns['q'](1), sorted(k for k in ns if k != '__builtins__'), eval('a * b', {'a': 2}, {'b': 3}), eval('[i for i in range(n)]', {'n': 3}))
def outer():
    x = 1
    def inner():
        nonlocal x; x += 1; return x, locals()
    return inner(), inner.__closure__[0].cell_contents, sorted(locals())
print(outer(), globals()['ns'] is ns, hasattr(builtins, 'len'), id(ns) == id(ns), callable(5), dir(types.SimpleNamespace(a=1))[-1:])
print('a', 'b', sep='-', end='!\n', file=sys.stdout); o = io.StringIO(); print(1, 2, file=o); print(repr(o.getvalue())); help if 0 else None
print(iter([1, 2]).__length_hint__(), list(iter(lambda l=[3, 2, 1, 0]: l.pop(0), 0)), next(iter([]), 'd'), ascii('ü'), bin(5), oct(8), hex(255), chr(8364), ord('€'), abs(-3.5), pow(2, 10), divmod(7, 2), repr(slice(1, None, 2)), slice(None, None, -1).indices(5), [1, 2, 3, 4][slice(1, 3)], type(a := 1).__name__, isinstance(True, (str, int)), sorted('bca', key=ord, reverse=True), list(reversed('abc')), hash((1, 'a')) == hash((1, 'a')))
