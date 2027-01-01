# The module _operator: operator.py has all but this.

def _compare_digest(a, b, /):
    """Return 'a == b'."""
    if isinstance(a, str) and isinstance(b, str):
        if not a.isascii() or not b.isascii():
            raise TypeError('comparing strings with non-ASCII characters is not supported')
        a, b = a.encode(), b.encode()
    elif isinstance(a, str) or isinstance(b, str):
        raise TypeError("unsupported operand types(s) or combination of types: '%s' and '%s'"
                        % (type(a).__name__, type(b).__name__))
    a, b = bytes(memoryview(a)), bytes(memoryview(b))
    wrong = len(a) ^ len(b)
    for x, y in zip(a, b):
        wrong |= x ^ y
    return wrong == 0


import sys as _sys
__doc__ = getattr(_sys.modules.get('operator'), '__doc__', None)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
