"""What coroutines and asynchronous generators need besides their steps (after Objects/genobject.c)."""


async def _coroutine():
    pass


async def _generator():
    yield


_c = _coroutine()
coroutine, async_generator = type(_c), type(_generator())
_c.close()
_cell = type((lambda x: lambda: x)(0).__closure__[0])


def _type(c):
    c.__module__ = 'builtins'
    c.__qualname__ = c.__name__
    return c


@_type
class coroutine_wrapper:
    """A wrapper object implementing __await__ for coroutines."""
    __slots__ = ('_coroutine',)

    def __init__(self, c):
        self._coroutine = c

    def __iter__(self):
        return self

    def __next__(self):
        return self._coroutine.send(None)

    def send(self, arg, /):
        return self._coroutine.send(arg)

    def throw(self, *args):
        return self._coroutine.throw(*args)

    def close(self):
        return self._coroutine.close()


_running = {}
_closed = set()


def _unwrap(g, step, *args):
    try:
        r = step(*args)
    except (StopAsyncIteration, GeneratorExit):
        _closed.add(id(g))
        _running.pop(id(g), None)
        raise
    except BaseException:
        _running.pop(id(g), None)
        raise
    if type(r) is _cell:
        _running.pop(id(g), None)
        raise StopIteration(r.cell_contents)
    return r


def _exception(typ, val, tb):
    if isinstance(typ, BaseException):
        return typ if tb is None else typ.with_traceback(tb)
    if not (isinstance(typ, type) and issubclass(typ, BaseException)):
        raise TypeError('exceptions must be classes or instances deriving from BaseException, not ' + type(typ).__name__)
    e = val if isinstance(val, typ) else typ() if val is None else typ(*val) if isinstance(val, tuple) else typ(val)
    return e if tb is None else e.with_traceback(tb)


class _Awaitable:
    __slots__ = ('_g', '_state', '_arg', '__weakref__')

    def __init__(self, g, arg):
        self._g, self._state, self._arg = g, 0, arg

    def __await__(self):
        return self

    __iter__ = __await__

    def __next__(self):
        return self.send(None)

    def close(self):
        """close() -> raise GeneratorExit inside generator."""
        if self._state == 2:
            return
        try:
            self.throw(GeneratorExit)
        except (StopIteration, StopAsyncIteration, GeneratorExit):
            return
        raise RuntimeError('coroutine ignored GeneratorExit')


@_type
class async_generator_asend(_Awaitable):
    __slots__ = ()

    def _begin(self):
        if self._state == 2:
            raise RuntimeError('cannot reuse already awaited __anext__()/asend()')
        if self._state == 0:
            if id(self._g) in _running:
                self._state = 2
                raise RuntimeError('anext(): asynchronous generator is already running')
            self._state = 1

    def send(self, arg, /):
        """send(arg) -> send 'arg' into generator, return next yielded value or raise StopIteration."""
        first = self._state == 0
        self._begin()
        if first and arg is None:
            arg = self._arg
        g = self._g
        _running[id(g)] = self
        try:
            return _unwrap(g, g._step, arg)
        except BaseException:
            self._state = 2
            raise

    def throw(self, typ, val=None, tb=None, /):
        """throw(value) -> raise exception in generator, return next yielded value or raise StopIteration."""
        self._begin()
        g = self._g
        _running[id(g)] = self
        try:
            return _unwrap(g, g._step, None, _exception(typ, val, tb))
        except BaseException:
            self._state = 2
            raise


@_type
class async_generator_athrow(_Awaitable):
    """`_arg`: the exception, None: aclose()."""
    __slots__ = ()

    def _begin(self):
        g = self._g
        if self._state == 2:
            raise RuntimeError('cannot reuse already awaited aclose()/athrow()')
        if self._state == 0:
            if id(g) in _running:
                self._state = 2
                raise RuntimeError('%s(): asynchronous generator is already running' % ('aclose' if self._arg is None else 'athrow'))

    def _closing(self, *args):
        """A step of aclose()."""
        g = self._g
        try:
            r = g._step(*args)
        except (StopAsyncIteration, GeneratorExit):
            self._state = 2
            _running.pop(id(g), None)
            raise StopIteration from None
        except BaseException:
            self._state = 2
            _running.pop(id(g), None)
            raise
        if type(r) is _cell:
            self._state = 2
            _running.pop(id(g), None)
            raise RuntimeError('async generator ignored GeneratorExit')
        return r

    def send(self, arg, /):
        """send(arg) -> send 'arg' into generator, return next yielded value or raise StopIteration."""
        self._begin()
        g = self._g
        if self._state == 0:
            if id(g) in _closed or g.ag_frame is None:
                self._state = 2
                if self._arg is None:
                    raise StopIteration
                raise StopAsyncIteration
            if arg is not None:
                raise RuntimeError("can't send non-None value to a just-started coroutine")
            self._state = 1
            _running[id(g)] = self
            if self._arg is None:
                _closed.add(id(g))
                return self._closing(None, GeneratorExit())
            args = None, self._arg
        elif self._arg is None:
            return self._closing(arg)
        else:
            args = arg,
        try:
            return _unwrap(g, g._step, *args)
        except BaseException:
            self._state = 2
            raise

    def throw(self, typ, val=None, tb=None, /):
        """throw(value) -> raise exception in generator, return next yielded value or raise StopIteration."""
        self._begin()
        g = self._g
        if self._state == 0:
            self._state = 1
            _running[id(g)] = self
        e = _exception(typ, val, tb)
        if self._arg is None:
            return self._closing(None, e)
        try:
            return _unwrap(g, g._step, None, e)
        except BaseException:
            self._state = 2
            raise


def _aiter(self):
    """Return an awaitable, that resolves to next value."""
    return self


def _anext(self):
    """Return an awaitable, that resolves to next value."""
    return async_generator_asend(self, None)


def _asend(self, value, /):
    """asend(v) -> send 'v' in generator."""
    return async_generator_asend(self, value)


def _athrow(self, typ, val=None, tb=None, /):
    """athrow(value) -> raise exception in generator."""
    return async_generator_athrow(self, _exception(typ, val, tb))


def _aclose(self):
    """aclose() -> raise GeneratorExit inside generator."""
    return async_generator_athrow(self, None)


def _await(self):
    """Return an iterator to be used in await expression."""
    return coroutine_wrapper(self)


from _loup import define as _define
for _n, _f in (('__aiter__', _aiter), ('__anext__', _anext), ('asend', _asend), ('athrow', _athrow), ('aclose', _aclose)):
    _define(async_generator, _n, _f)
_define(coroutine, '__await__', _await)


@_type
class anext_awaitable:
    __slots__ = ('_it', '_default', '_w')

    def __init__(self, it, default):
        self._it, self._default, self._w = it, default, None

    def _wrapped(self):
        if self._w is None:
            a = self._it
            if type(a) is coroutine:
                self._w = a
            else:
                f = getattr(type(a), '__await__', None)
                if f is None:
                    raise TypeError("object %s can't be used in 'await' expression" % type(a).__name__)
                w = f(a)
                if type(w) is not coroutine and not hasattr(type(w), '__next__'):
                    raise TypeError('%s.__await__() must return an iterable, not %s' % (type(a).__name__, type(w).__name__))
                self._w = w
        return self._w

    def _try(self, name, *args):
        try:
            return getattr(self._wrapped(), name)(*args)
        except StopAsyncIteration:
            raise StopIteration(self._default) from None

    def __await__(self):
        return self

    __iter__ = __await__

    def __next__(self):
        w = self._wrapped()
        return self._try('send', None) if type(w) is coroutine else self._try('__next__')

    def send(self, arg, /):
        return self._try('send', arg)

    def throw(self, *args):
        return self._try('throw', *args)

    def close(self):
        return self._try('close')


def _aiter_of(x, /):
    """Return an AsyncIterator for an AsyncIterable object."""
    f = getattr(type(x), '__aiter__', None)
    if f is None:
        raise TypeError("'%s' object is not an async iterable" % type(x).__name__)
    r = f(x)
    if not hasattr(type(r), '__anext__'):
        raise TypeError("aiter() returned not an async iterator of type '%s'" % type(r).__name__)
    return r


def _anext_of(it, default=..., /, *more):
    """Return the next item from the async iterator.

If default is given and the async iterator is exhausted,
it is returned instead of raising StopAsyncIteration."""
    f = getattr(type(it), '__anext__', None)
    if f is None:
        raise TypeError("'%s' object is not an async iterator" % type(it).__name__)
    r = f(it)
    return r if default is ... else anext_awaitable(r, default)
