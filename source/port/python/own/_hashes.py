# The digests of _md5, _sha1, _sha2, _sha3 and _blake2: the hash functions that hashlib is made of.

from _loup import digest as _digest


def _bytes(data):
    if isinstance(data, str):
        raise TypeError('Strings must be encoded before hashing')
    try:
        return bytes(memoryview(data))
    except TypeError:
        raise TypeError('object supporting the buffer protocol required') from None


class Hash:
    """A hash object: it keeps the data until the digest is asked for."""
    __slots__ = ('_data',)

    def __init__(self, data):
        self._data = bytearray(data)

    def update(self, obj, /):
        """Update this hash object's state with the provided string."""
        self._data += _bytes(obj)

    def digest(self):
        """Return the digest value as a bytes object."""
        return self._sum(bytes(self._data))

    def hexdigest(self):
        """Return the digest value as a string of hexadecimal digits."""
        return self.digest().hex()

    def copy(self):
        """Return a copy of the hash object."""
        new = object.__new__(type(self))
        new._data = bytearray(self._data)
        return new

    def __repr__(self):
        return '<%s.%s object at %#x>' % (type(self).__module__, type(self).__name__, id(self))


def make(module, type_name, name, digest_size, block_size):
    """A type and its function for an algorithm that the interpreter has."""
    t = type(type_name, (Hash,), {
        '__module__': module, '__slots__': (), 'name': name, 'digest_size': digest_size, 'block_size': block_size,
        '_sum': lambda self, data: _digest(name, data)})

    def function(string=b'', *, usedforsecurity=True):
        return t(_bytes(string))
    function.__name__ = function.__qualname__ = name
    function.__module__ = module
    return t, function
