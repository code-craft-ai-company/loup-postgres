# The module _weakref. An object lives as long as something refers to it, and these references count: they never go dead while
# the program holds them.

class ReferenceType:
    __module__ = 'weakref'
    __name__ = 'ReferenceType'
    __slots__ = ('_object', '__callback__', '_hash')

    def __new__(cls, object, callback=None, /, *args):
        self = super().__new__(cls)
        self._object = object
        self.__callback__ = callback
        self._hash = None
        return self

    def __init__(self, object, callback=None, /):
        _check(object)

    def __call__(self):
        return self._object

    def __hash__(self):
        if self._hash is None:
            self._hash = hash(self._object)
        return self._hash

    def __eq__(self, other):
        if not isinstance(other, ReferenceType):
            return NotImplemented
        return self is other or self._object == other._object

    def __ne__(self, other):
        if not isinstance(other, ReferenceType):
            return NotImplemented
        return self is not other and self._object != other._object

    def __repr__(self):
        o = self._object
        return "<weakref at %#x; to '%s' at %#x>" % (id(self), type(o).__name__, id(o))


ref = ReferenceType

_plain = (int, float, complex, str, bytes, tuple, list, dict, bool, type(None), type(...), type(NotImplemented), range, slice)


def _check(object):
    t = type(object)
    if t in _plain or (getattr(t, '__slots__', None) is not None and not hasattr(object, '__dict__')
                       and not _has_weakref(t)):
        raise TypeError("cannot create weak reference to '%s' object" % t.__name__)


def _has_weakref(t):
    for c in t.__mro__:
        s = c.__dict__.get('__slots__')
        if s is None:
            if c is not object and c not in _plain:
                return True
        elif s == '__weakref__' or '__weakref__' in s:
            return True
    return False


def _forward(name):
    def method(self, *args):
        o = object.__getattribute__(self, '_object')
        return getattr(o, name)(*[x._object if type(x) in _proxies else x for x in args])
    method.__name__ = name
    return method


class ProxyType:
    __module__ = 'weakref'
    __slots__ = ('_object',)
    __hash__ = None

    def __init__(self, o):
        object.__setattr__(self, '_object', o)

    def __getattribute__(self, name):
        o = object.__getattribute__(self, '_object')
        return o if name == '_object' else getattr(o, name)

    def __setattr__(self, name, value):
        setattr(object.__getattribute__(self, '_object'), name, value)

    def __delattr__(self, name):
        delattr(object.__getattribute__(self, '_object'), name)

    def __str__(self):
        return str(object.__getattribute__(self, '_object'))

    def __repr__(self):
        o = object.__getattribute__(self, '_object')
        return '<weakproxy at %#x to %s at %#x>' % (id(self), type(o).__name__, id(o))

    def __bool__(self):
        return bool(object.__getattribute__(self, '_object'))


class CallableProxyType(ProxyType):
    __module__ = 'weakref'
    __slots__ = ()

    def __call__(self, *args, **kwds):
        return object.__getattribute__(self, '_object')(*args, **kwds)


_proxies = (ProxyType, CallableProxyType)

for _n in ('len getitem setitem delitem contains iter next reversed add radd sub rsub mul rmul truediv rtruediv floordiv '
           'rfloordiv mod rmod divmod rdivmod pow rpow lshift rlshift rshift rrshift and rand or ror xor rxor matmul rmatmul '
           'iadd isub imul itruediv ifloordiv imod ipow ilshift irshift iand ior ixor imatmul neg pos abs invert int float '
           'index bytes eq ne lt le gt ge').split():
    setattr(ProxyType, '__%s__' % _n, _forward('__%s__' % _n))
del _n


def proxy(object, callback=None, /):
    """Create a proxy object that weakly references 'object'."""
    _check(object)
    return CallableProxyType(object) if callable(object) else ProxyType(object)


def getweakrefcount(object, /):
    """Return the number of weak references to 'object'."""
    return 0


def getweakrefs(object, /):
    """Return a list of all weak reference objects pointing to 'object'."""
    return []


def _remove_dead_weakref(dct, key, /):
    """Atomically remove key from dict if its weakref is dead."""


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
