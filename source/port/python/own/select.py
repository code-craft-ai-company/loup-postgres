# The module select.

error = OSError
POLLIN, POLLPRI, POLLOUT, POLLERR, POLLHUP, POLLNVAL = 1, 2, 4, 8, 16, 32


def select(rlist, wlist, xlist, timeout=None, /):
    """Wait until one or more file descriptors are ready for some kind of I/O."""
    return list(rlist), list(wlist), []


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
