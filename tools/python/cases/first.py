print("hello", 1 + 2, 3.5 * 2, [1, 2, 3], {"a": 1}, (1,), None, True)
%%%
def f(a, b=2, *c, d, e=5, **g):
    return a, b, c, d, e, g
print(f(1, d=4), f(1, 2, 3, 4, d=5, x=6))
for bad in (lambda: f(), lambda: f(1), lambda: f(1, a=2, d=3)):
    try:
        bad()
    except TypeError as e:
        print(e)
%%%
class A:
    x = 1
    def __init__(self, v): self.v = v
    def __repr__(self): return "A(%r)" % self.v
    @property
    def twice(self): return self.v * 2
    @classmethod
    def make(cls): return cls(7)
    @staticmethod
    def st(): return "st"
class B(A):
    def __init__(self, v):
        super().__init__(v + 1)
print(A(1), B(1), B(3).twice, B.make(), A.st(), B.__mro__, isinstance(B(1), A))
%%%
def gen(n):
    for i in range(n):
        x = yield i
        if x: print("got", x)
    return "end"
def outer():
    r = yield from gen(3)
    print("r", r)
g = outer()
print(next(g), g.send("a"), next(g))
print(list(g))
print([x * y for x in range(3) for y in range(3) if x != y], {k: v for k, v in zip("abc", range(3))}, sum(x for x in range(10)))
%%%
try:
    try:
        1 / 0
    except ZeroDivisionError as e:
        raise ValueError("x") from e
    finally:
        print("fin")
except ValueError as e:
    print(repr(e), repr(e.__cause__), e.__context__ is e.__cause__)
with open if False else __import__("itertools").count() and type("C", (), {"__enter__": lambda s: 5, "__exit__": lambda s, *a: print(a[0]) or True})() as v:
    print(v)
    raise KeyError("z")
print("after")
def f(): raise IndexError("nope")
f()
%%%
import itertools as it
print(list(it.islice(it.count(5, 2), 4)), list(it.permutations("abc", 2))[:3])
a, *b, c = range(6)
print(a, b, c, f"{a!r:>5}|{c:05.1f}|{'x':^7}|{1234567:,}")
match [1, 2, 3]:
    case [1, *rest]: print("rest", rest)
x = 5
while x:
    x -= 1
    if x == 2: break
else:
    print("no")
print(x, "%d %s %5.2f" % (1, "a", 2.5), "a,b".split(","), "abc"[::-1], b"ab" + b"c", 2 ** 100, -7 // 2, -7 % 3, 1 < 2 < 3)
