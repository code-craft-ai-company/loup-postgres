# The module _codecs (after Modules/_codecsmodule.c and Python/codecs.c).

_search = []
_cache = {}


def register(search_function, /):
    """Register a codec search function."""
    if not callable(search_function):
        raise TypeError('argument must be callable')
    _search.append(search_function)


def unregister(search_function, /):
    """Unregister a codec search function and clear the registry's cache."""
    if search_function in _search:
        _search.remove(search_function)
        _cache.clear()


def lookup(encoding, /):
    """Looks up a codec tuple in the Python codec registry and returns a CodecInfo object."""
    name = encoding.lower().replace(' ', '-')
    if name in _cache:
        return _cache[name]
    if not _search:
        import encodings
    for f in _search:
        r = f(name)
        if r is not None:
            if not isinstance(r, tuple) or len(r) != 4:
                raise TypeError('codec search functions must return 4-tuples')
            _cache[name] = r
            return r
    raise LookupError('unknown encoding: ' + encoding)


def _run(f, obj, errors, encoding, how):
    r = f(obj, errors)
    if not isinstance(r, tuple) or len(r) != 2:
        raise TypeError('%sr must return a tuple (object, integer)' % how)
    return r[0]


def encode(obj, encoding='utf-8', errors='strict'):
    """Encodes obj using the codec registered for encoding."""
    return _run(lookup(encoding)[0], obj, errors, encoding, 'encode')


def decode(obj, encoding='utf-8', errors='strict'):
    """Decodes obj using the codec registered for encoding."""
    return _run(lookup(encoding)[1], obj, errors, encoding, 'decode')


def _strict(e):
    if isinstance(e, BaseException):
        raise e
    raise TypeError('codec must pass exception instance')


def _unicode_error(e):
    if not isinstance(e, (UnicodeEncodeError, UnicodeDecodeError, UnicodeTranslateError)):
        raise TypeError("don't know how to handle %s in error callback" % type(e).__name__)


def _ignore(e):
    _unicode_error(e)
    return '', e.end


def _replace(e):
    _unicode_error(e)
    n = e.end - e.start
    if isinstance(e, UnicodeEncodeError):
        return '?' * n, e.end
    return '\ufffd' * (n if isinstance(e, UnicodeTranslateError) else 1), e.end


def _xmlcharrefreplace(e):
    if not isinstance(e, UnicodeEncodeError):
        raise TypeError("don't know how to handle %s in error callback" % type(e).__name__)
    return ''.join('&#%d;' % ord(c) for c in e.object[e.start:e.end]), e.end


def _escaped(c):
    c = ord(c)
    return '\\x%02x' % c if c < 256 else '\\u%04x' % c if c < 65536 else '\\U%08x' % c


def _backslashreplace(e):
    _unicode_error(e)
    if isinstance(e, UnicodeDecodeError):
        return ''.join('\\x%02x' % b for b in e.object[e.start:e.end]), e.end
    return ''.join(map(_escaped, e.object[e.start:e.end])), e.end


def _namereplace(e):
    if not isinstance(e, UnicodeEncodeError):
        raise TypeError("don't know how to handle %s in error callback" % type(e).__name__)
    import unicodedata
    out = []
    for c in e.object[e.start:e.end]:
        name = unicodedata.name(c, None)
        out.append('\\N{%s}' % name if name else _escaped(c))
    return ''.join(out), e.end


def _surrogateescape(e):
    _unicode_error(e)
    part = e.object[e.start:e.end]
    if isinstance(e, UnicodeEncodeError):
        out = []
        for c in part:
            if not 0xdc80 <= ord(c) <= 0xdcff:
                raise e
            out.append(ord(c) - 0xdc00)
        return bytes(out), e.end
    out = ''
    for b in part[:4]:
        if b < 128:
            break
        out += chr(0xdc00 + b)
    if not out:
        raise e
    return out, e.start + len(out)


def _surrogatepass(e):
    _unicode_error(e)
    if isinstance(e, UnicodeEncodeError):
        out = b''
        for c in e.object[e.start:e.end]:
            c = ord(c)
            if not 0xd800 <= c <= 0xdfff:
                raise e
            out += bytes((0xe0 | c >> 12, 0x80 | c >> 6 & 63, 0x80 | c & 63))
        return out, e.end
    b = e.object[e.start:e.start + 3]
    if len(b) == 3 and b[0] & 0xf0 == 0xe0 and b[1] & 0xc0 == 0x80 and b[2] & 0xc0 == 0x80:
        c = (b[0] & 15) << 12 | (b[1] & 63) << 6 | b[2] & 63
        if 0xd800 <= c <= 0xdfff:
            return chr(c), e.start + 3
    raise e


_errors = {'strict': _strict, 'ignore': _ignore, 'replace': _replace, 'xmlcharrefreplace': _xmlcharrefreplace,
           'backslashreplace': _backslashreplace, 'namereplace': _namereplace, 'surrogateescape': _surrogateescape,
           'surrogatepass': _surrogatepass}


def register_error(errors, handler, /):
    """Register the specified error handler under the name errors."""
    if not callable(handler):
        raise TypeError('handler must be callable')
    _errors[errors] = handler


def lookup_error(name, /):
    """lookup_error(errors) -> handler"""
    try:
        return _errors[name]
    except KeyError:
        raise LookupError("unknown error handler name '%s'" % name) from None


def _pair(name):
    def encoder(str, errors=None, /):
        return str.encode(name, errors or 'strict'), len(str)

    def decoder(data, errors=None, final=True, /):
        return _partial(bytes(data), name, errors or 'strict', final)
    return encoder, decoder


def _partial(data, name, errors, final):
    if not final:
        # an unfinished character at the end is left for the next call
        n = len(data)
        if name.startswith('utf-8'):
            k = n
            while k > 0 and n - k < 3 and data[k - 1] & 0xc0 == 0x80:
                k -= 1
            if k > 0 and data[k - 1] >= 0xc2:
                c = data[k - 1]
                if n - k + 1 < (2 if c < 0xe0 else 3 if c < 0xf0 else 4 if c < 0xf5 else 0):
                    n = k - 1
        elif name.startswith('utf-16'):
            n -= n % 2
            if n >= 2 and data[n - 2 if name.endswith('be') else n - 1] & 0xfc == 0xd8:
                n -= 2
        elif name.startswith('utf-32'):
            n -= n % 4
        data = data[:n]
    return data.decode(name, errors), len(data)


utf_8_encode, utf_8_decode = _pair('utf-8')
utf_16_encode, utf_16_decode = _pair('utf-16')
utf_16_le_encode, utf_16_le_decode = _pair('utf-16-le')
utf_16_be_encode, utf_16_be_decode = _pair('utf-16-be')
utf_32_encode, utf_32_decode = _pair('utf-32')
utf_32_le_encode, utf_32_le_decode = _pair('utf-32-le')
utf_32_be_encode, utf_32_be_decode = _pair('utf-32-be')
ascii_encode, ascii_decode = _pair('ascii')
latin_1_encode, latin_1_decode = _pair('latin-1')


def _ex(data, errors, byteorder, final, name, marks):
    data = bytes(data)
    used = 0
    if byteorder == 0:
        for mark, order in marks:
            if data.startswith(mark):
                byteorder = order
                used = len(mark)
                break
        else:
            byteorder = 0
    text, n = _partial(data[used:], name + ('-be' if byteorder > 0 else '-le'), errors or 'strict', final)
    return text, n + used, byteorder


def utf_16_ex_decode(data, errors=None, byteorder=0, final=False, /):
    return _ex(data, errors, byteorder, final, 'utf-16', ((b'\xff\xfe', -1), (b'\xfe\xff', 1)))


def utf_32_ex_decode(data, errors=None, byteorder=0, final=False, /):
    return _ex(data, errors, byteorder, final, 'utf-32', ((b'\xff\xfe\0\0', -1), (b'\0\0\xfe\xff', 1)))


def readbuffer_encode(data, errors=None, /):
    data = data.encode() if isinstance(data, str) else bytes(data)
    return data, len(data)


def escape_encode(data, errors=None, /):
    if not isinstance(data, bytes):
        raise TypeError('escape_encode() argument 1 must be bytes, not ' + type(data).__name__)
    out = []
    for b in data:
        if b in (39, 92):
            out.append('\\' + chr(b))
        elif b in (9, 10, 13):
            out.append({9: '\\t', 10: '\\n', 13: '\\r'}[b])
        elif b < 32 or b >= 127:
            out.append('\\x%02x' % b)
        else:
            out.append(chr(b))
    return ''.join(out).encode(), len(data)


_simple = {10: b'', 92: b'\\', 39: b"'", 34: b'"', 98: b'\b', 102: b'\f', 116: b'\t', 110: b'\n', 114: b'\r', 118: b'\v',
           97: b'\a'}


def escape_decode(data, errors=None, /):
    if isinstance(data, str):
        data = data.encode()
    out = bytearray()
    i = 0
    n = len(data)
    while i < n:
        c = data[i]
        i += 1
        if c != 92:
            out.append(c)
            continue
        if i >= n:
            raise ValueError('Trailing \\ in string')
        c = data[i]
        i += 1
        if c in _simple:
            out += _simple[c]
        elif 48 <= c <= 55:
            v = c - 48
            for _ in range(2):
                if i < n and 48 <= data[i] <= 55:
                    v = v * 8 + data[i] - 48
                    i += 1
            out.append(v & 255)
        elif c == 120:
            try:
                h = data[i:i + 2].decode()
                if len(h) != 2 or not h.isalnum():
                    raise ValueError
                out.append(int(h, 16))
                i += 2
            except ValueError:
                if errors in (None, 'strict'):
                    raise ValueError('invalid \\x escape at position %d' % (i - 2)) from None
                if errors == 'replace':
                    out += b'?'
                elif errors != 'ignore':
                    raise ValueError('decoding error; unknown error handling code: %.400s' % errors) from None
                if i < n and chr(data[i]) in '0123456789abcdefABCDEF':
                    i += 1
        else:
            out += b'\\' + bytes((c,))
    return bytes(out), n


def charmap_build(map, /):
    return {ord(c): i for i, c in enumerate(map) if c != '\ufffe'}


def _encode(obj, encoding, errors):
    """str.encode() of an encoding that the interpreter has not built in."""
    f = lookup(encoding)
    if not getattr(f, '_is_text_encoding', True):
        raise LookupError("'%s' is not a text encoding; use codecs.encode() to handle arbitrary codecs" % encoding)
    r = _run(f[0], obj, errors, encoding, 'encode')
    if not isinstance(r, bytes):
        raise TypeError("'%s' encoder returned '%s' instead of 'bytes'; use codecs.encode() to encode to arbitrary types"
                        % (encoding, type(r).__name__))
    return r


def _decode(obj, encoding, errors):
    """bytes.decode() of an encoding that the interpreter has not built in."""
    f = lookup(encoding)
    if not getattr(f, '_is_text_encoding', True):
        raise LookupError("'%s' is not a text encoding; use codecs.decode() to handle arbitrary codecs" % encoding)
    r = _run(f[1], obj, errors, encoding, 'decode')
    if not isinstance(r, str):
        raise TypeError("'%s' decoder returned '%s' instead of 'str'; use codecs.decode() to decode to arbitrary types"
                        % (encoding, type(r).__name__))
    return r


def _encode_with(text, encoding, errors):
    """str.encode() with an error handler that only Python code knows."""
    out = []
    at = 0
    enc = encoding
    while True:
        try:
            out.append(text[at:].encode(enc))
            return b''.join(out)
        except UnicodeEncodeError as e:
            start, end, why, name = e.start + at, e.end + at, e.reason, e.encoding
        out.append(text[at:start].encode(enc))
        if enc.lower().replace('-', '').replace('_', '') in ('utf16', 'utf32'):
            enc = enc + '-le'
        part, at = _handled(UnicodeEncodeError(name, text, start, end, why), errors)
        out.append(part if isinstance(part, bytes) else part.encode(enc))


def _decode_with(data, encoding, errors):
    """bytes.decode() with an error handler that only Python code knows."""
    data = bytes(data)
    out = []
    at = 0
    while True:
        try:
            out.append(data[at:].decode(encoding))
            return ''.join(out)
        except UnicodeDecodeError as e:
            start, end, why, name = e.start + at, e.end + at, e.reason, e.encoding
        out.append(data[at:start].decode(encoding))
        part, at = _handled(UnicodeDecodeError(name, data, start, end, why), errors)
        out.append(part)


def _hex(text):
    return text and not text.strip('0123456789abcdefABCDEF')


def _unicode_escape(data, errors, final, raw):
    data = data.encode() if isinstance(data, str) else bytes(data)
    errors = errors or 'strict'
    name = 'rawunicodeescape' if raw else 'unicodeescape'
    text = data.decode('latin-1')
    n = len(text)
    out = []
    i = 0
    while i < n:
        j = text.find('\\', i)
        if j < 0:
            out.append(text[i:])
            break
        out.append(text[i:j])
        i = j
        if i + 1 >= n:
            if not final:
                return ''.join(out), i
            if raw:
                out.append('\\')
                break
            part, i = _handled(UnicodeDecodeError(name, data, i, n, '\\ at end of string'), errors)
            out.append(part)
            continue
        c = text[i + 1]
        size = {'x': 2, 'u': 4, 'U': 8}.get(c, 0)
        if raw and c == 'x':
            size = 0
        if size:
            k = i + 2
            while k < n and k < i + 2 + size and _hex(text[k]):
                k += 1
            if k == i + 2 + size:
                code = int(text[i + 2:k], 16)
                if code <= 0x10ffff:
                    out.append(chr(code))
                    i = k
                    continue
                why = '\\Uxxxxxxxx out of range' if raw else 'illegal Unicode character'
            else:
                if k == n and not final:
                    return ''.join(out), i
                why = 'truncated ' + {'x': '\\xXX', 'u': '\\uXXXX', 'U': '\\UXXXXXXXX'}[c]
                why += '' if raw and c == 'U' else ' escape' if not raw else ''
            part, i = _handled(UnicodeDecodeError(name, data, i, k, why), errors)
            out.append(part)
            continue
        if raw:
            out.append('\\' + c)
            i += 2
            continue
        i += 2
        b = ord(c)
        if b in _simple:
            out.append(_simple[b].decode())
        elif '0' <= c <= '7':
            k = i
            while k < n and k < i + 2 and '0' <= text[k] <= '7':
                k += 1
            out.append(chr(int(text[i - 1:k], 8)))
            i = k
        elif c == 'N':
            k = text.find('}', i)
            why = 'malformed \\N character escape'
            if text[i:i + 1] == '{' and k > i + 1:
                import unicodedata
                try:
                    out.append(unicodedata.lookup(text[i + 1:k]))
                    i = k + 1
                    continue
                except KeyError:
                    why = 'unknown Unicode character name'
                    i = k + 1
            elif k < 0 and not final:
                return ''.join(out), i - 2
            part, i = _handled(UnicodeDecodeError(name, data, j, i, why), errors)
            out.append(part)
        else:
            out.append('\\' + c)
    return ''.join(out), n


def unicode_escape_decode(data, errors=None, final=True, /):
    return _unicode_escape(data, errors, final, False)


def raw_unicode_escape_decode(data, errors=None, final=True, /):
    return _unicode_escape(data, errors, final, True)


def unicode_escape_encode(str, errors=None, /):
    out = []
    for c in str:
        if c == '\\':
            out.append('\\\\')
        elif c in '\t\n\r':
            out.append({'\t': '\\t', '\n': '\\n', '\r': '\\r'}[c])
        else:
            out.append(c if ' ' <= c < '\x7f' else _escaped(c))
    return ''.join(out).encode('ascii'), len(str)


def raw_unicode_escape_encode(str, errors=None, /):
    return ''.join(c if c < '\u0100' else _escaped(c) for c in str).encode('latin-1'), len(str)


_base64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
_direct = _base64[:-2] + "'(),-./:? \t\n\r" + '!"#$%&*;<=>@[]^_`{|}'


def utf_7_encode(str, errors=None, /):
    out = []
    run = []

    def finish(after):
        if not run:
            return
        data = ''.join(run).encode('utf-16-be', 'surrogatepass')
        run.clear()
        bits = int.from_bytes(data, 'big')
        n = len(data) * 8
        pad = -n % 6
        bits <<= pad
        out.append('+' + ''.join(_base64[bits >> k & 63] for k in range(n + pad - 6, -1, -6)))
        if after == '' or after in _base64 or after == '-':
            out.append('-')
    for c in str:
        if c in _direct:
            finish(c)
            out.append(c)
        elif c == '+' and not run:
            out.append('+-')
        else:
            run.append(c)
    finish('')
    return ''.join(out).encode('ascii'), len(str)


def utf_7_decode(data, errors=None, final=False, /):
    data = bytes(data)
    errors = errors or 'strict'
    out = []
    i = 0
    n = len(data)
    while i < n:
        c = data[i]
        if c != 43:
            if c < 128:
                out.append(chr(c))
                i += 1
            else:
                part, i = _handled(UnicodeDecodeError('utf7', data, i, i + 1, 'unexpected special character'), errors)
                out.append(part)
            continue
        k = i + 1
        while k < n and chr(data[k]) in _base64:
            k += 1
        if k == n and not final:
            return ''.join(out), i
        if k == i + 1:
            if k < n and data[k] == 45:
                out.append('+')
                i = k + 1
            else:
                part, i = _handled(UnicodeDecodeError('utf7', data, i, k if k == n else k + 1, 'unterminated shift sequence'
                                                      if k == n else 'ill-formed sequence'), errors)
                out.append(part)
            continue
        bits = 0
        for b in data[i + 1:k]:
            bits = bits << 6 | _base64.index(chr(b))
        size = (k - i - 1) * 6
        pad = size % 16
        why = ''
        if pad >= 6:
            why = 'partial character in base-64 sequence'
        elif bits & (1 << pad) - 1:
            why = 'non-zero padding bits in base-64 sequence'
        out.append((bits >> pad).to_bytes((size - pad) // 8, 'big').decode('utf-16-be', 'surrogatepass'))
        if k == n and why == '':
            part, k = _handled(UnicodeDecodeError('utf7', data, i, n, 'unterminated shift sequence'), errors)
            out.append(part)
        elif why:
            part, k = _handled(UnicodeDecodeError('utf7', data, i, k + 1, why), errors)
            out.append(part)
        elif data[k] == 45:
            k += 1
        i = k
    return ''.join(out), n


def _handled(e, errors):
    r = lookup_error(errors)(e)
    if not isinstance(r, tuple) or len(r) != 2 or not isinstance(r[1], int):
        raise TypeError('encoding error handler must return (str/bytes, int) tuple' if isinstance(e, UnicodeEncodeError)
                        else 'decoding error handler must return (str, int) tuple')
    text, at = r
    return text, at + len(e.object) if at < 0 else at


def charmap_encode(str, errors=None, mapping=None, /):
    if mapping is None:
        return latin_1_encode(str, errors)
    out = bytearray()
    i = 0

    def one(c):
        try:
            v = mapping[ord(c)]
        except LookupError:
            return False
        if v is None:
            return False
        if isinstance(v, int):
            if not 0 <= v < 256:
                raise TypeError('character mapping must be in range(256)')
            out.append(v)
        elif isinstance(v, bytes):
            out.extend(v)
        else:
            raise TypeError('character mapping must return integer, bytes or None, not ' + type(v).__name__)
        return True
    while i < len(str):
        if one(str[i]):
            i += 1
            continue
        j = i + 1
        while j < len(str):
            try:
                if mapping[ord(str[j])] is not None:
                    break
            except LookupError:
                pass
            j += 1
        e = UnicodeEncodeError('charmap', str, i, j, 'character maps to <undefined>')
        text, i = _handled(e, errors or 'strict')
        if isinstance(text, bytes):
            out.extend(text)
        else:
            for c in text:
                if not one(c):
                    raise e
    return bytes(out), len(str)


def charmap_decode(data, errors=None, mapping=None, /):
    data = bytes(data)
    if mapping is None:
        return latin_1_decode(data, errors)
    out = []
    i = 0
    while i < len(data):
        try:
            v = mapping[data[i]]
        except LookupError:
            v = None
        if v is None or v == '\ufffe' or v == 0xfffe:
            text, i = _handled(UnicodeDecodeError('charmap', data, i, i + 1, 'character maps to <undefined>'), errors or 'strict')
            out.append(text)
            continue
        if isinstance(v, int):
            if not 0 <= v <= 0x10ffff:
                raise TypeError('character mapping must be in range(0x110000)')
            v = chr(v)
        elif not isinstance(v, str):
            raise TypeError('character mapping must return integer, None or str')
        out.append(v)
        i += 1
    return ''.join(out), len(data)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
