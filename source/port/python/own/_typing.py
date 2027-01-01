# The module _typing (after Objects/typevarobject.c).

def _idfunc(x, /):
    return x


def _caller():
    import sys
    f = sys._getframe(2)
    while f is not None and f.f_globals.get('__name__') in ('_typing',):
        f = f.f_back
    return None if f is None else f.f_globals.get('__name__')


def _check(x, message):
    import typing
    return typing._type_check(x, message)


class _Param:
    def __init_subclass__(cls, /, **kwds):
        if cls.__module__ != 'typing':
            raise TypeError("type 'typing.%s' is not an acceptable base type" % cls.__mro__[1].__name__)

    def __repr__(self):
        if self.__infer_variance__ or type(self) is TypeVarTuple:
            return self.__name__
        return ('+' if self.__covariant__ else '-' if self.__contravariant__ else '~') + self.__name__

    def __reduce__(self):
        return self.__name__

    def __or__(self, other):
        import typing
        return typing._make_union(self, other)

    def __ror__(self, other):
        import typing
        return typing._make_union(other, self)

    def __mro_entries__(self, bases):
        raise TypeError('Cannot subclass an instance of %s' % type(self).__name__)


def _variance(self, covariant, contravariant, infer_variance):
    if covariant and contravariant:
        raise ValueError('Bivariant types are not supported.')
    if infer_variance and (covariant or contravariant):
        raise ValueError('Variance cannot be specified with infer_variance.')
    self.__covariant__ = bool(covariant)
    self.__contravariant__ = bool(contravariant)
    self.__infer_variance__ = bool(infer_variance)


class TypeVar(_Param):
    """Type variable."""
    __module__ = 'typing'

    def __init__(self, name, *constraints, bound=None, covariant=False, contravariant=False, infer_variance=False):
        self.__name__ = name
        _variance(self, covariant, contravariant, infer_variance)
        if constraints and bound is not None:
            raise TypeError('Constraints cannot be combined with bound=...')
        if len(constraints) == 1:
            raise TypeError('A single constraint is not allowed')
        self.__constraints__ = tuple(_check(t, 'TypeVar(name, constraint, ...): constraints must be types.')
                                     for t in constraints)
        self.__bound__ = None if bound is None else _check(bound, 'Bound must be a type.')
        m = _caller()
        if m != 'typing':
            self.__module__ = m

    def __typing_subst__(self, arg):
        import typing
        return typing._typevar_subst(self, arg)


class ParamSpecArgs:
    """The args for a ParamSpec object."""
    __module__ = 'typing'

    def __init__(self, origin):
        self.__origin__ = origin

    def __repr__(self):
        return '%s.args' % self.__origin__.__name__

    def __eq__(self, other):
        if type(other) is not type(self):
            return NotImplemented
        return self.__origin__ == other.__origin__

    def __mro_entries__(self, bases):
        raise TypeError('Cannot subclass an instance of %s' % type(self).__name__)


class ParamSpecKwargs(ParamSpecArgs):
    """The kwargs for a ParamSpec object."""
    __module__ = 'typing'

    def __repr__(self):
        return '%s.kwargs' % self.__origin__.__name__


class ParamSpec(_Param):
    """Parameter specification variable."""
    __module__ = 'typing'

    def __init__(self, name, *, bound=None, covariant=False, contravariant=False, infer_variance=False):
        self.__name__ = name
        _variance(self, covariant, contravariant, infer_variance)
        self.__bound__ = None if bound is None else _check(bound, 'Bound must be a type.')
        m = _caller()
        if m != 'typing':
            self.__module__ = m

    @property
    def args(self):
        return ParamSpecArgs(self)

    @property
    def kwargs(self):
        return ParamSpecKwargs(self)

    def __typing_subst__(self, arg):
        import typing
        return typing._paramspec_subst(self, arg)

    def __typing_prepare_subst__(self, alias, args):
        import typing
        return typing._paramspec_prepare_subst(self, alias, args)


class TypeVarTuple(_Param):
    """Type variable tuple."""
    __module__ = 'typing'
    __infer_variance__ = True

    def __init__(self, name):
        self.__name__ = name
        m = _caller()
        if m != 'typing':
            self.__module__ = m

    def __iter__(self):
        import typing
        yield typing.Unpack[self]

    def __typing_subst__(self, arg):
        raise TypeError('Substitution of bare TypeVarTuple is not supported')

    def __typing_prepare_subst__(self, alias, args):
        import typing
        return typing._typevartuple_prepare_subst(self, alias, args)


class _Lazy:
    """An attribute whose value is computed when it is asked for (def f[T: bound], type X = value)."""

    def __init__(self, name, check):
        self.name = name
        self.check = check

    def __get__(self, obj, cls=None):
        if obj is None:
            return self
        d = obj.__dict__
        v = d['_' + self.name]()
        if self.check and isinstance(v, tuple) != (self.name == '__constraints__'):
            v = None if self.name == '__bound__' else ()
        d[self.name] = v
        return v


TypeVar.__bound__ = _Lazy('__bound__', True)
TypeVar.__constraints__ = _Lazy('__constraints__', True)


def _generic(what, a, b=None, c=()):
    """What statements with type parameters are made of."""
    if what == 9:
        a.__type_params__ = b
        return a
    if what == 8:
        import typing
        return Generic[tuple(typing.Unpack[t] if type(t) is TypeVarTuple else t for t in a)]
    if what == 10:
        return _alias(a, b, c)
    t = TypeVar.__new__(TypeVar) if what == 0 else TypeVarTuple(a) if what == 1 else ParamSpec(a, infer_variance=True)
    if what == 0:
        t.__name__ = a
        _variance(t, False, False, True)
        t.__dict__['___bound__'] = t.__dict__['___constraints__'] = b or (lambda: None)
        if b is None:
            t.__bound__, t.__constraints__ = None, ()
    t.__module__ = _caller()
    return t


def _alias(name, value, params=()):
    t = TypeAliasType.__new__(TypeAliasType)
    t.__name__, t.__type_params__, t.__module__ = name, params, _caller()
    t.__dict__['___value__'] = value
    return t


class TypeAliasType:
    """Type alias."""
    __module__ = 'typing'

    def __init__(self, name, value, *, type_params=()):
        self.__name__ = name
        self.__value__ = value
        self.__type_params__ = type_params
        self.__module__ = _caller()

    @property
    def __parameters__(self):
        return self.__type_params__

    def __repr__(self):
        return self.__name__

    def __getitem__(self, item):
        if not self.__type_params__:
            raise TypeError('Only generic type aliases are subscriptable')
        return type(list[int])(self, item)

    def __or__(self, other):
        import typing
        return typing.Union[self, other]

    def __ror__(self, other):
        import typing
        return typing.Union[other, self]


TypeAliasType.__value__ = _Lazy('__value__', False)


class Generic:
    """Abstract base class for generic types."""
    __module__ = 'typing'
    __slots__ = ()
    _is_protocol = False

    @classmethod
    def __class_getitem__(cls, item):
        import typing
        return typing._generic_class_getitem(cls, item)

    @classmethod
    def __init_subclass__(cls, *args, **kwargs):
        import typing
        return typing._generic_init_subclass(cls, *args, **kwargs)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
