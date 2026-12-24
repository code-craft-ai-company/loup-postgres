#!/usr/bin/env python3
"""Write Loup's tables for the ICU collations from ICU 74's own data.

    tools/icu/gen_icu_data.py ICU_SOURCE [--check]

ICU_SOURCE is icu/source of the icu4c 74.2 release: the root collation (data/in/coll/ucadata-unihan.icu, the one ICU
builds with) and the default scripts (common/localefallback_data.h) are read from there; the tailoring rules, the
list of locales and their names are asked from the shared libraries of ICU 74 (libicuuc.so.74, libicui18n.so.74).

Numbers are written base 64 (A-Za-z0-9+/): five bits a character, lowest first, 32 added when more follow. Signed
ones are zigzag-coded first.
"""
import ctypes as C
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'source', 'port', 'icu')
DIGITS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
WIDTH = 112


def num(v):
    s = ''
    while True:
        d = v & 31
        v >>= 5
        if v:
            s += DIGITS[d | 32]
        else:
            return s + DIGITS[d]


def snum(v):
    return num(v * 2 if v >= 0 else -v * 2 - 1)


def lines(text):
    return ',\n'.join('        "%s"' % text[i:i + WIDTH - 12] for i in range(0, max(len(text), 1), WIDTH - 12))


def table(name, doc, text):
    return '## %s\npub func %s(): list[string] {\n    return [\n%s\n    ];\n}\n' % (doc, name, lines(text))


# ---------------------------------------------------------------- the root collation

class Trie2:
    def __init__(self, t):
        _, _, il, sdl, _, _, hs = struct.unpack_from('<IHHHHHH', t, 0)
        self.index = struct.unpack_from('<%dH' % il, t, 16)
        self.data = struct.unpack_from('<%dI' % (sdl << 2), t, 16 + 2 * il)
        self.high = hs << 11

    def get(self, c):
        if c <= 0xffff:
            i = self.index[c >> 5]
        elif c >= self.high:
            return self.data[-4]
        else:
            i = self.index[self.index[2112 - 32 + (c >> 11)] + ((c >> 5) & 63)]
        return self.data[(i << 2) + (c & 31)]


class UCharsTrie:
    """Reads a serialized UCharsTrie into {string: value}."""

    def __init__(self, units, pos):
        self.u = units
        self.start = pos

    def value(self, pos, lead):
        if lead < 0x4000:
            return lead, pos
        if lead < 0x7fff:
            return ((lead - 0x4000) << 16) | self.u[pos], pos + 1
        return (self.u[pos] << 16) | self.u[pos + 1], pos + 2

    def nodevalue(self, pos, lead):
        if lead < 0x4040:
            return (lead >> 6) - 1, pos
        if lead < 0x7fc0:
            return (((lead & 0x7fc0) - 0x4040) << 10) | self.u[pos], pos + 1
        return (self.u[pos] << 16) | self.u[pos + 1], pos + 2

    def delta(self, pos):
        d = self.u[pos]
        pos += 1
        if d >= 0xfc00:
            if d == 0xffff:
                d = (self.u[pos] << 16) | self.u[pos + 1]
                pos += 2
            else:
                d = ((d - 0xfc00) << 16) | self.u[pos]
                pos += 1
        return pos + d

    def walk(self, pos, prefix, out):
        while True:
            node = self.u[pos]
            pos += 1
            if node >= 0x40:            # a value
                if node & 0x8000:
                    v, pos = self.value(pos, node & 0x7fff)
                    out[prefix] = v
                    return
                v, pos = self.nodevalue(pos, node)
                out[prefix] = v
                node &= 0x3f
            if node < 0x30:
                self.branch(pos, node, prefix, out)
                return
            n = node - 0x30 + 1
            prefix = prefix + tuple(self.u[pos:pos + n])
            pos += n

    def branch(self, pos, length, prefix, out):
        if length == 0:
            length = self.u[pos]
            pos += 1
        self.sub(pos, length + 1, prefix, out)

    def sub(self, pos, length, prefix, out):
        while length > 5:
            pos += 1
            self.sub(self.delta(pos), length >> 1, prefix, out)
            d = self.u[pos]
            pos += 1 + (0 if d < 0xfc00 else 2 if d == 0xffff else 1)
            length -= length >> 1
        while length > 1:
            unit = self.u[pos]
            node = self.u[pos + 1]
            v, after = self.value(pos + 2, node & 0x7fff)
            if node & 0x8000:
                out[prefix + (unit,)] = v
            else:
                self.walk(after + v, prefix + (unit,), out)
            pos = after
            length -= 1
        self.walk(pos + 1, prefix + (self.u[pos],), out)


def codepoints(units):
    return tuple(map(ord, struct.pack('<%dH' % len(units), *units).decode('utf-16le')))


def flat(ctx, entries):
    """Append the node of entries ({code points: value}); returns its place. Node: value+1, count, (cp, place)*."""
    value = entries.get((), -1)
    kids = {}
    for k, v in entries.items():
        if k:
            kids.setdefault(k[0], {})[k[1:]] = v
    at = len(ctx)
    ctx += [value + 1, len(kids)] + [0] * (2 * len(kids))
    for i, c in enumerate(sorted(kids)):
        ctx[at + 2 + 2 * i] = c
        ctx[at + 3 + 2 * i] = flat(ctx, kids[c])
    return at


def root_module(src):
    d = open(os.path.join(src, 'data/in/coll/ucadata-unihan.icu'), 'rb').read()
    b = d[struct.unpack_from('<H', d, 0)[0]:]
    ix = struct.unpack_from('<%di' % struct.unpack_from('<i', b, 0)[0], b, 0)

    def part(i, code, size):
        p = b[ix[i]:ix[i + 1]]
        return list(struct.unpack('<%d%s' % (len(p) // size, code), p[:len(p) // size * size]))
    trie = Trie2(b[ix[7]:ix[8]])
    ces, ce32s, elements = part(9, 'Q', 8), part(11, 'I', 4), part(12, 'I', 4)
    units, unsafe, scripts = part(13, 'H', 2), part(14, 'H', 2), part(16, 'H', 2)
    compressible = part(17, 'B', 1)
    ctx = []
    moved = {}

    def convert(x):
        """Point a prefix or contraction ce32 at its converted node."""
        if x & 0xff < 0xc0 or x & 15 not in (8, 9):
            return x
        if x not in moved:
            p = x >> 13
            out = {}
            UCharsTrie(units, p + 2).walk(p + 2, (), out)
            entries = {codepoints(k): convert(v) for k, v in out.items()}
            default = convert((units[p] << 16) | units[p + 1])
            at = len(ctx)
            ctx.append(default)
            flat(ctx, entries)
            moved[x] = (at << 13) | (x & 0x1fff)
        return moved[x]
    ce32s = [convert(x) for x in ce32s]
    han, rest = [], []
    for c in range(0x110000):
        x = 0xfffd0505 if 0xd800 <= c < 0xe000 else convert(trie.get(c))
        if x & 0xff == 0xc1 and (0x3400 <= c < 0xa000 or c >= 0x20000):
            han.append((x >> 8, c))
        elif x != 0xffffffcf:           # unassigned: the default
            rest.append((c, x))
    han.sort()
    runs = []
    for c, x in rest:
        if runs and runs[-1][0] + runs[-1][1] == c and runs[-1][2] == x:
            runs[-1][1] += 1
        else:
            runs.append([c, 1, x])
    s, pc, px = '', 0, 0
    for c, n, x in runs:
        s += num((c - pc) * 2 + (n > 1)) + (num(n) if n > 1 else '') + snum(x - px)
        pc, px = c + n, x
    h, pp, pc = '', 0, 0
    for p, c in han:
        # the primaries mostly go up by two: say so with one bit
        h += (snum(c - pc) if p - pp == 2 else 'A' + num(p - pp) + snum(c - pc))
        pp, pc = p, c
    out = [HEAD % 'the root collation (ucadata-unihan.icu)']
    out.append('pub const ICU_NUMERIC_PRIMARY: int = %d;\n' % (ix[1] & 0xff000000))
    out.append('pub const ICU_ROOT_OPTIONS: int = %d;\n' % (ix[1] & 0xffff))
    out.append('pub const ICU_JAMO_START: int = %d;\n' % ix[4])
    out.append('pub const ICU_HAN_COUNT: int = %d;\n\n' % len(han))
    out.append(table('icuRootRuns', 'ce32 by code point but the ideographs: distance*2 (+1: a run, its length), '
                     'change of the ce32.', s) + '\n')
    out.append(table('icuRootHan', 'The ideographs in their order: distance to the one before; the primary goes up by '
                     'two, or after a zero by\n## the next number.', h) + '\n')
    out.append(table('icuRootCes', 'ces: high, low half.',
                     ''.join(num(x >> 32) + num(x & 0xffffffff) for x in ces)) + '\n')
    out.append(table('icuRootCe32s', 'ce32s.', ''.join(map(num, ce32s))) + '\n')
    pe, e = 0, ''
    for x in elements:
        e += snum(x - pe)
        pe = x
    out.append(table('icuRootElements', 'rootElements: distances.', e) + '\n')
    out.append(table('icuRootContexts', 'Contexts: default ce32, then nodes (value + 1, children, (code point, '
                     'place)...).', ''.join(map(num, ctx))) + '\n')
    n = unsafe[0] & 0x7fff
    if unsafe[0] & 0x8000:
        bmp, body = unsafe[1], unsafe[2:2 + n]
    else:
        bmp, body = n, unsafe[1:1 + n]
    edges = body[:bmp] + [(body[i] << 16) | body[i + 1] for i in range(bmp, n, 2)]
    out.append(table('icuRootUnsafe', 'Unsafe backwards (without the characters with a lead combining class): '
                     'where the set begins and ends.', ''.join(map(num, edges))) + '\n')
    out.append(table('icuRootScripts', 'Number of scripts, index, starts.', ''.join(map(num, scripts))) + '\n')
    out.append(table('icuCompressibleBytes', 'Compressible primary lead bytes.',
                     ''.join(num(i) for i in range(256) if compressible[i])) + '\n')
    out.append(table('icuNewerCharacters', 'Assigned in PostgreSQL\'s Unicode tables but not in ICU: where the ranges '
                     'begin and end.', ''.join(map(num, newer_edges()))))
    return ''.join(out)


def newer_edges():
    text = open(os.path.join(ROOT, 'source/common/unicode_norm_table.loup')).read()
    body = text[text.index('func unicodeAssignedRanges'):]
    category = fn('u_charType', C.c_byte, C.c_uint)
    edges = []
    for a, b in re.findall(r'\b([0-9a-f]+)-([0-9a-f]+)\b', body[:body.index('];')]):
        for c in range(int(a, 16), int(b, 16) + 1):
            if category(c) == 0:
                if edges and edges[-1] == c:
                    edges[-1] = c + 1
                else:
                    edges += [c, c + 1]
    return edges


# ---------------------------------------------------------------- what the libraries tell

uc = C.CDLL('libicuuc.so.74')
i18n = C.CDLL('libicui18n.so.74')
P, INT, STR, ERR = C.c_void_p, C.c_int, C.c_char_p, C.POINTER(C.c_int)


def fn(name, result, *args, lib=uc):
    f = getattr(lib, name + '_74')
    f.restype, f.argtypes = result, args
    return f


SCRIPT = 0x100a
ures_openNoDefault = fn('ures_openNoDefault', P, STR, STR, ERR)
ures_openDirect = fn('ures_openDirect', P, STR, STR, ERR)
ures_getByKey = fn('ures_getByKey', P, P, STR, P, ERR)
ures_getByKeyWithFallback = fn('ures_getByKeyWithFallback', P, P, STR, P, ERR)
ures_hasNext = fn('ures_hasNext', C.c_byte, P)
ures_getNextResource = fn('ures_getNextResource', P, P, P, ERR)
ures_getKey = fn('ures_getKey', STR, P)
ures_getType = fn('ures_getType', INT, P)
ures_getString = fn('ures_getString', P, P, ERR, ERR)
ures_getLocaleByType = fn('ures_getLocaleByType', STR, P, INT, ERR)
uloc_countAvailable = fn('uloc_countAvailable', INT)
uloc_getAvailable = fn('uloc_getAvailable', STR, INT)
uloc_getDisplayName = fn('uloc_getDisplayName', INT, STR, STR, P, INT, ERR)
COLL = b'icudt74l-coll'
TYPES = ('big5han compat dictionary emoji eor gb2312 phonebook phonetic pinyin private-kana private-pinyin '
         'private-unihan reformed search searchjl standard stroke traditional trad unihan zhuyin').split()


def text(rb):
    e, n = INT(0), INT(0)
    p = ures_getString(rb, n, e)
    return C.string_at(p, n.value * 2).decode('utf-16le') if e.value <= 0 else None


def child(rb, key, fallback=False):
    e = INT(0)
    r = (ures_getByKeyWithFallback if fallback else ures_getByKey)(rb, key.encode(), None, e)
    return r if e.value <= 0 else None


def coll_names(src):
    d = open(os.path.join(src, 'data/in/icudt74l.dat'), 'rb').read()
    b = d[struct.unpack_from('<H', d, 0)[0]:]
    names = []
    for i in range(struct.unpack_from('<I', b, 0)[0]):
        at = struct.unpack_from('<I', b, 4 + 8 * i)[0]
        n = b[at:b.index(b'\0', at)].decode()
        if '/coll/' in n and n.endswith('.res'):
            names.append(n.split('/')[-1][:-4])
    return [n for n in names if n not in ('root', 'res_index')]


def quote(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')


def rules_module(src):
    rules, where, own = [], {}, {}
    # Which bundle a locale's types come from: before anything is opened directly, for a bundle opened directly stays in
    # ICU's cache without its parent.
    names = ['root'] + coll_names(src)
    resolved = {}
    for name in names:
        e = INT(0)
        rb = ures_openNoDefault(COLL, name.encode(), e)
        assert e.value <= 0, name
        c = child(rb, 'collations')
        default, actual = 'standard', {}
        if c is not None:
            dr = child(c, 'default', True)
            if dr is not None:
                default = text(dr)
            for t in TYPES:
                r = child(c, t, True)
                if r is not None:
                    e = INT(0)
                    actual[t] = ures_getLocaleByType(r, 0, e).decode() or 'root'
        resolved[name] = (default, actual)
    # every bundle's own types
    for name in names:
        e = INT(0)
        rb = ures_openDirect(COLL, name.encode(), e)
        assert e.value <= 0, name
        c = child(rb, 'collations')
        own[name] = {}
        if c is None:
            continue
        while ures_hasNext(c):
            e = INT(0)
            r = ures_getNextResource(c, None, e)
            seq = child(r, 'Sequence') if ures_getType(r) == 2 else None
            if seq is not None:
                s = text(seq)
                if s not in where:
                    where[s] = len(rules)
                    rules.append(s)
                own[name][ures_getKey(r).decode()] = where[s]
    assert {t for o in own.values() for t in o} <= set(TYPES)
    entries = []
    for name in names:
        default, actual = resolved[name]
        # what every locale gets from the root is left out
        found = ['%s=%d' % (t, own[a][t]) for t, a in sorted(actual.items())
                 if t != 'standard' or a != 'root' if name == 'root' or a != 'root']
        entries.append('%s %s %s' % (name, default, ' '.join(found)))
    header = open(os.path.join(src, 'common/localefallback_data.h')).read()

    def chars(name):
        body = re.search(r'%s\[\] =\s*(.*?);' % name, header, re.S).group(1)
        return ''.join(re.findall(r'"([^"]*)"', re.sub(r'//[^\n]*', '', body))).replace('\\0', '\0')
    codes, ids = chars('scriptCodeChars'), chars('dsLocaleIDChars')
    nums = list(map(int, re.findall(r'\d+', re.sub(r'//[^\n]*', '', re.search(
        r'defaultScriptTable\[\] = \{(.*?)\};', header, re.S).group(1)))))
    scripted = {n.split('_')[0] for n in own if '_' in n}

    def zstr(s, at):
        return s[at:s.index('\0', at)]
    scripts = []
    for i in range(0, len(nums), 2):
        key = zstr(ids, nums[i])
        if key.split('_')[0] in scripted:
            scripts.append('%s %s' % (key, zstr(codes, nums[i + 1])))
    out = [HEAD % 'the tailorings of the locales']

    def strings(name, doc, items):
        out.append('\n## %s\npub func %s(): list[string] {\n    return [\n%s\n    ];\n}\n' % (
            doc, name, ',\n'.join(items)))
    strings('icuCollationLocales', 'Locale, default type, type=number of its rules... (a type missing here is the '
            'root\'s, or there is none).', ['        "%s"' % e.strip() for e in entries])
    strings('icuDefaultScripts', 'Default script of the languages (and countries) that have collations by script or country.',
            ['        "%s"' % s for s in scripts])
    body = []
    for i, r in enumerate(rules):
        parts, cur = [], ''
        for ch in r:
            cur += ch
            if len(cur) >= 90:
                parts.append(cur)
                cur = ''
        parts.append(cur)
        body.append('        "=%d"' % i)
        body += ['        "+%s"' % quote(p) for p in parts]
    strings('icuCollationRules', 'The rules by number: "=N", then its pieces, each after a "+".', body)
    out.append(chunks('icuScripts', 'The names of the scripts by number, "|" after each script, blanks between names.',
                      ''.join(' '.join(script_names(i)) + '|' for i in range(script_count()))))
    return ''.join(out)


def chunks(name, doc, text):
    return '\n' + table(name, doc, text)


def script_count():
    return fn('u_getIntPropertyMaxValue', INT, INT)(SCRIPT) + 1


def script_names(i):
    value_name = fn('u_getPropertyValueName', STR, INT, INT, INT)
    names = []
    for choice in range(8):
        n = value_name(SCRIPT, i, choice)
        if n is not None and n.decode() not in names:
            names.append(n.decode())
    return names


def c_strings(source, name):
    body = re.search(r'%s\[\]\s*=\s*\{(.*?)\};' % name, source, re.S).group(1)
    return re.findall(r'"([^"]*)"', re.sub(r'/\*.*?\*/|//[^\n]*', '', body, flags=re.S))


def codes_module(src):
    """What uloc.cpp and uloc_keytype.cpp know about codes, keywords and their values."""
    source = open(os.path.join(src, 'common/uloc.cpp')).read()
    out = [HEAD % 'codes and keywords of locale names']

    def pairs(name, doc, long, short):
        seen = {}
        for a, b in zip(long, short):
            if a != b:
                seen.setdefault(a, b)
        out.append(table(name, doc, ''.join('%s %s|' % x for x in seen.items())) + '\n')
    pairs('icuLanguageCodes', 'Three-letter languages and their two-letter codes.',
          c_strings(source, 'LANGUAGES_3'), c_strings(source, 'LANGUAGES'))
    pairs('icuCountryCodes', 'Three-letter countries and their two-letter codes.',
          c_strings(source, 'COUNTRIES_3'), c_strings(source, 'COUNTRIES'))
    e = INT(0)
    data = ures_openDirect(None, b'keyTypeData', e)
    assert e.value <= 0

    def entries(rb):
        while ures_hasNext(rb):
            r = ures_getNextResource(rb, None, INT(0))
            yield ures_getKey(r).decode(), text(r)

    def entries_of(name, key):
        t = child(data, name)
        t = child(t, key) if t is not None else None
        return list(entries(t)) if t is not None else []
    keys = []
    for key, bcp in entries(child(data, 'keyMap')):
        bcp = bcp or key
        special, types = '', {}
        zone = key == 'timezone'
        for t, b in entries_of('typeMap', key):
            if t in ('CODEPOINTS', 'REORDER_CODE', 'RG_KEY_VALUE'):
                special += t[0]
                continue
            if zone:
                t = t.replace(':', '/')
            pair = (t, b or t)
            types[t.lower()] = types[pair[1].lower()] = pair
            for a, to in entries_of('typeAlias', key):
                if to == t:
                    types[(a.replace(':', '/') if zone else a).lower()] = pair
            for a, to in entries_of('bcpTypeAlias', bcp):
                if to == pair[1]:
                    types[a.lower()] = pair
        line = '%s %s %s;' % (key, bcp, special)
        for pair in dict.fromkeys(types.values()):
            line += ' '.join((pair[0], pair[1] if pair[1] != pair[0] else '-') + tuple(
                a for a, p in types.items() if p == pair and a not in (pair[0].lower(), pair[1].lower()))) + ';'
        keys.append(line + '|')
    out.append(table('icuLocaleKeywords', 'Keywords: keyword, Unicode key, special types;(type, Unicode type or - when '
                     'the same,\n## aliases);...', ''.join(keys)))
    return ''.join(out)


def locales_module():
    names = []
    for i in range(uloc_countAvailable()):
        n = uloc_getAvailable(i)
        buf = C.create_string_buffer(512)
        e = INT(0)
        k = uloc_getDisplayName(n, b'en', buf, 256, e)
        d = buf.raw[:2 * k].decode('utf-16le')
        names.append('        "%s|%s"' % (n.decode(), d if d.isascii() else ''))
    return (HEAD % 'the locales ICU knows') + (
        '\n## Locale and its English name (empty when that is not all ASCII), in ICU\'s order.\n'
        'pub func icuAvailableLocales(): list[string] {\n    return [\n%s\n    ];\n}\n' % ',\n'.join(names))


# ---------------------------------------------------------------- case mapping, categories, word boundaries

def c_numbers(source, name):
    body = re.search(r'%s\[[^\]]*\]=\{(.*?)\};' % name, source, re.S).group(1)
    return [int(x, 0) for x in re.findall(r'0x[0-9a-f]+|\d+', body)]


def get16(units, high, c, highvalue):
    """UTRIE2_GET16: the data stand behind the index."""
    if c < 0xd800 or 0xdc00 <= c <= 0xffff:
        i = units[c >> 5]
    elif c <= 0xffff:
        i = units[0x800 + ((c - 0xd800) >> 5)]
    elif c >= high:
        return units[highvalue]
    else:
        i = units[units[2112 - 32 + (c >> 11)] + ((c >> 5) & 63)]
    return units[(i << 2) + (c & 31)]


def runs(get):
    """Pairs of the length of a run of code points and its value."""
    out, start, last = [], 0, get(0)
    for c in range(1, 0x110000):
        v = get(c)
        if v != last:
            out += [c - start, last]
            start, last = c, v
    out += [0x110000 - start, last]
    return ''.join(map(num, out))


def case_module(src):
    head = open(os.path.join(src, 'common/ucase_props_data.h')).read()
    units = c_numbers(head, 'ucase_props_trieIndex')
    parts = re.search(r'ucase_props_trieIndex\+(\d+),\s*nullptr,((?:\s*\w+,){8})', head).group(2)
    parts = [int(x, 0) for x in re.findall(r'\w+', parts)]
    out = [HEAD % 'case mapping (ucase_props_data.h), the general categories (uchar_props_data.h) and Greek upper case']
    out.append(table('icuCaseRuns', 'Runs of code points: length, UCASE properties.',
                     runs(lambda c: get16(units, parts[6], c, parts[7]))))
    out.append(chunks('icuCaseExceptions', 'ucase_props_exceptions.',
                      ''.join(map(num, c_numbers(head, 'ucase_props_exceptions')))))
    head = open(os.path.join(src, 'common/uchar_props_data.h')).read()
    chars = c_numbers(head, 'propsTrie_index')
    parts = re.search(r'propsTrie_index\+(\d+),\s*nullptr,((?:\s*\w+,){8})', head).group(2)
    parts = [int(x, 0) for x in re.findall(r'\w+', parts)]
    out.append(chunks('icuCategoryRuns', 'Runs of code points: length, general category (UCharCategory).',
                      runs(lambda c: get16(chars, parts[6], c, parts[7]) & 31)))
    greek = open(os.path.join(src, 'common/ustrcase.cpp')).read()
    bits = {'HAS_VOWEL': 0x1000, 'HAS_YPOGEGRAMMENI': 0x2000, 'HAS_ACCENT': 0x4000, 'HAS_DIALYTIKA': 0x8000}
    for name, doc in (('data0370', 'U+0370 to U+03FF'), ('data1F00', 'U+1F00 to U+1FFF')):
        body = re.search(r'%s\[\] = \{(.*?)\};' % name, greek, re.S).group(1)
        body = re.sub(r'//[^\n]*', '', body)
        values = []
        for item in body.split(','):
            if item.strip():
                v = 0
                for x in item.split('|'):
                    x = x.strip()
                    v |= bits[x] if x in bits else int(x, 0)
                values.append(v)
        assert len(values) == (0x90 if name == 'data0370' else 0x100), len(values)
        out.append(chunks('icuGreek' + name[4:], 'GreekUpper: the upper case letter of %s, and what the letter has.' % doc,
                          ''.join(map(num, values))))
    return ''.join(out)


def dat_items(src):
    d = open(os.path.join(src, 'data/in/icudt74l.dat'), 'rb').read()
    b = d[struct.unpack_from('<H', d, 0)[0]:]
    at = {}
    for i in range(struct.unpack_from('<I', b, 0)[0]):
        no, do = struct.unpack_from('<II', b, 4 + 8 * i)
        at[b[no:b.index(b'\0', no)].decode()] = do
    return b, at


def word_module(src):
    b, at = dat_items(src)
    out = [HEAD % 'the word boundaries (brkitr/word*.brk)']
    for name, doc in (('word', 'most locales'), ('word_POSIX', 'en_US_POSIX'), ('word_fi_sv', 'Finnish and Swedish')):
        r = b[at['icudt74l/brkitr/%s.brk' % name]:]
        r = r[struct.unpack_from('<H', r, 0)[0]:]
        header = struct.unpack_from('<20I', r, 0)
        cats, ftable, trie = header[3], header[4], header[8]
        states, rowlen, dictstart, lookaheads, flags = struct.unpack_from('<5I', r, ftable)
        assert flags == 4 and rowlen == 3 + cats        # rows of bytes, and no category for the beginning
        rows = r[ftable + 20:ftable + 20 + states * rowlen]
        sig, options, ilen, dlen, _, _, high = struct.unpack_from('<4s6H', r, trie)
        assert sig == b'3irT' and options & 7 == 2 and (options >> 6) & 3 == 0
        dlen |= (options & 0xf000) << 4
        high <<= 9
        index = struct.unpack_from('<%dH' % ilen, r, trie + 16)
        data = r[trie + 16 + 2 * ilen:trie + 16 + 2 * ilen + dlen]

        def get(c):
            if c <= 0xffff:
                return data[index[c >> 6] + (c & 63)]
            if c >= high:
                return data[dlen - 2]
            block = index[index[(c >> 14) + 1024 - 4] + ((c >> 9) & 31)]
            i = (c >> 4) & 31
            if block & 0x8000:
                block = (block & 0x7fff) + (i & ~7) + (i >> 3)
                i &= 7
                return data[((index[block] << (2 + 2 * i)) & 0x30000 | index[block + 1 + i]) + (c & 15)]
            return data[index[block + i] + (c & 15)]
        fn = {'word': 'Word', 'word_POSIX': 'WordPosix', 'word_fi_sv': 'WordFiSv'}[name]
        out.append(chunks('icu%sStates' % fn, 'The state table for %s: the length of a row, then the rows (accepting, '
                          'look-ahead, tag, next states).' % doc, num(rowlen) + ''.join(map(num, rows))))
        out.append(chunks('icu%sRuns' % fn, 'Runs of code points: length, category in that table.', runs(get)))
    return ''.join(out)


HEAD = ('@mode(host.dual)\n\n# GENERATED by tools/icu/gen_icu_data.py from ICU 74.2 (Unicode licence, see LICENSE.md):\n'
        '# %s; do not edit.\n\n')


def main():
    src = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    bad = 0
    for name, body in (('uca_data.loup', root_module(src)), ('coll_rules_data.loup', rules_module(src)),
                       ('locale_data.loup', locales_module()),
                       ('locale_codes.loup', codes_module(src)), ('case_data.loup', case_module(src)),
                       ('word_data.loup', word_module(src))):
        path = os.path.join(OUT, name)
        if '--check' in sys.argv:
            if open(path).read() != body:
                print('%s is not what the generator writes' % path)
                bad = 1
        else:
            open(path, 'w').write(body)
    sys.exit(bad)


main()
