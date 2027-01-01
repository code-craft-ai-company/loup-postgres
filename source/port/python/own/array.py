"""This module defines an object type which can efficiently represent
an array of basic values: characters, integers, floating point
numbers."""

# After Modules/arraymodule.c.

import _struct

typecodes = 'bBuhHiIlLqQfd'
_sizes = {'b': 1, 'B': 1, 'u': 4, 'h': 2, 'H': 2, 'i': 4, 'I': 4, 'l': 8, 'L': 8, 'q': 8, 'Q': 8, 'f': 4, 'd': 8}
_names = {'b': 'signed char', 'B': 'unsigned byte integer', 'h': 'short integer', 'H': 'unsigned short', 'i': 'integer',
          'I': 'unsigned int', 'l': 'integer', 'L': 'unsigned long', 'q': 'integer', 'Q': 'unsigned long long'}


def _checked(code, x):
    if code == 'u':
        if not isinstance(x, str) or len(x) != 1:
            raise TypeError('array item must be a unicode character, not ' + type(x).__name__ if not isinstance(x, str)
                            else 'array item must be a string of length 1, not %d' % len(x))
        return x
    if code in 'fd':
        if not isinstance(x, (int, float)) and not hasattr(type(x), '__float__') and not hasattr(type(x), '__index__'):
            raise TypeError('must be real number, not ' + type(x).__name__)
        x = float(x)
        return _struct.unpack('f', _struct.pack('f', x))[0] if code == 'f' and abs(x) < 3.4028235677973366e38 else x
    if not isinstance(x, int):
        if isinstance(x, float) or not hasattr(type(x), '__index__'):
            raise TypeError("'%s' object cannot be interpreted as an integer" % type(x).__name__)
        x = x.__index__()
    bits = _sizes[code] * 8
    low, high = (0, (1 << bits) - 1) if code.isupper() else (-(1 << bits - 1), (1 << bits - 1) - 1)
    if x < low or x > high:
        if bits == 64:
            raise OverflowError("can't convert negative int to unsigned" if x < low and low == 0
                                else 'int too big to convert' if low == 0 else 'Python int too large to convert to C long')
        if code == 'b' or code == 'B' or code == 'h':
            raise OverflowError('%s is %s than %s' % (
                {'b': 'signed char', 'B': 'unsigned byte integer', 'h': 'signed short integer'}[code],
                'less' if x < low else 'greater', 'minimum' if x < low else 'maximum'))
        if code == 'H':
            raise OverflowError('unsigned short is %s than %s' % (('less', 'minimum') if x < low else ('greater', 'maximum')))
        if code == 'i':
            raise OverflowError('signed integer is %s than %s' % (('less', 'minimum') if x < low else ('greater', 'maximum')))
        raise OverflowError("can't convert negative value to unsigned int" if x < low else
                            'unsigned int is greater than maximum')
    return int(x)


class array:
    """array(typecode [, initializer]) -> array"""
    __module__ = 'array'
    __slots__ = ('_code', '_items', '__weakref__')
    __hash__ = None

    def __new__(cls, typecode, initializer=(), /, **kwds):
        if cls is array and kwds:
            raise TypeError('array.array() takes no keyword arguments')
        if not isinstance(typecode, str) or len(typecode) != 1:
            raise TypeError('array() argument 1 must be a unicode character, not ' + type(typecode).__name__)
        if typecode not in _sizes:
            raise ValueError('bad typecode (must be b, B, u, h, H, i, I, l, L, q, Q, f or d)')
        self = object.__new__(cls)
        self._code = typecode
        self._items = []
        if isinstance(initializer, str):
            if typecode != 'u':
                raise TypeError("cannot use a str to initialize an array with typecode '%s'" % typecode)
            self._items = list(initializer)
        elif isinstance(initializer, (bytes, bytearray)):
            self.frombytes(initializer)
        elif isinstance(initializer, array):
            if initializer._code == 'u' and typecode != 'u':
                raise TypeError("cannot use a unicode array to initialize an array with typecode '%s'" % typecode)
            if initializer._code == typecode:
                self._items = list(initializer._items)
            else:
                self.extend(initializer._items)
        else:
            self._items = [_checked(typecode, x) for x in initializer]
        return self

    @property
    def typecode(self):
        "the typecode character used to create the array"
        return self._code

    @property
    def itemsize(self):
        "the size, in bytes, of one array item"
        return _sizes[self._code]

    def append(self, v, /):
        "Append new value v to the end of the array."
        self._items.append(_checked(self._code, v))

    def extend(self, bb, /):
        "Append items to the end of the array."
        if isinstance(bb, array):
            if bb._code != self._code:
                raise TypeError('can only extend with array of same kind')
            self._items.extend(list(bb._items))
            return
        for x in bb:
            self._items.append(_checked(self._code, x))

    def fromlist(self, list, /):
        "Append items to array from list."
        if not isinstance(list, type([])):
            raise TypeError('arg must be list')
        self._items += [_checked(self._code, x) for x in list]

    def tolist(self):
        "Convert array to an ordinary list with the same items."
        return list(self._items)

    def _struct(self):
        return '%d%s' % (len(self._items), self._code)

    def tobytes(self):
        "Convert the array to an array of machine values and return the bytes representation."
        if self._code == 'u':
            return ''.join(self._items).encode('utf-32-le')
        return _struct.pack(self._struct(), *self._items)

    def __bytes__(self):
        return self.tobytes()

    def frombytes(self, buffer, /):
        "Appends items from the string, interpreting it as an array of machine values."
        if isinstance(buffer, str):
            raise TypeError("a bytes-like object is required, not 'str'")
        data = bytes(buffer)
        size = self.itemsize
        if len(data) % size:
            raise ValueError('bytes length not a multiple of item size')
        if self._code == 'u':
            self._items.extend(data.decode('utf-32-le'))
        else:
            self._items.extend(_struct.unpack('%d%s' % (len(data) // size, self._code), data))

    def tofile(self, f, /):
        "Write all items (as machine values) to the file object f."
        f.write(self.tobytes())

    def fromfile(self, f, n, /):
        "Read n objects from the file object f and append them to the end of the array."
        data = f.read(n * self.itemsize)
        self.frombytes(data[:len(data) // self.itemsize * self.itemsize])
        if len(data) < n * self.itemsize:
            raise EOFError('read() didn\'t return enough bytes')

    def tounicode(self):
        "Extends this array with data from the unicode string ustr."
        if self._code != 'u':
            raise ValueError("tounicode() may only be called on unicode type arrays ('u' or 'w')"
                             if False else "tounicode() may only be called on unicode type arrays")
        return ''.join(self._items)

    def fromunicode(self, ustr, /):
        "Extends this array with data from the unicode string ustr."
        if self._code != 'u':
            raise ValueError('fromunicode() may only be called on unicode type arrays')
        self._items.extend(ustr)

    def byteswap(self):
        "Byteswap all items of the array."
        n = self.itemsize
        data = self.tobytes()
        self._items = []
        self.frombytes(b''.join(data[i:i + n][::-1] for i in range(0, len(data), n)))

    def buffer_info(self):
        "Return a tuple (address, length) giving the current memory address and the length in items of the buffer."
        return id(self._items), len(self._items)

    def count(self, v, /):
        "Return number of occurrences of v in the array."
        return self._items.count(v)

    def index(self, v, start=0, stop=9223372036854775807, /):
        "Return index of first occurrence of v in the array."
        try:
            return self._items.index(v, start, stop)
        except ValueError:
            raise ValueError('array.index(x): x not in array') from None

    def insert(self, i, v, /):
        "Insert a new item v into the array before position i."
        self._items.insert(i, _checked(self._code, v))

    def pop(self, i=-1, /):
        "Return the i-th element and delete it from the array."
        if not self._items:
            raise IndexError('pop from empty array')
        try:
            return self._items.pop(i)
        except IndexError:
            raise IndexError('pop index out of range') from None

    def remove(self, v, /):
        "Remove the first occurrence of v in the array."
        try:
            self._items.remove(v)
        except ValueError:
            raise ValueError('array.remove(x): x not in array') from None

    def reverse(self):
        "Reverse the order of the items in the array."
        self._items.reverse()

    def _like(self, items):
        new = array(self._code)
        new._items = items
        return new

    def __copy__(self):
        "Return a copy of the array."
        return self._like(list(self._items))

    def __deepcopy__(self, unused, /):
        "Return a copy of the array."
        return self._like(list(self._items))

    def __len__(self):
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __contains__(self, x):
        return x in self._items

    def __getitem__(self, i):
        if isinstance(i, slice):
            return self._like(self._items[i])
        if not hasattr(type(i), '__index__'):
            raise TypeError('array indices must be integers')
        try:
            return self._items[i]
        except IndexError:
            raise IndexError('array index out of range') from None

    def __setitem__(self, i, v):
        if isinstance(i, slice):
            if not isinstance(v, array):
                raise TypeError('can only assign array (not "%s") to array slice' % type(v).__name__)
            if v._code != self._code:
                raise TypeError('bad argument type for built-in operation')
            self._items[i] = list(v._items)
            return
        if not hasattr(type(i), '__index__'):
            raise TypeError('array indices must be integers')
        v = _checked(self._code, v)
        try:
            self._items[i] = v
        except IndexError:
            raise IndexError('array assignment index out of range') from None

    def __delitem__(self, i):
        try:
            del self._items[i]
        except IndexError:
            raise IndexError('array assignment index out of range') from None

    def __add__(self, other):
        if not isinstance(other, array):
            raise TypeError('can only append array (not "%s") to array' % type(other).__name__)
        if other._code != self._code:
            raise TypeError('bad argument type for built-in operation')
        return self._like(self._items + other._items)

    def __iadd__(self, other):
        if not isinstance(other, array):
            raise TypeError('can only extend with array (not "%s")' % type(other).__name__)
        self.extend(other)
        return self

    def __mul__(self, n):
        if not isinstance(n, int):
            return NotImplemented
        return self._like(self._items * n)

    __rmul__ = __mul__

    def __imul__(self, n):
        if not isinstance(n, int):
            return NotImplemented
        self._items *= n
        return self

    def __eq__(self, other):
        return self._items == other._items if isinstance(other, array) else NotImplemented

    def __ne__(self, other):
        return self._items != other._items if isinstance(other, array) else NotImplemented

    def __lt__(self, other):
        return self._items < other._items if isinstance(other, array) else NotImplemented

    def __le__(self, other):
        return self._items <= other._items if isinstance(other, array) else NotImplemented

    def __gt__(self, other):
        return self._items > other._items if isinstance(other, array) else NotImplemented

    def __ge__(self, other):
        return self._items >= other._items if isinstance(other, array) else NotImplemented

    def __repr__(self):
        name = type(self).__name__
        if not self._items:
            return "%s('%s')" % (name, self._code)
        return "%s('%s', %r)" % (name, self._code, ''.join(self._items) if self._code == 'u' else self._items)

    def __reduce_ex__(self, protocol):
        return type(self), (self._code, list(self._items)), getattr(self, '__dict__', None) or None

    @classmethod
    def __class_getitem__(cls, item):
        return type(list[int])(cls, item)


ArrayType = array


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
