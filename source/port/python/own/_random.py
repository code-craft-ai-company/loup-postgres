# The module _random (after Modules/_randommodule.c).

from _loup import twister


class Random:
    "Random() -> create a random number generator with its own internal state."
    __module__ = '_random'

    def __new__(cls, *args, **kwds):
        self = object.__new__(cls)
        self._twister = twister()
        return self

    def __init__(self, x=None):
        Random.seed(self, x)

    def seed(self, n=None, /):
        "seed([n]) -> None. Defaults to use urandom and falls back to a combination of the current time and the process identifier."
        if n is None:
            from posix import urandom
            n = int.from_bytes(urandom(2496), 'little')
        elif isinstance(n, int):
            n = abs(n)
        else:
            n = hash(n) & 0xffffffffffffffff
        self._twister.seed(n)

    def random(self):
        "random() -> x in the interval [0, 1)."
        return self._twister.random()

    def getrandbits(self, k, /):
        "getrandbits(k) -> x.  Generates an int with k random bits."
        return self._twister.getrandbits(k)

    def getstate(self):
        "getstate() -> tuple containing the current state."
        return self._twister.getstate()

    def setstate(self, state, /):
        "setstate(state) -> None.  Restores generator state."
        self._twister.setstate(state)
