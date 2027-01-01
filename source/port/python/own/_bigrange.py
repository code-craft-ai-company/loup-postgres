# Ranges whose numbers need more than 64 bits; range() answers one of these for such arguments.

class longrange_iterator:
    __module__ = 'builtins'

    def __init__(self, start, step, n):
        self._next = start
        self._step = step
        self._left = n

    def __iter__(self):
        return self

    def __next__(self):
        if self._left <= 0:
            raise StopIteration
        self._left -= 1
        v = self._next
        self._next = v + self._step
        return v

    def __length_hint__(self):
        return self._left

    def __reduce__(self):
        return iter, (range(self._next, self._next + self._left * self._step, self._step),), None

    def __setstate__(self, n):
        n = min(max(n, 0), self._left)
        self._next += n * self._step
        self._left -= n


class range:
    """range(stop) -> range object
range(start, stop[, step]) -> range object"""
    __module__ = 'builtins'

    def __init__(self, *args):
        if len(args) == 1:
            args = (0, args[0])
        self.start, self.stop = args[0].__index__(), args[1].__index__()
        self.step = args[2].__index__() if len(args) > 2 else 1
        if self.step == 0:
            raise ValueError('range() arg 3 must not be zero')
        if self.step > 0:
            self._n = max(0, (self.stop - self.start + self.step - 1) // self.step)
        else:
            self._n = max(0, (self.start - self.stop - self.step - 1) // -self.step)

    def __len__(self):
        return self._n

    def __bool__(self):
        return self._n > 0

    def __iter__(self):
        return longrange_iterator(self.start, self.step, self._n)

    def __reversed__(self):
        return longrange_iterator(self.start + (self._n - 1) * self.step, -self.step, self._n)

    def __getitem__(self, i):
        if isinstance(i, slice):
            n = self._n
            step = 1 if i.step is None else i.step
            if step == 0:
                raise ValueError('slice step cannot be zero')
            low, high = (0, n) if step > 0 else (-1, n - 1)

            def place(v, default):
                if v is None:
                    return default
                if v < 0:
                    return max(v + n, low)
                return min(v, high)
            start = place(i.start, low if step > 0 else high)
            stop = place(i.stop, high if step > 0 else low)
            return _range(self.start + start * self.step, self.start + stop * self.step, self.step * step)
        i = i.__index__()
        if i < 0:
            i += self._n
        if not 0 <= i < self._n:
            raise IndexError('range object index out of range')
        return self.start + i * self.step

    def __contains__(self, v):
        if not isinstance(v, int):
            return any(v == x for x in self)
        d = v - self.start
        return d % self.step == 0 and 0 <= d // self.step < self._n

    def count(self, v):
        return int(v in self)

    def index(self, v):
        if v in self:
            return (v - self.start) // self.step
        raise ValueError('%r is not in range' % (v,))

    def _key(self):
        return self._n, self.start if self._n else None, self.step if self._n > 1 else None

    def __eq__(self, other):
        if not isinstance(other, (range, _range)):
            return NotImplemented
        return self._key() == range(other.start, other.stop, other.step)._key()

    def __hash__(self):
        return hash(self._key())

    def __repr__(self):
        if self.step == 1:
            return 'range(%r, %r)' % (self.start, self.stop)
        return 'range(%r, %r, %r)' % (self.start, self.stop, self.step)

    def __reduce__(self):
        return _range, (self.start, self.stop, self.step)


import builtins
_range = builtins.range
del builtins
