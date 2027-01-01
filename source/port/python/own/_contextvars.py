# The module _contextvars (after Python/context.c).

_missing = object()


class Token:
    """A token of ContextVar.set()."""
    __module__ = '_contextvars'
    MISSING = type('Token.MISSING', (), {'__repr__': lambda self: '<Token.MISSING>'})()

    def __init__(self, context, var, old):
        self._context = context
        self._var = var
        self._old = old
        self._used = False

    @property
    def var(self):
        return self._var

    @property
    def old_value(self):
        return Token.MISSING if self._old is _missing else self._old

    def __repr__(self):
        return '<Token%s var=%r at %#x>' % (' used' if self._used else '', self._var, id(self))


class Context:
    """The values of the context variables."""
    __module__ = '_contextvars'

    def __init__(self):
        self._data = {}
        self._entered = None

    def run(self, callable, /, *args, **kwargs):
        global _current
        if self._entered is not None:
            raise RuntimeError('cannot enter context: %r is already entered' % self)
        self._entered = _current
        _current = self
        try:
            return callable(*args, **kwargs)
        finally:
            _current = self._entered
            self._entered = None

    def copy(self):
        new = Context()
        new._data = dict(self._data)
        return new

    def __getitem__(self, var):
        _want(var)
        return self._data[var]

    def __contains__(self, var):
        _want(var)
        return var in self._data

    def get(self, var, default=None, /):
        _want(var)
        return self._data.get(var, default)

    def keys(self):
        return self._data.keys()

    def values(self):
        return self._data.values()

    def items(self):
        return self._data.items()

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def __eq__(self, other):
        return self._data == other._data if isinstance(other, Context) else NotImplemented

    __hash__ = None


class ContextVar:
    """A variable whose value depends on the context."""
    __module__ = '_contextvars'

    def __init__(self, name, /, *, default=_missing):
        if not isinstance(name, str):
            raise TypeError('context variable name must be a str')
        self._name = name
        self._default = default

    @property
    def name(self):
        return self._name

    def get(self, default=_missing, /):
        v = _current._data.get(self, _missing)
        if v is not _missing:
            return v
        if default is not _missing:
            return default
        if self._default is not _missing:
            return self._default
        raise LookupError(self)

    def set(self, value, /):
        t = Token(_current, self, _current._data.get(self, _missing))
        _current._data[self] = value
        return t

    def reset(self, token, /):
        if not isinstance(token, Token):
            raise TypeError('expected an instance of Token, got %r' % (token,))
        if token._used:
            raise RuntimeError('%r has already been used once' % token)
        if token._var is not self:
            raise ValueError('%r was created by a different ContextVar' % token)
        if token._context is not _current:
            raise ValueError('%r was created in a different Context' % token)
        token._used = True
        if token._old is _missing:
            _current._data.pop(self, None)
        else:
            _current._data[self] = token._old

    @classmethod
    def __class_getitem__(cls, item):
        return type(list[int])(cls, item)

    def __repr__(self):
        return '<ContextVar name=%r%s at %#x>' % (
            self._name, '' if self._default is _missing else ' default=%r' % (self._default,), id(self))


def _want(var):
    if not isinstance(var, ContextVar):
        raise TypeError('a ContextVar key was expected, got %r' % (var,))


_current = Context()


def copy_context():
    return _current.copy()
