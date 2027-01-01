# The module gc. Objects are freed when nothing refers to them any more; there is no collector for cycles.

DEBUG_STATS = 1
DEBUG_COLLECTABLE = 2
DEBUG_UNCOLLECTABLE = 4
DEBUG_SAVEALL = 32
DEBUG_LEAK = 38
garbage = []
callbacks = []
_state = {'on': True, 'threshold': (700, 10, 10), 'debug': 0}


def enable():
    """Enable automatic garbage collection."""
    _state['on'] = True


def disable():
    """Disable automatic garbage collection."""
    _state['on'] = False


def isenabled():
    """Returns true if automatic garbage collection is enabled."""
    return _state['on']


def collect(generation=2):
    """Run the garbage collector."""
    if not 0 <= generation <= 2:
        raise ValueError('invalid generation')
    return 0


def get_threshold():
    """Return the current collection thresholds."""
    return _state['threshold']


def set_threshold(threshold0, threshold1=10, threshold2=10, /):
    """Sets the collection thresholds."""
    _state['threshold'] = (threshold0, threshold1, threshold2)


def get_count():
    """Return a three-tuple of the current collection counts."""
    return (0, 0, 0)


def get_debug():
    return _state['debug']


def set_debug(flags, /):
    _state['debug'] = flags


def get_stats():
    return [{'collections': 0, 'collected': 0, 'uncollectable': 0} for _ in range(3)]


def get_objects(generation=None):
    return []


def get_referrers(*objs):
    return []


def get_referents(*objs):
    return []


def is_tracked(obj, /):
    """Returns true if the object is tracked by the garbage collector."""
    return not isinstance(obj, (int, float, complex, str, bytes, type(None)))


def is_finalized(obj, /):
    return False


def freeze():
    pass


def unfreeze():
    pass


def get_freeze_count():
    return 0


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
