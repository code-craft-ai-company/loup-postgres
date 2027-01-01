"""Names of this host: there are no sockets here."""

from _loup import native as _mark_native
import posix as _posix

error = OSError
timeout = TimeoutError


class herror(OSError):
    pass


class gaierror(OSError):
    pass


def gethostname():
    """Return the current host name."""
    return _posix.uname().nodename


def getfqdn(name=''):
    """Get fully qualified domain name from name."""
    return name.strip() if name and name != '0.0.0.0' else gethostname()


_mark_native(globals())
