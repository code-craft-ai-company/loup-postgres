import re
print(re.findall(r'(\w)(\d+)', 'a1 b22 c333'), re.sub(r'(?P<x>\d)', r'<\g<x>>', 'a1b2'))
print(re.match(r'(?i)HELLO (?:big )?world', 'hello big World'), re.split(r'[,;]\s*', 'a, b;c'))
print(re.compile(r'(\d+)-(?P<n>\w+)?'), re.search('b+', 'aabbb').span())
print(re.fullmatch(r'(a|b)*?c', 'ababc').groups(), re.escape('a.b*c'))
for bad in ('(', '*a', '[a', 'a{2,1}', r'\1', '(?P<a>x)(?P<a>y)', '(?<=a+)b'):
    try: re.compile(bad)
    except re.error as e: print(e, e.pos)
print(re.sub(r'\b(\w)(\w*)', lambda m: m[2] + m[1], 'pig latin is fun', count=3))
p = re.compile(r'^(\w+):\s*(.*)$', re.M)
for m in p.finditer('a: 1\nbb:  two\n'): print(m.groups(), m.start(), m.end(2), m.lastindex)
print(re.sub(r'(?<!\d)0+(?=\d)', '', '007 0 100 0010'), re.findall(r'(?s)a.b', 'a\nb'), bool(re.match(r'\s+$', '\u2003')))
%%%
import collections, functools, operator
c = collections.Counter('abracadabra')
print(c, c.most_common(2), c + collections.Counter('aaz'), c - collections.Counter('aaaaab'))
d = collections.defaultdict(list); d['a'].append(1); print(d, d['z'], len(d))
o = collections.OrderedDict(a=1, b=2, c=3); o.move_to_end('a'); print(o, o.popitem(False), list(reversed(o)))
q = collections.deque([1, 2, 3], maxlen=3); q.append(4); q.appendleft(0); q.rotate(1); print(q, q[1], q.maxlen)
P = collections.namedtuple('P', 'x y', defaults=[5]); p = P(1); print(p, p._replace(x=3), p._asdict(), P._fields, P.__doc__)
m = collections.ChainMap({'a': 1}, {'a': 2, 'b': 3}); print(m, m['b'], dict(m), m.new_child({'z': 0}))
@functools.lru_cache(maxsize=None)
def fib(n): return n if n < 2 else fib(n - 1) + fib(n - 2)
print(fib(80), fib.cache_info())
print(functools.reduce(operator.mul, range(1, 20)), functools.partial(int, base=2)('101'), functools.partial(print, 1, sep='-'))
@functools.total_ordering
class T:
    def __init__(s, v): s.v = v
    def __eq__(s, o): return s.v == o.v
    def __lt__(s, o): return s.v < o.v
print(T(1) <= T(2), T(3) > T(2), sorted([3, 1, 2], key=functools.cmp_to_key(lambda a, b: b - a)))
@functools.singledispatch
def f(x): return 'any'
@f.register
def _(x: int): return 'int'
@f.register(list)
def _(x): return 'list'
print(f(1), f([]), f('a'), f(True))
%%%
import enum
class Color(enum.Enum):
    RED = 1
    GREEN = enum.auto()
    ALIAS = 1
print(Color.RED, repr(Color.GREEN), Color(1), Color['RED'], list(Color), Color.ALIAS is Color.RED, Color.RED.name)
try: Color(9)
except ValueError as e: print(e)
class F(enum.Flag): A = 1; B = 2; C = 4
print(F.A | F.C, ~F.A, F(3), F.A in F(3), bool(F.A & F.B))
class I(enum.IntEnum): X = 3
print(I.X + 1, I.X, repr(I.X), f'{I.X}', I.X == 3)
class S(enum.StrEnum): HI = enum.auto()
print(S.HI, repr(S.HI), S.HI == 'hi')
%%%
import typing, types, dataclasses
@dataclasses.dataclass(order=True)
class D:
    x: int
    y: str = 'a'
    z: list = dataclasses.field(default_factory=list, compare=False)
print(D(1), D(1) == D(1, 'a', [3]), D(1) < D(2), dataclasses.asdict(D(1, 'q', [1])), dataclasses.replace(D(1), x=9))
@dataclasses.dataclass(frozen=True)
class E: a: int
try: E(1).a = 2
except dataclasses.FrozenInstanceError as e: print(type(e), e)
print(typing.Optional[int], typing.Union[int, str, None], typing.List[int], typing.Dict[str, typing.Any], typing.Callable[[int], str])
class N(typing.NamedTuple):
    a: int
    b: str = 'x'
print(N(1), N.__annotations__, typing.get_type_hints(D))
T = typing.TypeVar('T')
class G(typing.Generic[T]): pass
print(G[int], G.__parameters__, typing.get_args(typing.Tuple[int, ...]))
print(types.SimpleNamespace(a=1, b='x'), types.MappingProxyType({'a': 1}))
%%%
import json
v = {'a': [1, 2.5, None, True, 'é"\n'], 'b': {}, 'c': [], 'd': {'e': -1e100}}
print(json.dumps(v), json.dumps(v, indent=2, sort_keys=True), json.dumps(v, ensure_ascii=False, separators=(',', ':')))
print(json.loads(' {"a": [1, 2.0, "x\\u00e9\\ud83d\\ude00", null, false], "b": -3e2} '))
for bad in ('{', '[1,]', '{"a" 1}', '"abc', 'nul', '[1] 2', '{"a":1,}'):
    try: json.loads(bad)
    except json.JSONDecodeError as e: print(e)
class X: pass
try: json.dumps(X())
except TypeError as e: print(e)
print(json.dumps({1: 2, None: 3, True: 4, 1.5: 5}), json.dumps([float('inf'), float('nan')]), json.loads('[NaN, -Infinity]'))
%%%
import datetime as dt
a = dt.datetime(2024, 2, 29, 13, 5, 9, 123456)
print(a, repr(a), a.isoformat(), a.strftime('%Y-%m-%d %H:%M:%S.%f %j %a %A %b %B %p %I %y %U %W %w %%'), a.date(), a.time())
print(a + dt.timedelta(days=366, hours=5), a - dt.datetime(2020, 1, 1), dt.timedelta(seconds=-1), repr(dt.timedelta(1, 2, 3)))
print(dt.date(2024, 12, 30).isocalendar(), dt.date.fromisoformat('2024-05-06'), dt.datetime.fromisoformat('2024-05-06T07:08:09+02:00'))
z = dt.timezone(dt.timedelta(hours=-5), 'EST'); print(a.replace(tzinfo=z), a.replace(tzinfo=z).astimezone(dt.timezone.utc), z, repr(z))
print(dt.datetime.strptime('03/Feb/2021 04:05', '%d/%b/%Y %H:%M'), dt.date.max, dt.datetime.fromtimestamp(0, dt.timezone.utc))
print(dt.timedelta(days=5) / dt.timedelta(hours=7), dt.timedelta(5) // 3, divmod(dt.timedelta(5), dt.timedelta(2)))
for f in (lambda: dt.date(2023, 2, 29), lambda: dt.time(25), lambda: dt.datetime.strptime('x', '%Y'), lambda: dt.date(1, 1, 1) - dt.timedelta(1)):
    try: f()
    except Exception as e: print(type(e).__name__, e)
%%%
from decimal import *
print(Decimal('1.10') + Decimal('2.205'), Decimal(1) / 3, Decimal('1e-7'), repr(Decimal('NaN')), Decimal(0.1))
print(Decimal('123.456').quantize(Decimal('0.01')), Decimal('2.5').quantize(0, ROUND_HALF_EVEN), Decimal(2).sqrt(), Decimal(10).ln())
with localcontext() as c:
    c.prec = 5
    print(Decimal(1) / 7, Decimal(2) ** 100)
try: Decimal(1) / 0
except DivisionByZero as e: print(type(e), e)
try: Decimal('abc')
except InvalidOperation as e: print(e)
print(Decimal('-0'), Decimal('1E+5'), f"{Decimal('1234567.891'):,.2f}", Decimal('7') // 2, Decimal('-7') % 3, max(Decimal(1), Decimal(2)))
print(getcontext())
%%%
from fractions import Fraction
import statistics, random, string, bisect, heapq, itertools, textwrap
print(Fraction(3, 6), Fraction('0.125'), Fraction(1, 3) + 1, Fraction(0.5), Fraction(22, 7).limit_denominator(5), repr(Fraction(-1, 2)))
print(statistics.mean([1, 2, 3, 4]), statistics.median([1, 5, 2]), statistics.stdev([1, 2, 3, 4]), statistics.mode('aabc'), statistics.pvariance([1, 2, 4]))
random.seed(42); print(random.random(), random.randint(1, 100), random.choice('abcdef'), random.sample(range(100), 5), random.gauss(0, 1))
random.seed('abc'); x = list(range(10)); random.shuffle(x); print(x, random.uniform(1, 2), random.getrandbits(70), random.choices([1, 2], k=5))
print(string.ascii_letters, string.Template('$a ${b} $$').substitute(a=1, b=2), string.capwords('hello big world'))
l = [1, 3, 5]; bisect.insort(l, 4); print(l, bisect.bisect(l, 3), heapq.nsmallest(2, [5, 1, 3]), heapq.nlargest(2, [5, 1, 3]))
h = [5, 2, 8, 1]; heapq.heapify(h); print(h, heapq.heappop(h), h, list(heapq.merge([1, 4], [2, 3])))
print(textwrap.fill('The quick brown fox jumps over the lazy dog', 20), textwrap.dedent('  a\n    b\n'), textwrap.shorten('hello big world', 12))
%%%
import struct, binascii, base64, hashlib, hmac, zlib, array
print(struct.pack('<ihb?d3s', 1, -2, 3, True, 1.5, b'ab'), struct.unpack('>HI', b'\1\2\3\4\5\6'), struct.calcsize('bi'), struct.calcsize('=bi'))
for f in (lambda: struct.pack('b', 200), lambda: struct.unpack('i', b'1'), lambda: struct.pack('i', 'x'), lambda: struct.pack('z', 1)):
    try: f()
    except struct.error as e: print(e)
print(struct.pack('<eff', 0.1, 0.1, 1e38), struct.unpack('<e', b'\x66\x2e'), list(struct.iter_unpack('>h', b'\0\1\0\2')))
print(base64.b64encode(b'hello world'), base64.b64decode('aGVsbG8gd29ybGQ='), base64.urlsafe_b64encode(b'\xff\xfe\xfd'), base64.b32encode(b'abc'), base64.b85encode(b'hello'), base64.a85encode(b'hello'))
try: base64.b64decode('abc')
except binascii.Error as e: print(e)
print(binascii.hexlify(b'\0\xff'), binascii.unhexlify('00ff'), binascii.crc32(b'hello'), binascii.b2a_uu(b'hello world'), binascii.a2b_uu(b'+:&5L;&\\@=V]R;&0\n'), binascii.crc_hqx(b'abc', 0))
for n in sorted(hashlib.algorithms_guaranteed):
    h = hashlib.new(n, b'abc'); print(n, h.digest_size, h.hexdigest(20) if 'shake' in n else h.hexdigest())
print(hmac.new(b'key', b'msg', 'sha256').hexdigest(), hashlib.blake2b(b'x', digest_size=8, key=b'k').hexdigest(), hashlib.sha3_256(b'a' * 300).hexdigest())
print(hashlib.pbkdf2_hmac('sha256', b'p', b's', 3).hex() if hasattr(hashlib, 'pbkdf2_hmac') else '')
print(zlib.decompress(zlib.compress(b'abc' * 1000)) == b'abc' * 1000, zlib.crc32(b'abc'), zlib.adler32(b'abc'))
a = array.array('h', [1, -2, 3]); a.append(7); print(a, a.tobytes(), a[1:3], a.itemsize, array.array('d', [1, 2.5]), a.index(3))
m = memoryview(bytearray(b'abcdef')); m[1:3] = b'XY'; print(bytes(m), m[::2].tolist(), m.cast('H').tolist(), m.shape, m.format, m[1], m == b'aXYdef', m.readonly)
%%%
import csv, io
print(list(csv.reader(['a,b,"c ""q"" d"', '1,,"x', 'y"', '', 'p;q'])), list(csv.reader(['a;b'], delimiter=';')))
f = io.StringIO(); w = csv.writer(f); w.writerow([1, 'a,b', 'q"r', None, 2.5]); w.writerow([]); w.writerow(['']); print(repr(f.getvalue()))
f = io.StringIO(); w = csv.DictWriter(f, ['x', 'y'], quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writeheader(); w.writerow({'x': 1, 'y': 'z'}); print(f.getvalue())
print(list(csv.DictReader(io.StringIO('a,b\n1,2\n3\n4,5,6\n'))), csv.Sniffer().sniff('a;b;c\n1;2;3\n').delimiter)
f = io.StringIO('one\ntwo\nthree'); print(f.readline(), f.read(3), f.tell(), f.readlines(), f.seek(0), list(f))
b = io.BytesIO(b'abc\ndef'); print(b.read(2), b.readline(), b.getvalue(), b.seek(-2, 2), b.read())
t = io.TextIOWrapper(io.BytesIO('é\r\nx'.encode()), encoding='utf-8'); print(ascii(t.read()))
%%%
import ast
print(ast.literal_eval("{'a': [1, -2.5, (3, None)], 'b': {True}, 'c': 1+2j}"))
for bad in ('a', 'f()', '1+1', '[1'):
    try: print(ast.literal_eval(bad))
    except Exception as e: print(type(e).__name__, str(e).split(' on line')[0].split(' at 0x')[0])
src = '''
@d(1)
class A(B, metaclass=M):
    "doc"
    x: int = 1
    async def f(self, a, /, b=2, *c, d, e=3, **k) -> int:
        async with a as b, c: await x
        return lambda *a: (yield)
def g[T](x): return [i async for i in x if i for j in i]
for a, *b in c: print(f"{a!r:>{w}} {b}")
else: pass
while 1 < x <= 3 and not y or z: break
try: raise E from f
except (A, B) as e: del e, f[1:2, ::3]
except: x += 1
else: global q
finally: import a.b as c, d; from ..x import (y as z, w)
match p:
    case {'a': 1, **r} | [1, *_, x] | C(1, k=2) if y: pass
    case None | -1 | a.b as n: pass
    case _: pass
x = a = (1, 2); (y := 5); {**a, 'b': c}; {1, 2}; a @ b ** -c // ~d; x if y else z
assert x, 'm'
with open(f) as g: pass
type X = int
'''
t = ast.parse(src); print(ast.dump(t)); print(ast.unparse(t))
print([type(n).__name__ for n in ast.walk(ast.parse('a+b'))], eval(compile(ast.parse('1+2', mode='eval'), 'x', 'eval')))
%%%
import math, cmath
for f in 'sqrt exp exp2 expm1 log log2 log10 log1p sin cos tan asin acos atan sinh cosh tanh asinh erfc gamma lgamma ulp degrees radians'.split():
    for x in (0.0, 0.5, 0.7, -0.25, 1e-5):
        try: print(f, x, repr(getattr(math, f)(x)))
        except ValueError as e: print(f, x, e)
print(math.factorial(25), math.comb(50, 7), math.perm(10, 3), math.gcd(12, 18, 27), math.lcm(4, 6), math.isqrt(10 ** 40 + 1), math.prod([1, 2, 3.5]))
print(math.fsum([.1] * 10), math.hypot(3, 4, 12), math.dist((1, 2), (4, 6)), math.frexp(10.5), math.modf(-3.25), math.ldexp(.5, 10), math.nextafter(1, 2), math.remainder(5, 3), math.fmod(-5, 3))
print(math.floor(-2.5), math.ceil(2.1), math.trunc(-2.7), math.copysign(1, -0.0), math.log(2 ** 1000), math.log(8, 2), math.isclose(1, 1 + 1e-10), math.sumprod([1, 2], [3, 4]))
for f in (lambda: math.sqrt(-1), lambda: math.exp(1000), lambda: math.log(0), lambda: math.factorial(-1), lambda: math.sin('a'), lambda: math.acos(2)):
    try: f()
    except Exception as e: print(type(e).__name__, e)
for f in 'sqrt exp log log10 sin cos tan asin acos atan sinh cosh tanh asinh acosh atanh'.split():
    for z in (1 + 3j, -0.5 + 0.1j, 2 - 3j, 1e-3j): print(f, z, getattr(cmath, f)(z))
print(cmath.polar(1 + 1j), cmath.rect(2, 1), cmath.phase(-1), cmath.isclose(1, 1 + 1e-12j), cmath.sqrt(-1), cmath.log(3, 2))
%%%
import unicodedata as u
for c in 'aÉ½٣ﬁ漢가\u0301\n\u200d🙂': print(ascii(c), u.category(c), u.bidirectional(c), u.combining(c), u.east_asian_width(c), u.mirrored(c), u.decomposition(c), u.numeric(c, None), u.digit(c, None), u.name(c, '?'))
print(u.lookup('GREEK SMALL LETTER ALPHA'), u.lookup('hangul syllable ga'), '\N{BULLET}\N{LATIN SMALL LETTER E WITH ACUTE}', u.normalize('NFD', 'é') == 'e\u0301', u.is_normalized('NFC', 'e\u0301'))
try: u.lookup('NOPE')
except KeyError as e: print(e)
try: eval(r"'\N{NOPE}'")
except SyntaxError as e: print(e)
%%%
for e in ('utf-7', 'utf-16', 'cp437', 'unicode_escape', 'raw_unicode_escape', 'koi8-r', 'iso8859-15', 'punycode', 'idna', 'utf-8-sig', 'cp1251', 'mac-roman'):
    for s in ('abc', 'é€', 'Привет', 'a+b\n\\'):
        try: b = s.encode(e); print(e, b, b.decode(e) == s)
        except UnicodeError as x: print(e, x)
print('a\ud800é'.encode('ascii', 'xmlcharrefreplace'), 'é€'.encode('ascii', 'namereplace'), b'\xff\x41'.decode('utf-8', 'surrogateescape').encode('utf-8', 'surrogateescape'))
import codecs
codecs.register_error('mine', lambda e: ('<%d-%d>' % (e.start, e.end), e.end))
print('aéèb'.encode('ascii', 'mine'), b'a\xff\xfeb'.decode('utf-8', 'mine'), codecs.encode('hello', 'rot13'), codecs.encode(b'hi', 'hex'), codecs.decode('6869', 'hex'))
for f in (lambda: 'a'.encode('nope'), lambda: 'é'.encode('ascii', 'nope'), lambda: 'ééa'.encode('ascii'), lambda: b'68'.decode('hex'), lambda: 'aa\ud800\udc00'.encode()):
    try: f()
    except Exception as e: print(type(e).__name__, e)
d = codecs.getincrementaldecoder('utf-8')(); print(d.decode(b'\xc3'), d.decode(b'\xa9'), list(codecs.iterdecode([b'\xe2\x82', b'\xac'], 'utf-8')))
%%%
import contextlib, traceback, warnings, inspect, copy, pprint, pickle, io, shlex, difflib, operator, weakref, numbers, abc
@contextlib.contextmanager
def cm(x):
    print('in', x)
    try: yield x * 2
    finally: print('out')
with cm(3) as y: print(y)
with contextlib.suppress(ZeroDivisionError): 1 / 0
f = io.StringIO()
with contextlib.redirect_stdout(f): print('hidden')
print(repr(f.getvalue()))
def g(): raise ValueError('bad')
try: g()
except ValueError: print(traceback.format_exc().count('File'), traceback.format_exc().splitlines()[-1])
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always'); warnings.warn('careful', DeprecationWarning); print(w[0].message, w[0].category)
def h(a, b: int = 1, *c, d=2, **e) -> str: pass
print(inspect.signature(h), inspect.getfullargspec(h), inspect.isfunction(h))
a = [1, [2, 3]]; b = copy.deepcopy(a); b[1].append(4); print(a, b, copy.copy(a)[1] is a[1])
pprint.pprint({'key%d' % i: list(range(i * 3)) for i in range(6)})
class P:
    def __init__(s): s.a = [1, {'b': (2, None)}]
    def __eq__(s, o): return s.__dict__ == o.__dict__
for n in range(6): print(n, pickle.loads(pickle.dumps(P(), n)) == P(), len(pickle.dumps([1, 'a', 2.5, b'x', {3}], n)))
print(shlex.split("a 'b c' \"d\\\"e\""), shlex.quote("it's"), list(difflib.unified_diff(['a', 'b'], ['a', 'c'], lineterm='')), difflib.get_close_matches('appel', ['ape', 'apple', 'peach']))
print(operator.itemgetter(1, 0)('ab'), operator.attrgetter('real')(5), operator.methodcaller('upper')('x'), isinstance(1, numbers.Integral))
class Ab(abc.ABC):
    @abc.abstractmethod
    def m(self): ...
try: Ab()
except TypeError as e: print(e)
%%%
import uuid, urllib.parse as up, html, ipaddress, calendar, time, string, argparse, configparser, io, logging, sys, getopt, colorsys, graphlib, fnmatch, posixpath
print(uuid.UUID('12345678123456781234567812345678'), uuid.uuid5(uuid.NAMESPACE_DNS, 'python.org'), uuid.uuid3(uuid.NAMESPACE_URL, 'x').version, uuid.uuid4().version)
print(up.urlparse('http://u:p@h.com:80/p/a;x?q=1&r=a%20b#f'), up.parse_qs('a=1&a=2&b='), up.quote('a b/é'), up.unquote('%C3%A9+'), up.urlencode({'a': 1, 'b': 'x y'}), up.urljoin('http://a/b/c', '../d'))
print(html.escape('<a href="x">&'), html.unescape('&lt;&eacute;&#39;&notit;'), ipaddress.ip_network('10.0.0.0/29').num_addresses, ipaddress.ip_address('::1').is_loopback, list(ipaddress.ip_network('10.0.0.0/30').hosts()))
print(calendar.month(2024, 2), calendar.isleap(1900), calendar.monthrange(2023, 2), time.strftime('%Y-%m-%d', time.gmtime(86400 * 365)), time.gmtime(0), calendar.timegm((2000, 1, 1, 0, 0, 0)))
c = configparser.ConfigParser(); c.read_string('[a]\nx = 1\ny: %(x)s2\n'); print(c['a']['y'], c.sections(), c.getint('a', 'x'))
p = argparse.ArgumentParser(prog='p'); p.add_argument('-v', action='count', default=0); p.add_argument('n', type=int, nargs='+'); print(p.parse_args(['-vv', '1', '2'])); print(p.format_help())
print(list(graphlib.TopologicalSorter({'d': {'b', 'c'}, 'b': {'a'}, 'c': {'a'}}).static_order())[0], fnmatch.filter(['a.py', 'b.txt'], '*.py'), posixpath.normpath('/a/./b/../c'), posixpath.join('a', 'b'), posixpath.splitext('x.tar.gz'))
h = logging.StreamHandler(sys.stdout); h.setFormatter(logging.Formatter('%(levelname)s:%(name)s:%(message)s')); l = logging.getLogger('t'); l.addHandler(h); l.warning('x %d', 3)
%%%
import sys, threading, queue, time, os, tempfile, sched, contextvars, selectors, gettext, locale, platform
print(sys.version_info[:3], sys.maxsize, sys.byteorder, sys.getsizeof(0) > 0, sys.implementation.name, sys.float_info.max, sys.int_info.bits_per_digit)
r = []
t = [threading.Thread(target=lambda i=i: r.append(i)) for i in range(3)]
for x in t: x.start()
for x in t: x.join()
print(sorted(r), threading.current_thread().name, threading.active_count())
q = queue.PriorityQueue(); q.put((2, 'b')); q.put((1, 'a')); print(q.get(), q.qsize(), q.empty())
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, 'f')
    with open(p, 'w') as f: print(f.write('aé\nb\n'), f.name == p, f.mode, f.encoding)
    with open(p) as f: print(f.readlines(), f.closed)
    with open(p, 'rb') as f: print(f.read(), f.seek(1), f.read(2))
    print(os.listdir(d), os.path.getsize(p), os.path.isfile(p)); os.remove(p); print(os.path.exists(p))
try: open('/nope/x')
except FileNotFoundError as e: print(e, e.errno, e.filename)
v = contextvars.ContextVar('v', default=1); print(v.get()); tok = v.set(2); print(v.get()); v.reset(tok); print(v.get())
c = contextvars.copy_context(); c.run(v.set, 9); print(v.get(), c[v])
lock = threading.Lock()
with lock: print(lock.locked())
print(lock.locked(), threading.local() is not None)
%%%
import abc, collections.abc as C, types, typing as t
class S(C.Sequence):
    def __init__(s, *a): s.a = a
    def __len__(s): return len(s.a)
    def __getitem__(s, i): return s.a[i]
x = S(1, 2, 3); print(list(reversed(x)), 2 in x, x.index(3), x.count(1), isinstance(x, C.Iterable), issubclass(dict, C.Mapping), isinstance([], C.Hashable))
class P(t.Protocol):
    def go(self) -> int: ...
P = t.runtime_checkable(P)
class Q:
    def go(self): return 1
print(isinstance(Q(), P), isinstance(1, P), t.get_type_hints(P.go))
class TD(t.TypedDict, total=False): a: int; b: t.Required[str]
print(TD(a=1, b='x'), TD.__required_keys__, TD.__optional_keys__, t.Literal['a', 1], t.Annotated[int, 'x'], t.Final[int], t.ClassVar[int])
print(list[int], dict[str, list[int]], int | None, type[int], t.Optional['X'], t.cast(int, 'a'), types.GenericAlias(list, (int,)))
def f[T: int](x: T) -> T: return x
print(f.__type_params__, f.__type_params__[0].__bound__); type A[X] = list[X]; print(A, A.__value__, A[int])
@t.overload
def g(x: int): ...
def g(x): return x
print(g(1), t.NewType('N', int)(5), t.TYPE_CHECKING)
%%%
import hashlib, hmac
print(hashlib.scrypt(b'password', salt=b'NaCl', n=16, r=2, p=2, dklen=40).hex(), hmac.digest(b'k', b'm', 'md5').hex())
h = hashlib.sha256(b'a'); g = h.copy(); g.update(b'b'); print(h.hexdigest()[:8], g.hexdigest()[:8], h.name, h.digest_size, h.block_size, hmac.compare_digest('a', 'a'))
for f in (lambda: hashlib.new('nope'), lambda: hashlib.md5('x'), lambda: hmac.new(b'k', b'm'), lambda: hmac.compare_digest('é', 'a')):
    try: f()
    except Exception as e: print(type(e).__name__, e)
%%%
class Stack[T]:
    def __init__(self) -> None: self.items: list[T] = []
    def push(self, x: T) -> T: self.items.append(x); return x
    def map[U](self, f) -> 'Stack[U]': return [f(i) for i in self.items]
s = Stack[int](); s.push(3); print(s.items, s.map(str), Stack.__type_params__, Stack.__parameters__, Stack.__mro__, Stack[int], Stack.map.__qualname__)
def first[T, *Ts, **P](a: T, *b: *Ts) -> T:
    def inner(): return T
    return a, inner.__qualname__, inner() is first.__type_params__[0]
print(first(1), first.__name__, first.__qualname__, first.__type_params__, first.__annotations__)
type Tree[K] = dict[K, Tree[K]] | None
print(Tree.__value__, Tree.__type_params__)
class B[T: (int, str)]: x: T
print(B.__type_params__[0].__constraints__, B.__type_params__[0].__bound__, B.__annotations__)
import ast
print(ast.dump(ast.parse('def f[T: int, *U, **P](): pass\nclass A[T]: pass\ntype X[T] = T')))
