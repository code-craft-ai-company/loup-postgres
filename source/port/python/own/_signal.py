# The module _signal. The program that holds the interpreter deals with signals itself.

from _structseq import make as _make

SIG_DFL, SIG_IGN = 0, 1
SIG_BLOCK, SIG_UNBLOCK, SIG_SETMASK = 0, 1, 2
(SIGHUP, SIGINT, SIGQUIT, SIGILL, SIGTRAP, SIGABRT, SIGBUS, SIGFPE, SIGKILL, SIGUSR1, SIGSEGV, SIGUSR2, SIGPIPE, SIGALRM,
 SIGTERM, SIGSTKFLT, SIGCHLD, SIGCONT, SIGSTOP, SIGTSTP, SIGTTIN, SIGTTOU, SIGURG, SIGXCPU, SIGXFSZ, SIGVTALRM, SIGPROF,
 SIGWINCH, SIGIO, SIGPWR, SIGSYS) = range(1, 32)
SIGIOT, SIGPOLL, SIGCLD, SIGRTMIN, SIGRTMAX, NSIG = 6, 29, 17, 34, 64, 65
ITIMER_REAL, ITIMER_VIRTUAL, ITIMER_PROF = 0, 1, 2


class ItimerError(OSError):
    pass


_handlers = {}


def default_int_handler(signalnum, frame, /):
    """The default handler for SIGINT installed by Python."""
    raise KeyboardInterrupt


def getsignal(signalnum, /):
    """Return the current action for the given signal."""
    return _handlers.get(int(signalnum), 0)


def signal(signalnum, handler, /):
    """Set the action for the given signal."""
    if not 1 <= signalnum < NSIG:
        raise ValueError('signal number out of range')
    if not callable(handler) and handler not in (0, 1):
        raise TypeError('signal handler must be signal.SIG_IGN, signal.SIG_DFL, or a callable object')
    if signalnum in (SIGKILL, SIGSTOP):
        raise OSError(22, 'Invalid argument')
    old = getsignal(signalnum)
    _handlers[int(signalnum)] = handler
    return old


def raise_signal(signalnum, /):
    """Send a signal to the executing process."""
    h = getsignal(signalnum)
    if callable(h):
        h(signalnum, None)


def strsignal(signalnum, /):
    return None


def alarm(seconds, /):
    return 0


def valid_signals():
    return set(range(1, NSIG)) - {32, 33}


def set_wakeup_fd(fd, /, *, warn_on_full_buffer=True):
    return -1


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
