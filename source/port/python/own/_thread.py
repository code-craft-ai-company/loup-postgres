# The module _thread: there is one thread.

error = RuntimeError
TIMEOUT_MAX = 9223372036.0
_ident = 1


def get_ident():
    """Return a non-zero integer that uniquely identifies the current thread."""
    return 139637976727552


get_native_id = get_ident


def start_new_thread(function, args, kwargs={}, /):
    """Start a new thread and return its identifier."""
    raise RuntimeError("can't start new thread")


start_new = start_new_thread


def daemon_threads_allowed():
    return False


def exit():
    """This is synonymous to ``raise SystemExit''."""
    raise SystemExit


exit_thread = exit


def interrupt_main(signum=2, /):
    raise KeyboardInterrupt


def stack_size(size=0, /):
    return 0


def _count():
    return 0


class LockType:
    """A lock object is a synchronization primitive."""
    __module__ = '_thread'
    __name__ = 'lock'
    __slots__ = ('_held', '__weakref__')

    def __init__(self):
        self._held = False

    def acquire(self, blocking=True, timeout=-1):
        if not blocking and timeout != -1:
            raise ValueError("can't specify a timeout for a non-blocking call")
        if timeout < 0 and timeout != -1:
            raise ValueError('timeout value must be a non-negative number')
        if self._held:
            if not blocking or timeout >= 0:
                return False
            raise RuntimeError('deadlock: the only thread waits for a lock that it holds')
        self._held = True
        return True

    acquire_lock = acquire

    def release(self):
        if not self._held:
            raise RuntimeError('release unlocked lock')
        self._held = False

    release_lock = release

    def locked(self):
        return self._held

    locked_lock = locked

    def _at_fork_reinit(self):
        self._held = False

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *args):
        self.release()

    def __repr__(self):
        return '<%s _thread.lock object at %#x>' % ('locked' if self._held else 'unlocked', id(self))


def allocate_lock():
    """Create a new lock object."""
    return LockType()


allocate = allocate_lock


class RLock:
    __module__ = '_thread'
    __slots__ = ('_count', '__weakref__')

    def __init__(self):
        self._count = 0

    def acquire(self, blocking=True, timeout=-1):
        self._count += 1
        return True

    def release(self):
        if self._count == 0:
            raise RuntimeError('cannot release un-acquired lock')
        self._count -= 1

    def _is_owned(self):
        return self._count > 0

    def _acquire_restore(self, state):
        self._count = state[0]

    def _release_save(self):
        if self._count == 0:
            raise RuntimeError('cannot release un-acquired lock')
        state = (self._count, get_ident())
        self._count = 0
        return state

    def _recursion_count(self):
        return self._count

    def _at_fork_reinit(self):
        self._count = 0

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *args):
        self.release()

    def __repr__(self):
        return '<%s _thread.RLock object owner=%d count=%d at %#x>' % (
            'locked' if self._count else 'unlocked', get_ident() if self._count else 0, self._count, id(self))


class _local:
    """Thread-local data"""
    __module__ = '_thread'

    def __new__(cls, /, *args, **kw):
        if (args or kw) and cls.__init__ is object.__init__:
            raise TypeError('Initialization arguments are not supported')
        return object.__new__(cls)


class _ExceptHookArgs(tuple):
    exc_type = property(lambda self: self[0])
    exc_value = property(lambda self: self[1])
    exc_traceback = property(lambda self: self[2])
    thread = property(lambda self: self[3])


def _excepthook(args):
    import traceback
    traceback.print_exception(args.exc_type, args.exc_value, args.exc_traceback)


def _set_sentinel():
    return allocate_lock()


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
