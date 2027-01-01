"""Functions to convert between Python values and C structs."""

# After Modules/_struct.c.

from _loup import bits_float, float_bits


class error(Exception):
    __module__ = 'struct'


_native = {'x': (1, 1), 'c': (1, 1), 'b': (1, 1), 'B': (1, 1), '?': (1, 1), 'h': (2, 2), 'H': (2, 2), 'i': (4, 4), 'I': (4, 4),
           'l': (8, 8), 'L': (8, 8), 'q': (8, 8), 'Q': (8, 8), 'n': (8, 8), 'N': (8, 8), 'e': (2, 2), 'f': (4, 4), 'd': (8, 8),
           's': (1, 1), 'p': (1, 1), 'P': (8, 8)}
_standard = {'x': (1, 0), 'c': (1, 0), 'b': (1, 0), 'B': (1, 0), '?': (1, 0), 'h': (2, 0), 'H': (2, 0), 'i': (4, 0), 'I': (4, 0),
             'l': (4, 0), 'L': (4, 0), 'q': (8, 0), 'Q': (8, 0), 'e': (2, 0), 'f': (4, 0), 'd': (8, 0), 's': (1, 0), 'p': (1, 0)}
_signed = 'bhilqn'
_ints = 'bBhHiIlLqQnNP'


def _index(v):
    if isinstance(v, int):
        return int(v)
    f = getattr(type(v), '__index__', None)
    if f is None:
        raise error('required argument is not an integer')
    return f(v)


def _pack_int(c, size, order, v, native):
    v = _index(v)
    bits = size * 8
    if c in _signed:
        low, high = -(1 << bits - 1), (1 << bits - 1) - 1
    else:
        low, high = 0, (1 << bits) - 1
    if not low <= v <= high:
        if size == 8 and c not in 'qQ' and native or size == 8 and native:
            raise error('int too large to convert' if c in 'qQ' or c not in 'lLnNP' else 'argument out of range')
        raise error("'%s' format requires %d <= number <= %d" % (c, low, high))
    return v.to_bytes(size, order, signed=c in _signed)


def _pack_one(c, size, order, v, native):
    if c in _ints:
        return _pack_int(c, size, order, v, native)
    if c == '?':
        return b'\1' if v else b'\0'
    if c == 'c':
        if not isinstance(v, (bytes, bytearray)) or len(v) != 1:
            raise error('char format requires a bytes object of length 1')
        return bytes(v)
    if not isinstance(v, (int, float)) and not hasattr(type(v), '__float__') and not hasattr(type(v), '__index__'):
        raise error('required argument is not a float')
    b = float_bits(float(v), size)
    if size == 8:
        b = b[0] << 32 | b[1]
    return b.to_bytes(size, order)


def _unpack_one(c, size, order, data):
    if c in _ints:
        return int.from_bytes(data, order, signed=c in _signed)
    if c == '?':
        return data != b'\0' * size
    if c == 'c':
        return data
    n = int.from_bytes(data, order)
    return bits_float((n >> 32, n & 0xffffffff) if size == 8 else n, size)


_parsed = {}


def _parse(format):
    """The size, the byte order, and (character, size, offset, count) of each part."""
    if format in _parsed:
        return _parsed[format]
    order = 'little'
    table = _native
    native = True
    at = 0
    if format[:1] in ('@', '=', '<', '>', '!'):
        at = 1
        if format[0] != '@':
            table = _standard
            native = False
        if format[0] in '>!':
            order = 'big'
    parts = []
    offset = 0
    n = len(format)
    while at < n:
        c = format[at]
        at += 1
        if c.isspace():
            continue
        count = 1
        if '0' <= c <= '9':
            start = at - 1
            while at < n and '0' <= format[at] <= '9':
                at += 1
            count = int(format[start:at])
            if at >= n:
                raise error('repeat count given without format specifier')
            c = format[at]
            at += 1
        if c not in table:
            raise error('embedded null character' if c == '\0' else 'bad char in struct format')
        size, align = table[c]
        if align > 1:
            offset += -offset % align
        if offset + size * count > 9223372036854775807:
            raise error('total struct size too long')
        parts.append((c, size, offset, count))
        offset += size * count
    if len(_parsed) >= 100:
        _parsed.clear()
    _parsed[format] = r = offset, order, parts, native, sum(0 if p[0] == 'x' else 1 if p[0] in 'sp' else p[3] for p in parts)
    return r


class Struct:
    """Struct(fmt) --> compiled struct object"""
    __module__ = '_struct'

    def __init__(self, format):
        if isinstance(format, (bytes, bytearray)):
            format = bytes(format).decode('ascii')
        if not isinstance(format, str):
            raise TypeError('Struct() argument 1 must be a str or bytes object, not ' + type(format).__name__)
        self._size, self._order, self._parts, self._native, self._count = _parse(format)
        self._format = format

    @property
    def format(self):
        "struct format string"
        return self._format

    @property
    def size(self):
        "struct size in bytes"
        return self._size

    def pack(self, *v):
        """S.pack(v1, v2, ...) -> bytes"""
        if len(v) != self._count:
            raise error('pack expected %d items for packing (got %d)' % (self._count, len(v)))
        out = bytearray()
        k = 0
        order = self._order
        for c, size, offset, count in self._parts:
            if len(out) < offset:
                out += bytes(offset - len(out))
            if c == 'x':
                out += bytes(count)
            elif c in 'sp':
                s = v[k]
                k += 1
                if not isinstance(s, (bytes, bytearray)):
                    raise error("argument for '%s' must be a bytes object" % c)
                if c == 'p':
                    if count:
                        s = bytes(s)[:count - 1]
                        s = bytes((min(len(s), 255),)) + s
                s = bytes(s)[:count]
                out += s + bytes(count - len(s))
            else:
                for _ in range(count):
                    out += _pack_one(c, size, order, v[k], self._native)
                    k += 1
        return bytes(out)

    def pack_into(self, buffer, offset, *v):
        """S.pack_into(buffer, offset, v1, v2, ...)"""
        if len(v) != self._count:
            raise error('pack_into expected %d items for packing (got %d)' % (self._count, len(v)))
        view = memoryview(buffer)
        n = len(view)
        if offset < 0:
            if offset + self._size > 0:
                raise error('no space to pack %d bytes at offset %d' % (self._size, offset))
            if offset + n < 0:
                raise error('offset %d out of range for %d-byte buffer' % (offset, n))
            offset += n
        if n - offset < self._size:
            raise error('pack_into requires a buffer of at least %d bytes for packing %d bytes at offset %d '
                        '(actual buffer size is %d)' % (self._size + offset, self._size, offset, n))
        buffer[offset:offset + self._size] = self.pack(*v)

    def _take(self, data):
        out = []
        order = self._order
        for c, size, offset, count in self._parts:
            if c == 'x':
                continue
            if c == 's':
                out.append(data[offset:offset + count])
            elif c == 'p':
                n = data[offset] if count else 0
                out.append(data[offset + 1:offset + 1 + min(n, count - 1)] if count else b'')
            else:
                for i in range(count):
                    out.append(_unpack_one(c, size, order, data[offset:offset + size]))
                    offset += size
        return tuple(out)

    def unpack(self, buffer, /):
        """Return a tuple containing unpacked values."""
        data = bytes(memoryview(buffer))
        if len(data) != self._size:
            raise error('unpack requires a buffer of %d bytes' % self._size)
        return self._take(data)

    def unpack_from(self, buffer, offset=0):
        """Return a tuple containing unpacked values."""
        data = bytes(memoryview(buffer))
        n = len(data)
        if offset < 0:
            if offset + self._size > 0:
                raise error('not enough data to unpack %d bytes at offset %d' % (self._size, offset))
            if offset + n < 0:
                raise error('offset %d out of range for %d-byte buffer' % (offset, n))
            offset += n
        if n - offset < self._size:
            raise error('unpack_from requires a buffer of at least %d bytes for unpacking %d bytes at offset %d '
                        '(actual buffer size is %d)' % (self._size + offset, self._size, offset, n))
        return self._take(data[offset:offset + self._size])

    def iter_unpack(self, buffer, /):
        """Return an iterator yielding tuples."""
        if self._size == 0:
            raise error('cannot iteratively unpack with a struct of length 0')
        data = bytes(memoryview(buffer))
        if len(data) % self._size:
            raise error('iterative unpacking requires a buffer of a multiple of %d bytes' % self._size)
        return _unpack_iterator(self, data)

    def __sizeof__(self):
        return 56 + 32 * len(self._parts)

    def __repr__(self):
        return '<_struct.Struct object at %#x>' % id(self)


class _unpack_iterator:
    def __init__(self, struct, data):
        self._struct = struct
        self._data = data
        self._at = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._at >= len(self._data):
            raise StopIteration
        n = self._struct._size
        r = self._struct._take(self._data[self._at:self._at + n])
        self._at += n
        return r

    def __length_hint__(self):
        return (len(self._data) - self._at) // self._struct._size


_structs = {}


def _of(format):
    try:
        s = _structs.get(format)
    except TypeError:
        s = None
    if s is None:
        s = Struct(format)
        if len(_structs) >= 100:
            _structs.clear()
        _structs[format] = s
    return s


def _clearcache():
    "Clear the internal cache."
    _structs.clear()


def calcsize(format, /):
    "Return size in bytes of the struct described by the format string."
    return _of(format)._size


def pack(format, /, *v):
    """pack(format, v1, v2, ...) -> bytes

Return a bytes object containing the values v1, v2, ... packed according
to the format string.  See help(struct) for more on format strings."""
    return _of(format).pack(*v)


def pack_into(format, buffer, offset, /, *v):
    """pack_into(format, buffer, offset, v1, v2, ...)"""
    _of(format).pack_into(buffer, offset, *v)


def unpack(format, buffer, /):
    """Return a tuple containing values unpacked according to the format string."""
    return _of(format).unpack(buffer)


def unpack_from(format, /, buffer, offset=0):
    """Return a tuple containing values unpacked according to the format string."""
    return _of(format).unpack_from(buffer, offset)


def iter_unpack(format, buffer, /):
    """Return an iterator yielding tuples unpacked from the given bytes."""
    return _of(format).iter_unpack(buffer)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
