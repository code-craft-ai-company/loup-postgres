# The module _hashlib, which is OpenSSL's digests in Python: here those of the modules _md5, _sha1, ...

import _blake2
import _md5
import _sha1
import _sha2
import _sha3
from _hashes import Hash as _Hash, _bytes
from _loup import native as _mark_native

_algorithms = {
    'md5': _md5.md5, 'sha1': _sha1.sha1, 'sha224': _sha2.sha224, 'sha256': _sha2.sha256, 'sha384': _sha2.sha384,
    'sha512': _sha2.sha512, 'sha3_224': _sha3.sha3_224, 'sha3_256': _sha3.sha3_256, 'sha3_384': _sha3.sha3_384,
    'sha3_512': _sha3.sha3_512, 'shake_128': _sha3.shake_128, 'shake_256': _sha3.shake_256, 'blake2b': _blake2.blake2b,
    'blake2s': _blake2.blake2s}
openssl_md_meth_names = frozenset(_algorithms)
_GIL_MINSIZE = 2048


class UnsupportedDigestmodError(ValueError):
    __module__ = '_hashlib'


class HASH:
    """A hash is an object used to calculate a checksum of a string of information."""
    __module__ = '_hashlib'
    __slots__ = ('_h', 'name', 'digest_size', 'block_size')

    def __init__(self, h):
        self._h, self.name, self.digest_size, self.block_size = h, h.name, h.digest_size, h.block_size

    def update(self, obj, /):
        """Update this hash object's state with the provided string."""
        self._h.update(obj)

    def digest(self):
        """Return the digest value as a bytes object."""
        return self._h.digest()

    def hexdigest(self):
        """Return the digest value as a string of hexadecimal digits."""
        return self._h.hexdigest()

    def copy(self):
        """Return a copy of the hash object."""
        return type(self)(self._h.copy())

    def __repr__(self):
        return '<%s _hashlib.%s object @ %#x>' % (self.name, type(self).__name__, id(self))


class HASHXOF(HASH):
    __module__ = '_hashlib'
    __slots__ = ()

    def digest(self, length, /):
        """Return the digest value as a bytes object."""
        return self._h.digest(length)

    def hexdigest(self, length, /):
        """Return the digest value as a string of hexadecimal digits."""
        return self._h.hexdigest(length)


def new(name, string=b'', *, usedforsecurity=True):
    """Return a new hash object using the named algorithm."""
    make = _algorithms.get(name.lower())
    if make is None:
        raise ValueError('unsupported hash type ' + name)
    return (HASHXOF if name.lower().startswith('shake') else HASH)(make(string))


def _openssl(name):
    def function(string=b'', *, usedforsecurity=True):
        return new(name, string)
    function.__name__ = function.__qualname__ = 'openssl_' + name
    return function


for _n in _algorithms:
    if not _n.startswith('blake'):
        globals()['openssl_' + _n] = _openssl(_n)
del _n


def _hmac(name, key):
    """The function that makes the HMAC of a message."""
    make = _algorithms.get(name)
    if make is None:
        raise ValueError('unsupported hash type ' + str(name))
    h = make(b'')
    if len(key) > h.block_size:
        key = make(key).digest()
    key = key.ljust(h.block_size, b'\0')
    inner, outer = bytes(x ^ 0x36 for x in key), bytes(x ^ 0x5c for x in key)
    return lambda data: make(outer + make(inner + data).digest()).digest()


def _name(digestmod):
    if isinstance(digestmod, str):
        return digestmod.lower()
    name = getattr(digestmod, '__name__', '')
    if name.startswith('openssl_') and name[8:] in _algorithms:
        return name[8:]
    raise UnsupportedDigestmodError('Unsupported digestmod %r' % (digestmod,))


def hmac_digest(key, msg, digest):
    """Single-shot HMAC."""
    return _hmac(_name(digest), _bytes(key))(_bytes(msg))


class HMAC:
    """The object used to calculate HMAC of a message."""
    __module__ = '_hashlib'
    __slots__ = ('_f', '_data', 'name', 'digest_size', 'block_size')

    def update(self, msg):
        """Update the HMAC object with msg."""
        self._data += _bytes(msg)

    def digest(self):
        """Return the digest of the bytes passed to the update() method so far."""
        return self._f(bytes(self._data))

    def hexdigest(self):
        """Return hexadecimal digest of the bytes passed to the update() method so far."""
        return self.digest().hex()

    def copy(self):
        """Return a copy ("clone") of the HMAC object."""
        r = object.__new__(HMAC)
        r._f, r._data, r.name, r.digest_size, r.block_size = (
            self._f, bytearray(self._data), self.name, self.digest_size, self.block_size)
        return r

    def __repr__(self):
        return '<%s HMAC object @ %#x>' % (self.name[5:], id(self))


def hmac_new(key, msg=b'', digestmod=None):
    """Return a new hmac object."""
    if digestmod is None:
        raise TypeError("Missing required parameter 'digestmod'.")
    name = _name(digestmod)
    r = object.__new__(HMAC)
    r._f = _hmac(name, _bytes(key))
    h = _algorithms[name](b'')
    r._data, r.name, r.digest_size, r.block_size = bytearray(_bytes(msg)), 'hmac-' + name, h.digest_size, h.block_size
    return r


def pbkdf2_hmac(hash_name, password, salt, iterations, dklen=None):
    """Password based key derivation function 2 (PKCS #5 v2.0) with HMAC as pseudorandom function."""
    if hash_name not in _algorithms:
        raise ValueError('unsupported hash type ' + hash_name)
    f = _hmac(hash_name, _bytes(password))
    if iterations < 1:
        raise ValueError('iteration value must be great than 0.')
    size = _algorithms[hash_name](b'').digest_size
    if dklen is None:
        dklen = size
    if dklen < 1:
        raise ValueError('key length must be greater than 0.')
    out, salt = b'', _bytes(salt)
    for block in range(1, (dklen + size - 1) // size + 1):
        u = f(salt + block.to_bytes(4, 'big'))
        total = int.from_bytes(u, 'big')
        for _ in range(iterations - 1):
            u = f(u)
            total ^= int.from_bytes(u, 'big')
        out += total.to_bytes(size, 'big')
    return out[:dklen]


def scrypt(password, *, salt, n, r, p, maxmem=0, dklen=64):
    """scrypt password-based key derivation function (RFC 7914)."""
    if n < 2 or n & n - 1:
        raise ValueError('n must be a power of 2.')
    if maxmem == 0:
        maxmem = 32 * 1024 * 1024
    if 128 * r * (n + p + 2) > maxmem:
        raise ValueError('Invalid parameter combination for n, r, p, maxmem.')
    m32 = 0xffffffff

    def salsa(x):
        w = list(x)
        for _ in range(4):
            for a, b, c, d in ((0, 4, 8, 12), (5, 9, 13, 1), (10, 14, 2, 6), (15, 3, 7, 11),
                               (0, 1, 2, 3), (5, 6, 7, 4), (10, 11, 8, 9), (15, 12, 13, 14)):
                t = w[a] + w[d] & m32
                w[b] ^= (t << 7 | t >> 25) & m32
                t = w[b] + w[a] & m32
                w[c] ^= (t << 9 | t >> 23) & m32
                t = w[c] + w[b] & m32
                w[d] ^= (t << 13 | t >> 19) & m32
                t = w[d] + w[c] & m32
                w[a] ^= (t << 18 | t >> 14) & m32
        return [a + b & m32 for a, b in zip(w, x)]

    def mix(b):
        x, even, odd = b[-16:], [], []
        for i in range(0, 32 * r, 16):
            x = salsa([s ^ t for s, t in zip(x, b[i:i + 16])])
            (odd if i & 16 else even).extend(x)
        return even + odd
    raw = pbkdf2_hmac('sha256', password, salt, 1, p * 128 * r)
    out = b''
    for i in range(p):
        piece = raw[i * 128 * r:(i + 1) * 128 * r]
        x = [int.from_bytes(piece[k:k + 4], 'little') for k in range(0, len(piece), 4)]
        seen = []
        for _ in range(n):
            seen.append(x)
            x = mix(x)
        for _ in range(n):
            x = mix([s ^ t for s, t in zip(x, seen[x[-16] & n - 1])])
        out += b''.join(v.to_bytes(4, 'little') for v in x)
    return pbkdf2_hmac('sha256', password, out, 1, dklen)


def get_fips_mode():
    return 0


def compare_digest(a, b, /):
    """Return 'a == b'."""
    from _operator import _compare_digest
    return _compare_digest(a, b)


_mark_native(globals())
