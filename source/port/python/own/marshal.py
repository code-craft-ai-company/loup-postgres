"""This module contains functions that can read and write Python values in
a binary format."""

# After Python/marshal.c: the format of version 4, without references when it is written.

import _struct

version = 4


def _long(v):
    return v.to_bytes(4, 'little', signed=True)


def _write(x, out, depth):
    if depth > 2000:
        raise ValueError('object too deeply nested to marshal')
    t = type(x)
    if x is None:
        out += b'N'
    elif x is StopIteration:
        out += b'S'
    elif x is Ellipsis:
        out += b'.'
    elif x is True:
        out += b'T'
    elif x is False:
        out += b'F'
    elif t is int:
        if -2147483648 <= x <= 2147483647:
            out += b'i' + _long(x)
        else:
            digits = []
            v = abs(x)
            while v:
                digits.append(v & 32767)
                v >>= 15
            out += b'l' + _long(-len(digits) if x < 0 else len(digits))
            for d in digits:
                out += d.to_bytes(2, 'little')
    elif t is float:
        out += b'g' + _struct.pack('<d', x)
    elif t is complex:
        out += b'y' + _struct.pack('<dd', x.real, x.imag)
    elif t is bytes:
        out += b's' + _long(len(x)) + x
    elif t is str:
        if x.isascii():
            out += b'z' + bytes((len(x),)) if len(x) < 256 else b'a' + _long(len(x))
            out += x.encode()
        else:
            b = x.encode('utf-8', 'surrogatepass')
            out += b'u' + _long(len(b)) + b
    elif t is tuple:
        out += b')' + bytes((len(x),)) if len(x) < 256 else b'(' + _long(len(x))
        for y in x:
            _write(y, out, depth + 1)
    elif t is list:
        out += b'[' + _long(len(x))
        for y in x:
            _write(y, out, depth + 1)
    elif t is dict:
        out += b'{'
        for k, v in x.items():
            _write(k, out, depth + 1)
            _write(v, out, depth + 1)
        out += b'0'
    elif t is set or t is frozenset:
        out += (b'<' if t is set else b'>') + _long(len(x))
        parts = []
        for y in x:
            b = bytearray()
            _write(y, b, depth + 1)
            parts.append(bytes(b))
        for b in sorted(parts):
            out += b
    elif isinstance(x, (bytearray, memoryview)):
        b = bytes(x)
        out += b's' + _long(len(b)) + b
    else:
        raise ValueError('unmarshallable object')


def dumps(value, version=4, /):
    """Return the bytes object that would be written to a file by dump(value, file)."""
    out = bytearray()
    _write(value, out, 0)
    return bytes(out)


def dump(value, file, version=4, /):
    """Write the value on the open file."""
    file.write(dumps(value, version))


class _Reader:
    def __init__(self, data):
        self.data = data
        self.at = 0
        self.refs = []

    def take(self, n):
        b = self.data[self.at:self.at + n]
        if len(b) < n:
            raise EOFError('marshal data too short')
        self.at += n
        return b

    def long(self):
        return int.from_bytes(self.take(4), 'little', signed=True)

    def size(self, what):
        n = self.long()
        if n < 0:
            raise ValueError('bad marshal data (%s size out of range)' % what)
        return n

    def read(self, end=False):
        if self.at >= len(self.data):
            raise EOFError('EOF read where object expected')
        c = self.take(1)[0]
        flag = c & 128
        c = chr(c & 127)
        if c == '0':
            if end:
                return _end
            raise TypeError('NULL object in marshal data for object')
        if c == 'r':
            n = self.long()
            if not 0 <= n < len(self.refs):
                raise ValueError('bad marshal data (invalid reference)')
            return self.refs[n]
        if c in 'NSTF.':
            return {'N': None, 'S': StopIteration, 'T': True, 'F': False, '.': Ellipsis}[c]
        if flag:
            place = len(self.refs)
            self.refs.append(None)
        if c == 'i':
            r = self.long()
        elif c == 'l':
            n = self.long()
            r = 0
            for i in range(abs(n)):
                d = int.from_bytes(self.take(2), 'little')
                if d > 32767:
                    raise ValueError('bad marshal data (digit out of range in long)')
                r |= d << 15 * i
            if n < 0:
                r = -r
        elif c == 'g':
            r = _struct.unpack('<d', self.take(8))[0]
        elif c == 'f':
            r = float(self.take(self.take(1)[0]))
        elif c == 'y':
            r = complex(*_struct.unpack('<dd', self.take(16)))
        elif c == 's':
            r = self.take(self.size('bytes object'))
        elif c in 'aA':
            r = self.take(self.size('string')).decode('latin-1')
        elif c in 'zZ':
            r = self.take(self.take(1)[0]).decode('latin-1')
        elif c in 'ut':
            r = self.take(self.size('string')).decode('utf-8', 'surrogatepass')
        elif c in '()':
            n = self.take(1)[0] if c == ')' else self.size('tuple')
            r = tuple([self.read() for _ in range(n)])
        elif c == '[':
            n = self.size('list')
            r = []
            if flag:
                self.refs[place] = r
            for _ in range(n):
                r.append(self.read())
        elif c == '{':
            r = {}
            if flag:
                self.refs[place] = r
            while True:
                k = self.read(True)
                if k is _end:
                    break
                r[k] = self.read()
        elif c in '<>':
            items = [self.read() for _ in range(self.size('set'))]
            r = set(items) if c == '<' else frozenset(items)
        else:
            raise ValueError('bad marshal data (unknown type code)')
        if flag:
            self.refs[place] = r
        return r


_end = object()


def loads(bytes, /):
    """Convert the bytes-like object to a value."""
    return _Reader(memoryview(bytes).tobytes()).read()


def load(file, /):
    """Read one value from the open file and return it."""
    data = file.read()
    if not isinstance(data, type(b'')):
        raise TypeError('file.read() returned not bytes but ' + type(data).__name__)
    r = _Reader(data)
    x = r.read()
    if r.at < len(data):
        file.seek(r.at - len(data), 1)
    return x


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
