# The module atexit (after Modules/atexitmodule.c). The interpreter calls _run_exitfuncs() when it ends.

_calls = []


def register(func, /, *args, **kwargs):
    """Register a function to be executed upon normal program termination"""
    if not callable(func):
        raise TypeError('the first argument must be callable')
    _calls.append((func, args, kwargs))
    return func


def unregister(func, /):
    """Unregister an exit function which was previously registered using atexit.register"""
    _calls[:] = [c for c in _calls if c[0] != func]


def _clear():
    """Clear the list of previously registered exit functions."""
    _calls.clear()


def _ncallbacks():
    """Return the number of registered exit functions."""
    return len(_calls)


def _run_exitfuncs():
    """Run all registered exit functions."""
    while _calls:
        func, args, kwargs = _calls.pop()
        try:
            func(*args, **kwargs)
        except SystemExit:
            raise
        except BaseException as e:
            import sys
            import traceback
            print('Exception ignored in atexit callback: %r' % (func,), file=sys.stderr)
            traceback.print_exception(e)


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
