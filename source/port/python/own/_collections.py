# The module _collections (after Modules/_collectionsmodule.c and Objects/odictobject.c).

def _count_elements(mapping, iterable):
    "Count elements in the iterable, updating the mapping"
    get = mapping.get
    for elem in iterable:
        mapping[elem] = get(elem, 0) + 1


class _tuplegetter:
    __slots__ = ('_index', '__doc__')

    def __init__(self, index, doc):
        self._index = index
        self.__doc__ = doc

    def __get__(self, obj, type=None):
        if obj is None:
            return self
        if not isinstance(obj, tuple):
            raise TypeError("descriptor for index '%d' for tuple subclasses doesn't apply to '%s' object"
                            % (self._index, obj.__class__.__name__))
        return tuple.__getitem__(obj, self._index)

    def __set__(self, obj, value):
        raise AttributeError("can't set attribute")

    def __delete__(self, obj):
        raise AttributeError("can't delete attribute")

    def __reduce__(self):
        return _tuplegetter, (self._index, self.__doc__)

    def __repr__(self):
        return '_tuplegetter(%d, %r)' % (self._index, self.__doc__)


class defaultdict(dict):
    """defaultdict(default_factory=None, /, [...]) --> dict with default factory"""
    __module__ = 'collections'
    __slots__ = ('default_factory',)

    def __init__(self, default_factory=None, /, *args, **kwargs):
        if default_factory is not None and not callable(default_factory):
            raise TypeError('first argument must be callable or None')
        self.default_factory = default_factory
        dict.__init__(self, *args, **kwargs)

    def __missing__(self, key):
        factory = self.default_factory
        if factory is None:
            raise KeyError(key)
        self[key] = value = factory()
        return value

    def __repr__(self):
        if '_shown' in _shown and id(self) in _shown['_shown']:
            inner = '...'
        else:
            busy = _shown.setdefault('_shown', set())
            busy.add(id(self))
            try:
                inner = repr(self.default_factory)
            finally:
                busy.discard(id(self))
        return '%s(%s, %s)' % (type(self).__name__, inner, dict.__repr__(self))

    def copy(self):
        return type(self)(self.default_factory, self)

    __copy__ = copy

    def __reduce__(self):
        args = () if self.default_factory is None else (self.default_factory,)
        return type(self), args, None, None, iter(self.items())

    def __or__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new = type(self)(self.default_factory, self)
        new.update(other)
        return new

    def __ror__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new = type(self)(self.default_factory, other)
        new.update(self)
        return new


_shown = {}




class OrderedDict(dict):
    'Dictionary that remembers insertion order'
    __module__ = 'collections'

    def __init__(self, other=(), /, **kwds):
        self.update(other, **kwds)

    def move_to_end(self, key, last=True):
        """Move an existing element to the end (or beginning if last is false).

        Raise KeyError if the element does not exist.
        """
        value = dict.pop(self, key)
        if last:
            dict.__setitem__(self, key, value)
        else:
            rest = list(dict.items(self))
            dict.clear(self)
            dict.__setitem__(self, key, value)
            dict.update(self, rest)

    def popitem(self, last=True):
        """Remove and return a (key, value) pair from the dictionary.

        Pairs are returned in LIFO order if last is true or FIFO order if false.
        """
        if not self:
            raise KeyError('dictionary is empty')
        if last:
            return dict.popitem(self)
        key = next(dict.__iter__(self))
        return key, dict.pop(self, key)

    def update(self, other=(), /, **kwds):
        if type(self).__setitem__ is OrderedDict.__setitem__:
            dict.update(self, other, **kwds)
            return
        if isinstance(other, dict) or hasattr(other, 'keys'):
            for key in other.keys():
                self[key] = other[key]
        else:
            for key, value in other:
                self[key] = value
        for key, value in kwds.items():
            self[key] = value

    __marker = object()

    def pop(self, key, default=__marker):
        marker = self.__marker
        if key in self:
            result = dict.__getitem__(self, key)
            del self[key]
            return result
        if default is marker:
            if type(self).__missing__ is not OrderedDict.__missing__:
                return self.__missing__(key)
            raise KeyError(key)
        return default

    def __missing__(self, key):
        raise KeyError(key)

    def setdefault(self, key, default=None):
        if key in self:
            return self[key]
        self[key] = default
        return default

    def __eq__(self, other):
        if isinstance(other, OrderedDict):
            return dict.__eq__(self, other) and list(self) == list(other)
        return dict.__eq__(self, other)

    def __ne__(self, other):
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    def __repr__(self):
        'od.__repr__() <==> repr(od)'
        busy = _shown.setdefault('_shown', set())
        if id(self) in busy:
            return '...'
        busy.add(id(self))
        try:
            if not self:
                return '%s()' % (self.__class__.__name__,)
            return '%s(%r)' % (self.__class__.__name__, dict(self.items()))
        finally:
            busy.discard(id(self))

    def __reduce__(self):
        'Return state information for pickling'
        state = self.__getstate__()
        return self.__class__, (), state, None, iter(self.items())

    def copy(self):
        'od.copy() -> a shallow copy of od'
        return self.__class__(self)

    @classmethod
    def fromkeys(cls, iterable, value=None):
        'Create a new ordered dictionary with keys from iterable and values set to value.'
        self = cls()
        for key in iterable:
            self[key] = value
        return self

    def __ior__(self, other):
        self.update(other)
        return self

    def __or__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new = self.__class__(self)
        new.update(other)
        return new

    def __ror__(self, other):
        if not isinstance(other, dict):
            return NotImplemented
        new = self.__class__(other)
        new.update(self)
        return new


class deque:
    """deque([iterable[, maxlen]])

    A list-like sequence optimized for data accesses near its endpoints."""
    __module__ = 'collections'
    # The items are _items[_first:]; the places before them are free.
    __slots__ = ('_items', '_first', '_state', 'maxlen', '__weakref__')
    __hash__ = None

    def __new__(cls, *args, **kwds):
        self = object.__new__(cls)
        self._items = []
        self._first = 0
        self._state = 0
        _set_maxlen(self, None)
        return self

    def __init__(self, iterable=(), maxlen=None):
        if maxlen is not None:
            if not isinstance(maxlen, int):
                raise TypeError('an integer is required')
            if maxlen < 0:
                raise ValueError('maxlen must be non-negative')
        _set_maxlen(self, maxlen)
        self._items = []
        self._first = 0
        self._state += 1
        self.extend(iterable)

    def __setattr__(self, name, value):
        if name == 'maxlen':
            raise AttributeError("attribute 'maxlen' of 'collections.deque' objects is not writable")
        object.__setattr__(self, name, value)

    def append(self, item, /):
        'Add an element to the right side of the deque.'
        if self.maxlen is not None and len(self._items) - self._first >= self.maxlen:
            if self.maxlen == 0:
                return
            self._items.append(item)
            self.popleft()
            return
        self._items.append(item)
        self._state += 1

    def appendleft(self, item, /):
        'Add an element to the left side of the deque.'
        if self.maxlen is not None and len(self._items) - self._first >= self.maxlen:
            if self.maxlen == 0:
                return
            self._items.pop()
        if self._first == 0:
            n = len(self._items) + 8
            self._items[:0] = [None] * n
            self._first = n
        self._first -= 1
        self._items[self._first] = item
        self._state += 1

    def pop(self):
        'Remove and return the rightmost element.'
        if len(self._items) == self._first:
            raise IndexError('pop from an empty deque')
        self._state += 1
        return self._items.pop()

    def popleft(self):
        'Remove and return the leftmost element.'
        items = self._items
        first = self._first
        if len(items) == first:
            raise IndexError('pop from an empty deque')
        item = items[first]
        items[first] = None
        first += 1
        if first > 32 and first * 2 > len(items):
            del items[:first]
            first = 0
        self._first = first
        self._state += 1
        return item

    def extend(self, iterable, /):
        'Extend the right side of the deque with elements from the iterable'
        if iterable is self:
            iterable = list(self)
        if self.maxlen is None:
            self._items.extend(iterable)
            self._state += 1
            return
        for item in iterable:
            self.append(item)

    def extendleft(self, iterable, /):
        'Extend the left side of the deque with elements from the iterable'
        if iterable is self:
            iterable = list(self)
        for item in iterable:
            self.appendleft(item)

    def clear(self):
        'Remove all elements from the deque.'
        self._items = []
        self._first = 0
        self._state += 1

    def copy(self):
        'Return a shallow copy of a deque.'
        if type(self) is deque:
            return deque(self, self.maxlen)
        if self.maxlen is None:
            return type(self)(self)
        return type(self)(self, self.maxlen)

    __copy__ = copy

    def count(self, value, /):
        'D.count(value) -- return number of occurrences of value'
        n = 0
        for item in self:
            if item is value or item == value:
                n += 1
        return n

    def index(self, value, start=0, stop=9223372036854775807, /):
        """D.index(value, [start, [stop]]) -- return first index of value.

Raises ValueError if the value is not present."""
        state = self._state
        for i in range(*slice(start, stop).indices(len(self))):
            item = self._items[self._first + i]
            if item is value or item == value:
                return i
            if state != self._state:
                raise RuntimeError('deque mutated during iteration')
        raise ValueError('%r is not in deque' % (value,))

    def insert(self, index, value, /):
        'D.insert(index, object) -- insert object before index'
        n = len(self)
        if self.maxlen is not None and n >= self.maxlen:
            raise IndexError('deque already at its maximum size')
        if index < 0:
            index = max(0, index + n)
        if index > n:
            index = n
        self._items.insert(self._first + index, value)
        self._state += 1

    def remove(self, value, /):
        'D.remove(value) -- remove first occurrence of value.'
        state = self._state
        for i in range(len(self)):
            item = self._items[self._first + i]
            same = item is value or item == value
            if state != self._state:
                raise IndexError('deque mutated during remove().')
            if same:
                del self[i]
                return
        raise ValueError('%r is not in deque' % (value,))

    def reverse(self):
        'D.reverse() -- reverse *IN PLACE*'
        self._items = list(reversed(self._items[self._first:]))
        self._first = 0
        self._state += 1

    def rotate(self, n=1, /):
        'Rotate the deque n steps to the right (default n=1).  If n is negative, rotates left.'
        size = len(self)
        if size > 1:
            items = self._items[self._first:]
            n %= size
            self._items = items[size - n:] + items[:size - n]
            self._first = 0
            self._state += 1

    def __len__(self):
        return len(self._items) - self._first

    def __bool__(self):
        return len(self._items) > self._first

    def __contains__(self, value):
        state = self._state
        for item in self._items[self._first:]:
            if item is value or item == value:
                return True
            if state != self._state:
                raise RuntimeError('deque mutated during iteration')
        return False

    def __iter__(self):
        return _deque_iterator(self, 0, 1)

    def __reversed__(self):
        return _deque_iterator(self, len(self) - 1, -1)

    def __getitem__(self, index):
        i = _place(self, index)
        return self._items[i]

    def __setitem__(self, index, value):
        i = _place(self, index)
        self._items[i] = value

    def __delitem__(self, index):
        i = _place(self, index)
        del self._items[i]
        self._state += 1

    def __add__(self, other):
        if not isinstance(other, deque):
            raise TypeError('can only concatenate deque (not "%s") to deque' % type(other).__name__)
        new = self.copy()
        new.extend(other)
        return new

    def __iadd__(self, other):
        self.extend(other)
        return self

    def __mul__(self, n):
        new = self.copy()
        new *= n
        return new

    __rmul__ = __mul__

    def __imul__(self, n):
        items = self._items[self._first:] * n
        if self.maxlen is not None and len(items) > self.maxlen:
            items = items[len(items) - self.maxlen:]
        self._items = items
        self._first = 0
        self._state += 1
        return self

    def __eq__(self, other):
        if not isinstance(other, deque):
            return NotImplemented
        return self is other or list(self) == list(other)

    def __ne__(self, other):
        if not isinstance(other, deque):
            return NotImplemented
        return list(self) != list(other)

    def __lt__(self, other):
        if not isinstance(other, deque):
            return NotImplemented
        return list(self) < list(other)

    def __le__(self, other):
        if not isinstance(other, deque):
            return NotImplemented
        return list(self) <= list(other)

    def __gt__(self, other):
        if not isinstance(other, deque):
            return NotImplemented
        return list(self) > list(other)

    def __ge__(self, other):
        if not isinstance(other, deque):
            return NotImplemented
        return list(self) >= list(other)

    def __repr__(self):
        busy = _shown.setdefault('_shown', set())
        if id(self) in busy:
            return '[...]'
        busy.add(id(self))
        try:
            items = repr(list(self))
        finally:
            busy.discard(id(self))
        if self.maxlen is None:
            return '%s(%s)' % (type(self).__name__, items)
        return '%s(%s, maxlen=%d)' % (type(self).__name__, items, self.maxlen)

    def __reduce__(self):
        state = getattr(self, '__dict__', None) or None
        if self.maxlen is None:
            return type(self), (), state, iter(self)
        return type(self), ((), self.maxlen), state, iter(self)

    @classmethod
    def __class_getitem__(cls, item):
        return _alias(cls, item)


_set_maxlen = deque.maxlen.__set__
_alias = type(list[int])
defaultdict.__class_getitem__ = classmethod(lambda cls, item: _alias(cls, item))


def _place(self, index):
    if not isinstance(index, int):
        try:
            index = index.__index__()
        except AttributeError:
            raise TypeError('sequence index must be integer, not %r' % type(index).__name__) from None
    n = len(self._items) - self._first
    if index < 0:
        index += n
    if index < 0 or index >= n:
        raise IndexError('deque index out of range')
    return self._first + index


class _deque_iterator:
    __slots__ = ('_deque', '_at', '_step', '_state')

    def __init__(self, deque, at, step):
        self._deque = deque
        self._at = at
        self._step = step
        self._state = deque._state

    def __iter__(self):
        return self

    def __next__(self):
        d = self._deque
        if d is None:
            raise StopIteration
        if d._state != self._state:
            self._deque = None
            raise RuntimeError('deque mutated during iteration')
        i = self._at
        if i < 0 or i >= len(d._items) - d._first:
            self._deque = None
            raise StopIteration
        self._at = i + self._step
        return d._items[d._first + i]

    def __length_hint__(self):
        if self._deque is None:
            return 0
        return len(self._deque) - self._at if self._step > 0 else self._at + 1


_deque_reverse_iterator = _deque_iterator


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
