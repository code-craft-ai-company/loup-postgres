"""Processes cannot be started here."""

from _loup import native as _mark_native


def fork_exec(*args):
    """Spawn a fresh new child process."""
    import errno, os
    raise OSError(errno.ENOSYS, os.strerror(errno.ENOSYS))


_mark_native(globals())
del _mark_native
