"""CSV parsing and writing."""

# After Modules/_csv.c.

__version__ = '1.0'
QUOTE_MINIMAL, QUOTE_ALL, QUOTE_NONNUMERIC, QUOTE_NONE, QUOTE_STRINGS, QUOTE_NOTNULL = range(6)
_dialects = {}
_limit = 131072
_absent = object()


class Error(Exception):
    __module__ = '_csv'


def _char(name, v, default, none):
    if v is _absent:
        return default
    if v is None and none:
        return None
    if not isinstance(v, str):
        raise TypeError('"%s" must be string%s, not %s' % (name, ' or None' if none else '', type(v).__name__))
    if len(v) != 1:
        raise TypeError('"%s" must be a 1-character string' % name)
    return v


class Dialect:
    """CSV dialect"""
    __module__ = '_csv'
    __slots__ = ('_v',)

    def __new__(cls, dialect=None, *, delimiter=_absent, doublequote=_absent, escapechar=_absent, lineterminator=_absent,
                quotechar=_absent, quoting=_absent, skipinitialspace=_absent, strict=_absent):
        given = dict(delimiter=delimiter, doublequote=doublequote, escapechar=escapechar, lineterminator=lineterminator,
                     quotechar=quotechar, quoting=quoting, skipinitialspace=skipinitialspace, strict=strict)
        if isinstance(dialect, str):
            dialect = get_dialect(dialect)
        if isinstance(dialect, Dialect) and all(v is _absent for v in given.values()):
            return dialect
        if dialect is not None:
            for k, v in given.items():
                if v is _absent:
                    given[k] = getattr(dialect, k, _absent)

        def flag(name, default):
            v = given[name]
            return default if v is _absent else bool(v)
        self = object.__new__(cls)
        r = {'delimiter': _char('delimiter', given['delimiter'], ',', False),
             'doublequote': flag('doublequote', True),
             'escapechar': _char('escapechar', given['escapechar'], None, True),
             'quotechar': _char('quotechar', given['quotechar'], '"', True),
             'skipinitialspace': flag('skipinitialspace', False),
             'strict': flag('strict', False)}
        v = given['lineterminator']
        if v is _absent:
            v = '\r\n'
        elif v is not None and not isinstance(v, str):
            raise TypeError('"lineterminator" must be a string, not %s' % type(v).__name__)
        r['lineterminator'] = v
        q = given['quoting']
        if q is _absent:
            q = QUOTE_MINIMAL
        elif type(q) is not int:
            raise TypeError('"quoting" must be an integer, not %s' % type(q).__name__)
        if not 0 <= q <= 5:
            raise TypeError('bad "quoting" value')
        if given['quotechar'] is None and given['quoting'] is _absent:
            q = QUOTE_NONE
        r['quoting'] = q
        if q != QUOTE_NONE and r['quotechar'] is None:
            raise TypeError('quotechar must be set if quoting enabled')
        if v is None:
            raise TypeError('lineterminator must be set')
        self._v = r
        return self

    def __getattr__(self, name):
        try:
            return object.__getattribute__(self, '_v')[name]
        except KeyError:
            raise AttributeError("'_csv.Dialect' object has no attribute '%s'" % name) from None

    def __reduce_ex__(self, protocol):
        raise TypeError("cannot pickle 'Dialect' instances")


def _dialect(dialect, options):
    return Dialect(dialect, **options)


def register_dialect(name, dialect=None, **fmtparams):
    """Create a mapping from a string name to a dialect class."""
    if not isinstance(name, str):
        raise TypeError('dialect name must be a string')
    _dialects[name] = _dialect(dialect, fmtparams)


def unregister_dialect(name):
    """Delete the name/dialect mapping associated with a string name."""
    try:
        del _dialects[name]
    except KeyError:
        raise Error('unknown dialect') from None


def get_dialect(name):
    """Return the dialect instance associated with name."""
    try:
        return _dialects[name]
    except KeyError:
        raise Error('unknown dialect') from None


def list_dialects():
    """Return a list of all known dialect names."""
    return list(_dialects)


def field_size_limit(new_limit=_absent, /):
    """Sets an upper limit on parsed fields."""
    global _limit
    old = _limit
    if new_limit is not _absent:
        if not isinstance(new_limit, int):
            raise TypeError('limit must be an integer')
        _limit = new_limit
    return old


START_RECORD, START_FIELD, ESCAPED, IN_FIELD, IN_QUOTED, ESC_QUOTED, QUOTE_IN_QUOTED, EAT_CRNL = range(8)


class _reader:
    """CSV reader"""

    def __init__(self, iterator, dialect=None, **options):
        self._input = iter(iterator)
        self.dialect = _dialect(dialect, options)
        self.line_num = 0

    def __iter__(self):
        return self

    def __next__(self):
        d = self.dialect._v
        delimiter, quote, escape = d['delimiter'], d['quotechar'], d['escapechar']
        quoting, skip, strict, double = d['quoting'], d['skipinitialspace'], d['strict'], d['doublequote']
        fields = []
        field = []
        numeric = False
        size = 0
        state = START_RECORD

        def save():
            nonlocal field, numeric, size
            text = ''.join(field)
            fields.append(float(text) if numeric else text)
            field = []
            numeric = False
            size = 0
        while True:
            try:
                line = next(self._input)
            except StopIteration:
                if field or state in (IN_QUOTED, ESC_QUOTED, IN_FIELD, ESCAPED) and (size or state == IN_QUOTED):
                    if strict:
                        raise Error('unexpected end of data') from None
                    save()
                    return fields
                raise
            if not isinstance(line, str):
                raise Error('iterator should return strings, not %s (the file should be opened in text mode)'
                            % type(line).__name__)
            self.line_num += 1
            if (state == START_RECORD and '"' not in line and quote in ('"', None) and escape is None and not skip
                    and quoting in (QUOTE_MINIMAL, QUOTE_ALL) and len(line) <= _limit and line):
                # a line without anything special
                body = line[:-1] if line[-1] == '\n' else line
                if body and body[-1] == '\r':
                    body = body[:-1]
                if '\n' not in body and '\r' not in body:
                    return body.split(delimiter) if body else []
            for c in line + '\0':
                end = c == '\0'
                if state == START_RECORD:
                    if end:
                        break
                    if c in '\n\r':
                        state = EAT_CRNL
                        continue
                    state = START_FIELD
                if state == START_FIELD:
                    if end or c in '\n\r':
                        save()
                        state = START_RECORD if end else EAT_CRNL
                    elif c == quote and quoting != QUOTE_NONE:
                        state = IN_QUOTED
                    elif c == escape:
                        state = ESCAPED
                    elif c == ' ' and skip:
                        pass
                    elif c == delimiter:
                        save()
                    else:
                        if quoting == QUOTE_NONNUMERIC:
                            numeric = True
                        field.append(c)
                        size += 1
                        state = IN_FIELD
                elif state == ESCAPED:
                    if c in '\n\r' and not end:
                        field.append(c)
                        size += 1
                        state = 8
                    elif end:
                        field.append('\n')
                        size += 1
                        state = IN_FIELD
                    else:
                        field.append(c)
                        size += 1
                        state = IN_FIELD
                elif state == 8 or state == IN_FIELD:
                    if state == 8 and end:
                        break
                    if end or c in '\n\r':
                        save()
                        state = START_RECORD if end else EAT_CRNL
                    elif c == escape:
                        state = ESCAPED
                    elif c == delimiter:
                        save()
                        state = START_FIELD
                    else:
                        field.append(c)
                        size += 1
                        state = IN_FIELD
                elif state == IN_QUOTED:
                    if end:
                        pass
                    elif c == escape:
                        state = ESC_QUOTED
                    elif c == quote and quoting != QUOTE_NONE:
                        state = QUOTE_IN_QUOTED if double else IN_FIELD
                    else:
                        field.append(c)
                        size += 1
                elif state == ESC_QUOTED:
                    field.append('\n' if end else c)
                    size += 1
                    state = IN_QUOTED
                elif state == QUOTE_IN_QUOTED:
                    if quoting != QUOTE_NONE and c == quote:
                        field.append(c)
                        size += 1
                        state = IN_QUOTED
                    elif c == delimiter:
                        save()
                        state = START_FIELD
                    elif end or c in '\n\r':
                        save()
                        state = START_RECORD if end else EAT_CRNL
                    elif not strict:
                        field.append(c)
                        size += 1
                        state = IN_FIELD
                    else:
                        raise Error("'%s' expected after '%s'" % (delimiter, quote))
                elif state == EAT_CRNL:
                    if end:
                        state = START_RECORD
                    elif c not in '\n\r':
                        raise Error('new-line character seen in unquoted field - '
                                    'do you need to open the file with newline=\'\'?')
                if size > _limit:
                    raise Error('field larger than field limit (%d)' % _limit)
            if state == START_RECORD:
                return fields


_reader.__name__ = _reader.__qualname__ = 'reader'
_reader.__module__ = '_csv'


def reader(iterator, /, dialect=None, **options):
    """Return a reader object that will process lines from the given iterable."""
    return _reader(iterator, dialect, **options)


class _writer:
    """CSV writer"""

    def __init__(self, file, dialect=None, **options):
        self._write = getattr(file, 'write', None)
        if not callable(self._write):
            raise TypeError('argument 1 must have a "write" method')
        self.dialect = _dialect(dialect, options)

    def _row(self, row):
        d = self.dialect._v
        delimiter, quote, escape, double = d['delimiter'], d['quotechar'], d['escapechar'], d['doublequote']
        quoting, end = d['quoting'], d['lineterminator']
        try:
            row = iter(row)
        except TypeError:
            raise Error('iterable expected, not %s' % type(row).__name__) from None
        out = []
        for field in row:
            if quoting == QUOTE_NONNUMERIC:
                quoted = not isinstance(field, (int, float)) and not hasattr(type(field), '__float__')
            elif quoting == QUOTE_ALL:
                quoted = True
            elif quoting == QUOTE_STRINGS:
                quoted = isinstance(field, str)
            elif quoting == QUOTE_NOTNULL:
                quoted = field is not None
            else:
                quoted = False
            text = '' if field is None else str(field)
            special = (delimiter, escape, quote, '\n', '\r') + tuple(end)
            if any(c is not None and c in text for c in special):
                parts = []
                for c in text:
                    if c in special:
                        if quoting == QUOTE_NONE:
                            wanted = True
                        elif c == quote:
                            if double:
                                parts.append(quote)
                                wanted = False
                            else:
                                wanted = True
                            quoted = quoted or double
                        elif c == escape:
                            wanted = True
                        else:
                            wanted = False
                            quoted = True
                        if wanted:
                            if escape is None:
                                raise Error('need to escape, but no escapechar set')
                            parts.append(escape)
                    parts.append(c)
                text = ''.join(parts)
            out.append(quote + text + quote if quoted else text)
        if len(out) == 1 and out[0] == '':
            if quoting == QUOTE_NONE or quoting in (QUOTE_STRINGS, QUOTE_NOTNULL) and field is None:
                raise Error('single empty field record must be quoted')
            out[0] = quote + quote
        return delimiter.join(out) + end

    def writerow(self, row, /):
        """writerow(iterable)"""
        return self._write(self._row(row))

    def writerows(self, rows, /):
        """writerows(iterable of iterables)"""
        for row in rows:
            self._write(self._row(row))


_writer.__name__ = _writer.__qualname__ = 'writer'
_writer.__module__ = '_csv'


def writer(file, /, dialect=None, **options):
    """Return a writer object that will write user data on the given file object."""
    return _writer(file, dialect, **options)


Reader, Writer = _reader, _writer


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
