# The json module: what it writes and reads, and its complaints.
import json


def show(f, *a, **k):
    try:
        print(repr(f(*a, **k)))
    except Exception as e:
        print(type(e).__name__, e)


class Odd:
    pass


class MyInt(int):
    def __repr__(self):
        return 'odd'


class MyDict(dict):
    def items(self):
        return [('x', 1), ('a', 2)]


data = [None, True, False, 0, -1, 2 ** 70, 1.5, 1e100, 1e16, 1e22, float('inf'), float('-inf'), float('nan'), '',
        'a"b\\c/d\b\f\n\r\t\x01\x7f', '\u00e9\u20ac\U0001f600', '\ud800', [], {}, (), [[]], [{}], (1, 2), {'a': [1, {'b': None}]},
        {1: 2, None: 3, True: 4, 1.5: 5, 'z': 6}, MyInt(7), MyDict(q=1), MyDict()]
for x in data:
    show(json.dumps, x)
    show(json.dumps, x, ensure_ascii=False)
    show(json.dumps, x, indent=2)
    show(json.dumps, x, indent='\t', separators=(',', ':'))
    show(json.dumps, x, allow_nan=False)
show(json.dumps, {'b': 1, 'a': 2, 'c': {'z': 1, 'y': 2}}, sort_keys=True)
show(json.dumps, {'b': 1, 'a': 2}, sort_keys=True, indent=0)
show(json.dumps, {'b': 1, 2: 2}, sort_keys=True)
show(json.dumps, {(1, 2): 1, 'a': 2, (3, 4): 5}, skipkeys=True)
show(json.dumps, {(1, 2): 1, 'a': 2}, skipkeys=True, indent=1)
show(json.dumps, {(1, 2): 1})
show(json.dumps, Odd())
show(json.dumps, [Odd()], default=lambda o: {'odd': [1]})
show(json.dumps, [Odd()], default=lambda o: o)
show(json.dumps, {1, 2}, default=list)
show(json.dumps, b'x')
l = []
l.append(l)
show(json.dumps, l)
d = {}
d['d'] = d
show(json.dumps, d)
l = [1]
show(json.dumps, [l, l, {'a': l}])


class Enc(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, Odd):
            return 'Odd!'
        return super().default(o)


show(json.dumps, [Odd(), {'k': Odd()}], cls=Enc)
show(json.dumps, [3j], cls=Enc)
show(lambda: list(json.JSONEncoder().iterencode([1, {'a': 2}])))

docs = ['', ' ', 'null', 'true', 'false', 'nul', 'NaN', '-Infinity', 'Infinity', '0', '-0', '01', '-', '1.', '1.5', '1e5', '1e', '1E+3',
        '-1.5e-3', '123456789012345678901234567890', '123456789012345678', '-999999999999999999', '"a"', '"', '"a', '"\\', '"\\u12', '"\\u00e9"', '"\\ud83d\\ude00"',
        '"\\ud83d"', '"\\ud83dx"', '"\\ud83d\\u0041"', '"\\u12g4"', '"\\x"', '"a\nb"', '"\u00e9\\n\u20ac"', '[]', '[ ]', '[1, 2 ,3]', '[1,]', '[1 2]', '[',
        '[1', '{}', '{ }', '{"a":1}', '{"a" : 1 , "b": [true, null]}', '{"a"}', '{"a":}', '{"a":1,}', '{a:1}', '{', '{"a":1', '{"a":1 "b":2}',
        '{"a":1,"a":2}', '1 2', '[1]x', '\ufeff1', '"\u00e9" x', '{"\u00e9\u00e9": x}', '  [1]  ']
for s in docs:
    show(json.loads, s)
show(json.loads, '"a\nb"', strict=False)
show(json.loads, '[1.5, 2, NaN]', parse_float=str, parse_int=lambda s: 'i' + s, parse_constant=lambda s: 'c' + s)
show(json.loads, '{"a": {"b": 1}}', object_hook=lambda d: sorted(d.items()))
show(json.loads, '{"a": {"b": 1}, "c": {}}', object_pairs_hook=lambda p: p)
show(json.loads, b'{"a": "\xc3\xa9"}')
show(json.loads, 5)
show(json.JSONDecoder().raw_decode, '[1] tail')
show(json.JSONDecoder().raw_decode, '"\u00e9\u00e9" tail')
show(json.JSONDecoder().raw_decode, 'x [1]', 2)
show(json.JSONDecoder().raw_decode, 'x [1]', -1)
show(json.JSONDecoder().raw_decode, 'x [1]', 9)
deep = '[' * 5000 + ']' * 5000
try:
    json.loads('[' * 200000)
except RecursionError as e:
    print('RecursionError', e)
k = json.loads('[{"key": 1}, {"key": 2}]')
print(list(k[0])[0] is list(k[1])[0])
from json import scanner, encoder, decoder
show(decoder.scanstring, 'abc"d', 0)
show(decoder.scanstring, '\u00e9bc"d', 1)
show(decoder.scanstring, 'abc', 9)
show(decoder.scanstring, 5, 9)
show(encoder.encode_basestring, 'a"\u00e9')
show(encoder.encode_basestring_ascii, 'a"\u00e9')
show(encoder.encode_basestring_ascii, 5)
print(encoder.c_make_encoder, scanner.c_make_scanner, scanner.c_make_scanner(json.JSONDecoder()).strict)
