# The module _string (after Objects/stringlib/unicode_format.h).

def formatter_parser(text, /):
    "parse the argument as a format string"
    if not isinstance(text, str):
        raise TypeError('expected str, got %s' % type(text).__name__)
    return iter(_parse(text))


def _parse(text):
    n = len(text)
    i = 0
    while i < n:
        literal = ''
        marked = False
        while i < n:
            c = text[i]
            i += 1
            if c == '{' or c == '}':
                if i < n and text[i] == c:
                    literal += c
                    i += 1
                    marked = None
                    break
                if c == '}':
                    raise ValueError("Single '}' encountered in format string")
                if i >= n:
                    raise ValueError("Single '{' encountered in format string")
                marked = True
                break
            literal += c
        if marked is None:
            yield literal, None, None, None
            continue
        if not marked:
            if literal:
                yield literal, None, None, None
            return
        depth = 1
        start = i
        square = False
        while i < n:
            c = text[i]
            if c == '[':
                square = True
            elif c == ']':
                square = False
            elif c == '{' and not square:
                depth += 1
            elif c == '}' and not square:
                depth -= 1
                if depth == 0:
                    break
            i += 1
        if depth:
            raise ValueError("expected '}' before end of string")
        field = text[start:i]
        i += 1
        j = 0
        square = False
        while j < len(field):
            c = field[j]
            if c == '{':
                raise ValueError("unexpected '{' in field name")
            if c == '[':
                square = True
            elif c == ']':
                square = False
            elif c in ':!' and not square:
                break
            j += 1
        name = field[:j]
        conversion = None
        spec = ''
        rest = field[j:]
        if rest.startswith('!'):
            if len(rest) < 2:
                raise ValueError("end of string while looking for conversion specifier")
            conversion = rest[1]
            rest = rest[2:]
            if rest and not rest.startswith(':'):
                raise ValueError("expected ':' after conversion specifier")
        if rest.startswith(':'):
            spec = rest[1:]
        yield literal, name, spec, conversion


def _number(s):
    return int(s) if s and s.isdecimal() else s


def formatter_field_name_split(text, /):
    "split the argument as a field name"
    if not isinstance(text, str):
        raise TypeError('expected str, got %s' % type(text).__name__)
    i = 0
    while i < len(text) and text[i] not in '.[':
        i += 1
    return _number(text[:i]), iter(_parts(text[i:]))


def _parts(text):
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        i += 1
        start = i
        if c == '.':
            while i < n and text[i] not in '.[':
                i += 1
            name = text[start:i]
            if not name:
                raise ValueError('Empty attribute in format string')
            yield True, name
        elif c == '[':
            while i < n and text[i] != ']':
                i += 1
            if i >= n:
                raise ValueError("Missing ']' in format string")
            name = text[start:i]
            i += 1
            if not name:
                raise ValueError('Empty attribute in format string')
            yield False, _number(name)
        else:
            raise ValueError("Only '.' or '[' may follow ']' in format field specifier")


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
