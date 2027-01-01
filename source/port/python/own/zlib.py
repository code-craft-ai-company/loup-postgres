"""The functions in this module allow compression and decompression using the
zlib library, which is based on GNU zip."""

# After Modules/zlibmodule.c; compressed data differ from those of zlib, and can be read by it.

from _loup import crc32 as _crc32, packer as _packer, unpacker as _unpacker

ZLIB_VERSION = ZLIB_RUNTIME_VERSION = '1.3'
DEFLATED, MAX_WBITS, DEF_MEM_LEVEL, DEF_BUF_SIZE = 8, 15, 8, 16384
Z_NO_FLUSH, Z_PARTIAL_FLUSH, Z_SYNC_FLUSH, Z_FULL_FLUSH, Z_FINISH, Z_BLOCK, Z_TREES = range(7)
Z_NO_COMPRESSION, Z_BEST_SPEED, Z_BEST_COMPRESSION, Z_DEFAULT_COMPRESSION = 0, 1, 9, -1
Z_DEFAULT_STRATEGY, Z_FILTERED, Z_HUFFMAN_ONLY, Z_RLE, Z_FIXED = range(5)


class error(Exception):
    __module__ = 'zlib'


def _wrap(wbits, reading):
    """0: zlib's head, 1: gzip's, 2: none, -1: whatever there is."""
    if -15 <= wbits <= -8:
        return 2
    if 8 <= wbits <= 15 or wbits == 0 and reading:
        return 0
    if 24 <= wbits <= 31:
        return 1
    if 40 <= wbits <= 47 and reading:
        return -1
    raise ValueError('Invalid initialization option')


def adler32(data, value=1, /):
    """Compute an Adler-32 checksum of data."""
    a, b = value & 0xffff, value >> 16 & 0xffff
    for x in bytes(memoryview(data)):
        a += x
        b += a
    return (b % 65521) << 16 | a % 65521


def crc32(data, value=0, /):
    """Compute a CRC-32 checksum of data."""
    return _crc32(data, value)


def compress(data, /, level=-1, wbits=15):
    """Returns a bytes object containing compressed data."""
    if not -1 <= level <= 9:
        raise error('Bad compression level')
    p = _packer(level, _wrap(wbits, False))
    return p.write(data) + p.end(True)


def decompress(data, /, wbits=15, bufsize=16384):
    """Returns a bytes object containing the uncompressed data."""
    d = decompressobj(wbits)
    r = d.decompress(data)
    if not d.eof:
        raise error('Error -5 while decompressing data: incomplete or truncated stream')
    return r


class Compress:
    __module__ = 'zlib'

    def __init__(self, level, wbits):
        if not -1 <= level <= 9:
            raise ValueError('Invalid initialization option')
        self._p = _packer(level, _wrap(wbits, False))

    def compress(self, data, /):
        return self._p.write(data)

    def flush(self, mode=Z_FINISH, /):
        if mode == Z_NO_FLUSH:
            return b''
        return self._p.end(mode == Z_FINISH)


def compressobj(level=-1, method=DEFLATED, wbits=15, memLevel=8, strategy=0, zdict=None):
    """Return a compressor object."""
    return Compress(level, wbits)


class Decompress:
    __module__ = 'zlib'

    def __init__(self, wbits):
        self._kind = _wrap(wbits, True)
        self._u = None
        self._ready = b''
        self.unused_data = b''
        self.unconsumed_tail = b''
        self.eof = False

    def decompress(self, data, /, max_length=0):
        if max_length < 0:
            raise ValueError('max_length must be non-negative')
        data = bytes(memoryview(data))
        if self.eof:
            self.unused_data += data
            return b''
        if self._u is None and data:
            kind = self._kind
            if kind < 0:
                kind = 1 if data[0] == 31 else 0
            self._u = _unpacker(kind)
        if data:
            r = self._u.write(data)
            if isinstance(r, str):
                raise error('Error -3 while decompressing data: ' + r)
            self._ready += r
            if self._u.done():
                self.eof = True
                self.unused_data = self._u.rest()
        out = self._ready
        if max_length:
            out, self._ready = out[:max_length], out[max_length:]
        else:
            self._ready = b''
        return out

    def flush(self, length=16384, /):
        out, self._ready = self._ready, b''
        return out


def decompressobj(wbits=15, zdict=b''):
    """Return a decompressor object."""
    return Decompress(wbits)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
