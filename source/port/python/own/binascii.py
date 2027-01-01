"""Conversion between binary data and ASCII"""

# After Modules/binascii.c.

from _loup import crc32, from_base64, to_base64


class Error(ValueError):
    pass


class Incomplete(Exception):
    pass


def _data(x):
    if isinstance(x, str):
        raise TypeError("a bytes-like object is required, not 'str'")
    return bytes(memoryview(x))


def _ascii(x):
    if isinstance(x, str):
        try:
            return x.encode('ascii')
        except UnicodeEncodeError:
            raise ValueError('string argument should contain only ASCII characters') from None
    try:
        return bytes(memoryview(x))
    except TypeError:
        raise TypeError("argument should be bytes, buffer or ASCII string, not '%s'" % type(x).__name__) from None


def hexlify(data, *args, **kwds):
    """Hexadecimal representation of binary data."""
    return _data(data).hex(*args, **kwds).encode()


b2a_hex = hexlify


def unhexlify(hexstr, /):
    """Binary data of hexadecimal representation."""
    s = _ascii(hexstr)
    if len(s) % 2:
        raise Error('Odd-length string')
    if s.strip(b'0123456789abcdefABCDEF') or not s.isalnum() and s:
        raise Error('Non-hexadecimal digit found')
    try:
        return bytes.fromhex(s.decode())
    except ValueError:
        raise Error('Non-hexadecimal digit found') from None


a2b_hex = unhexlify


def b2a_base64(data, /, *, newline=True):
    """Base64-code line of data."""
    r = to_base64(_data(data))
    return r + b'\n' if newline else r


def a2b_base64(data, /, *, strict_mode=False):
    """Decode a line of base64 data."""
    r = from_base64(_ascii(data), bool(strict_mode))
    if isinstance(r, str):
        raise Error(r)
    return r


def crc_hqx(data, crc, /):
    """Compute CRC-CCITT incrementally."""
    for b in _data(data):
        crc ^= b << 8
        for _ in range(8):
            crc = (crc << 1 ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xffff
    return crc & 0xffff


def b2a_uu(data, /, *, backtick=False):
    """Uuencode line of data."""
    data = _data(data)
    if len(data) > 45:
        raise Error('At most 45 bytes at once')

    def one(v):
        return 96 if v == 0 and backtick else v + 32
    out = bytearray((one(len(data)),))
    data += bytes(-len(data) % 3)
    for i in range(0, len(data), 3):
        v = data[i] << 16 | data[i + 1] << 8 | data[i + 2]
        out += bytes((one(v >> 18), one(v >> 12 & 63), one(v >> 6 & 63), one(v & 63)))
    return bytes(out) + b'\n'


def a2b_uu(data, /):
    """Decode a line of uuencoded data."""
    s = _ascii(data)
    n = (s[0] - 32) & 63 if s else 0
    out = bytearray()
    bits = have = 0
    i = 1
    while len(out) < n:
        c = s[i] if i < len(s) else 0
        i += 1
        if c in (0, 10, 13):
            c = 0
        else:
            if c < 32 or c > 96:
                raise Error('Illegal char')
            c = (c - 32) & 63
        bits = bits << 6 | c
        have += 6
        if have >= 8:
            have -= 8
            out.append(bits >> have & 255)
            bits &= (1 << have) - 1
    for c in s[i:]:
        if c not in (32, 96, 10, 13):
            raise Error('Trailing garbage')
    return bytes(out)


def a2b_qp(data, header=False):
    """Decode a string of qp-encoded data."""
    s = _ascii(data)
    out = bytearray()
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c == 61:
            i += 1
            if i >= n:
                break
            if s[i] in (10, 13):
                if s[i] != 10:
                    while i < n and s[i] != 10:
                        i += 1
                i += 1
            elif s[i] == 61:
                out.append(61)
                i += 1
            elif i + 1 < n and bytes(s[i:i + 2]).isalnum() and not bytes(s[i:i + 2]).strip(b'0123456789abcdefABCDEF'):
                out.append(int(s[i:i + 2], 16))
                i += 2
            else:
                out.append(61)
        elif header and c == 95:
            out.append(32)
            i += 1
        else:
            out.append(c)
            i += 1
    return bytes(out)


def b2a_qp(data, quotetabs=False, istext=True, header=False):
    """Encode a string using quoted-printable encoding."""
    s = _data(data)
    n = len(s)
    crlf = False
    k = s.find(b'\n')
    if k > 0 and s[k - 1] == 13:
        crlf = True
    end = b'\r\n' if crlf else b'\n'
    out = bytearray()
    line = 0
    i = 0
    while i < n:
        c = s[i]
        last = i + 1 == n
        if (c > 126 or c == 61 or header and c == 95 or
                c == 46 and line == 0 and (last or s[i + 1] in (0, 10, 13)) or
                not istext and c in (10, 13) or c in (9, 32) and last or
                c < 33 and c not in (9, 10, 13, 32) or
                c < 33 and (quotetabs or not quotetabs and c not in (9, 32)) and c not in (10, 13)):
            if line + 3 >= 76:
                out += b'=' + end
                line = 0
            out += b'=%02X' % c
            line += 3
            i += 1
        elif istext and (c == 10 or c == 13 and not last and s[i + 1] == 10):
            line = 0
            if out and out[-1] in (9, 32):
                c2 = out.pop()
                out += b'=%02X' % c2
            out += end
            i += 2 if c == 13 else 1
        else:
            if not last and s[i + 1] != 10 and line + 1 >= 76:
                out += b'=' + end
                line = 0
            line += 1
            if header and c == 32:
                out.append(95)
            else:
                out.append(c)
            i += 1
    return bytes(out)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
