"""This module provides access to the Unicode Character Database which
defines character properties for all Unicode characters. The data in
this database is based on the UnicodeData.txt file version
15.0.0 which is publicly available from the Unicode website.

The module uses the same names and symbols as defined by the
UnicodeData File Format 15.0.0."""

# After Modules/unicodedata.c; the data is in _ucd.py and _ucd_names.py.

from _loup import normalize as _normalize

unidata_version = '15.0.0'
_none = object()
_tables = {}


def _code(name, c):
    if not isinstance(c, str):
        raise TypeError('%s() argument must be a unicode character, not %s' % (name, type(c).__name__))
    if len(c) != 1:
        raise TypeError('%s() argument must be a unicode character, not str' % name)
    return ord(c)


def _first(name, c):
    if not isinstance(c, str) or len(c) != 1:
        raise TypeError('%s() argument 1 must be a unicode character, not %s' % (name, type(c).__name__))
    return ord(c)


def _run(name, code):
    """The value of a property that is kept as runs."""
    t = _tables.get(name)
    if t is None:
        import _ucd
        starts, values, at = [], [], 0
        for w in getattr(_ucd, name).split():
            step, _, v = w.partition(':')
            at += int(step, 16)
            starts.append(at)
            values.append(v)
        t = _tables[name] = starts, values
    from bisect import bisect_right
    return t[1][bisect_right(t[0], code) - 1]


def _one(name, code):
    """The value of a property that few characters have, or None."""
    t = _tables.get(name)
    if t is None:
        import _ucd
        t, at = {}, 0
        for w in getattr(_ucd, name).split():
            step, _, v = w.partition(':')
            at += int(step, 16)
            t[at] = v
        _tables[name] = t
    return t.get(code)


def category(chr, /):
    """Returns the general category assigned to the character chr as string."""
    return _run('category', _code('category', chr))


def bidirectional(chr, /):
    """Returns the bidirectional class assigned to the character chr as string."""
    return _run('bidirectional', _code('bidirectional', chr))


def combining(chr, /):
    """Returns the canonical combining class assigned to the character chr as integer."""
    return int(_run('combining', _code('combining', chr)))


def east_asian_width(chr, /):
    """Returns the east asian width assigned to the character chr as string."""
    return _run('east_asian_width', _code('east_asian_width', chr))


def mirrored(chr, /):
    """Returns the mirrored property assigned to the character chr as integer."""
    return int(_run('mirrored', _code('mirrored', chr)))


def decomposition(chr, /):
    """Returns the character decomposition mapping assigned to the character chr as string."""
    v = _one('decomposition', _code('decomposition', chr))
    return '' if v is None else v.replace('_', ' ')


def decimal(chr, default=_none, /):
    """Converts a Unicode character into its equivalent decimal value."""
    v = _one('decimal', _first('decimal', chr))
    if v is not None:
        return int(v)
    if default is _none:
        raise ValueError('not a decimal')
    return default


def digit(chr, default=_none, /):
    """Converts a Unicode character into its equivalent digit value."""
    v = _one('digit', _first('digit', chr))
    if v is not None:
        return int(v)
    if default is _none:
        raise ValueError('not a digit')
    return default


def numeric(chr, default=_none, /):
    """Converts a Unicode character into its equivalent numeric value."""
    v = _one('numeric', _first('numeric', chr))
    if v is not None:
        above, _, below = v.partition('/')
        return int(above) / int(below or 1)
    if default is _none:
        raise ValueError('not a numeric character')
    return default


_ideographs = ((0x3400, 0x4dbf), (0x4e00, 0x9fff), (0x20000, 0x2a6df), (0x2a700, 0x2b739), (0x2b740, 0x2b81d),
               (0x2b820, 0x2cea1), (0x2ceb0, 0x2ebe0), (0x30000, 0x3134a), (0x31350, 0x323af))
_lead = 'G GG N D DD R M B BB S SS  J JJ C K T P H'.split(' ')
_vowel = 'A AE YA YAE EO E YEO YE O WA WAE OE YO U WEO WE WI YU EU YI I'.split(' ')
_trail = ' G GG GS N NJ NH D L LG LM LB LS LT LP LH M B BS S SS NG J C K T P H'.split(' ')


def _names():
    from _ucd_names import names
    return names


def name(chr, default=_none, /):
    """Returns the name assigned to the character chr as a string."""
    c = _first('name', chr)
    if 0xac00 <= c <= 0xd7a3:
        s = c - 0xac00
        return 'HANGUL SYLLABLE ' + _lead[s // 588] + _vowel[s % 588 // 28] + _trail[s % 28]
    for a, b in _ideographs:
        if a <= c <= b:
            return 'CJK UNIFIED IDEOGRAPH-%04X' % c
    text = _names()
    key = '\n%X:' % c
    i = text.find(key)
    if i >= 0:
        return text[i + len(key):text.index('\n', i + 1)]
    if default is _none:
        raise ValueError('no such name')
    return default


def lookup(name, /):
    """Look up character by name."""
    wanted = name.upper()
    try:
        if name.startswith('HANGUL SYLLABLE '):
            s = name[16:]
            for i in sorted(range(19), key=lambda i: -len(_lead[i])):
                if s.startswith(_lead[i]):
                    rest = s[len(_lead[i]):]
                    for j in sorted(range(21), key=lambda j: -len(_vowel[j])):
                        if rest.startswith(_vowel[j]):
                            return chr(0xac00 + i * 588 + j * 28 + _trail.index(rest[len(_vowel[j]):]))
                    break
            raise ValueError
        if wanted.startswith('CJK UNIFIED IDEOGRAPH-'):
            s = wanted[22:]
            c = int(s, 16)
            if len(s) in (4, 5) and any(a <= c <= b for a, b in _ideographs):
                return chr(c)
            raise ValueError
        text = _names()
        i = text.index(':' + wanted + '\n')
        return chr(int(text[text.rindex('\n', 0, i) + 1:i], 16))
    except ValueError:
        from _ucd_names import aliases
        if wanted in aliases:
            return chr(aliases[wanted])
        raise KeyError("undefined character name '%s'" % name) from None


_forms = ('NFC', 'NFD', 'NFKC', 'NFKD')


def normalize(form, unistr, /):
    """Return the normal form 'form' for the Unicode string unistr."""
    if not isinstance(unistr, str):
        raise TypeError('normalize() argument 2 must be str, not ' + type(unistr).__name__)
    if form not in _forms:
        raise ValueError('invalid normalization form')
    return _normalize(_forms.index(form), unistr)


def is_normalized(form, unistr, /):
    """Return whether the Unicode string unistr is in the normal form 'form'."""
    return normalize(form, unistr) == unistr


class UCD:
    """The database of one version of Unicode."""
    __module__ = 'unicodedata'

    def __init__(self, version):
        self.unidata_version = version

    def __getattr__(self, name):
        try:
            return globals()[name]
        except KeyError:
            raise AttributeError("'unicodedata.UCD' object has no attribute '%s'" % name) from None


# The data of 3.2 is not kept: stringprep gets today's.
ucd_3_2_0 = UCD('3.2.0')


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
