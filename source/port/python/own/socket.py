"""Names of this host: there are no sockets here."""

from _loup import native as _mark_native
import posix as _posix

AF_UNSPEC, AF_INET, AF_INET6 = 0, 2, 10
SOCK_STREAM, SOCK_DGRAM, SOCK_RAW = 1, 2, 3
IPPROTO_TCP, IPPROTO_UDP, IPPROTO_IPV6 = 6, 17, 41
AI_PASSIVE = 1
SOL_SOCKET, SO_REUSEADDR, SO_ERROR, SO_BROADCAST, SO_KEEPALIVE = 1, 2, 4, 6, 9
SHUT_RD, SHUT_WR, SHUT_RDWR = 0, 1, 2
has_ipv6 = False

error = OSError
timeout = TimeoutError


class herror(OSError):
    pass


class gaierror(OSError):
    pass


class socket:
    """Sockets cannot be made here."""

    def __init__(self, family=-1, type=-1, proto=-1, fileno=None):
        import errno, os
        raise OSError(errno.EAFNOSUPPORT, os.strerror(errno.EAFNOSUPPORT))


SocketType = socket


def gethostname():
    """Return the current host name."""
    return _posix.uname().nodename


def getfqdn(name=''):
    """Get fully qualified domain name from name."""
    return name.strip() if name and name != '0.0.0.0' else gethostname()


_mark_native(globals())
