# Tuples with named fields, as the modules in C have them (after Objects/structseq.c).

class structseq(tuple):
    __slots__ = ()

    def __new__(cls, sequence, dict=None):
        items = tuple(sequence)
        least = cls.n_sequence_fields
        most = cls.n_fields
        name = cls._full
        if len(items) < least or len(items) > most:
            if least != most:
                raise TypeError('%s() takes an at %s %d-sequence (%d-sequence given)' % (
                    name, *(('least', least) if len(items) < least else ('most', most)), len(items)))
            raise TypeError('%s() takes a %d-sequence (%d-sequence given)' % (name, least, len(items)))
        extra = list(items[least:])
        for field in cls._all[len(items):]:
            extra.append(dict.get(field) if dict else None)
        self = tuple.__new__(cls, items[:least])
        if extra:
            object.__setattr__(self, '_extra', tuple(extra))
        return self

    def __repr__(self):
        return '%s(%s)' % (self._full, ', '.join('%s=%r' % (f, v) for f, v in zip(self._all, self)))

    def __reduce__(self):
        n = self.n_sequence_fields
        return type(self), (tuple(self), {f: getattr(self, f) for f in self._all[n:]})

    def __setattr__(self, name, value):
        if name in self._all:
            raise AttributeError('readonly attribute')
        raise AttributeError("'%s' object has no attribute '%s'" % (self._full, name))


def _item(i):
    return property(lambda self: tuple.__getitem__(self, i))


def _more(i):
    return property(lambda self: self._extra[i])


def make(name, fields, extra=(), doc=None):
    """A type of tuples with the fields; those of `extra` are no items."""
    module, _, short = name.rpartition('.')
    fields = tuple(fields.split()) if isinstance(fields, str) else tuple(fields)
    extra = tuple(extra.split()) if isinstance(extra, str) else tuple(extra)
    body = {'__module__': module, '__doc__': doc, '_full': name, '_all': fields + extra, 'n_fields': len(fields) + len(extra),
            'n_sequence_fields': len(fields), 'n_unnamed_fields': 0, '__match_args__': fields}
    if not extra:
        body['__slots__'] = ()
    for i, f in enumerate(fields):
        body[f] = _item(i)
    for i, f in enumerate(extra):
        body[f] = _more(i)
    return type(short, (structseq,), body)
