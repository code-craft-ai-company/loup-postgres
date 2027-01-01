"""The event loop: tasks, timers and calls, but no sockets, pipes, signals or child processes."""

import time

from . import base_events
from . import events

__all__ = (
    'SelectorEventLoop',
    'DefaultEventLoopPolicy',
    'EventLoop',
)


class _Sleeper:
    """A selector that has nothing to watch."""

    def __init__(self, loop):
        self._loop = loop

    def select(self, timeout=None):
        if timeout is None:
            raise RuntimeError('the event loop waits for something that cannot happen: there are no sockets or threads')
        if timeout > 0:
            time.sleep(timeout)
        return []

    def close(self):
        pass


class SelectorEventLoop(base_events.BaseEventLoop):
    def __init__(self, selector=None):
        super().__init__()
        self._selector = selector or _Sleeper(self)

    def _process_events(self, event_list):
        pass

    def _write_to_self(self):
        pass

    def close(self):
        if self.is_running():
            raise RuntimeError("Cannot close a running event loop")
        if not self.is_closed():
            super().close()
            self._selector.close()

    def add_signal_handler(self, sig, callback, *args):
        raise RuntimeError('set_wakeup_fd only works in main thread of the main interpreter')

    def remove_signal_handler(self, sig):
        return False


EventLoop = _UnixSelectorEventLoop = SelectorEventLoop


class _UnixDefaultEventLoopPolicy(events.BaseDefaultEventLoopPolicy):
    """UNIX event loop policy."""
    _loop_factory = SelectorEventLoop


DefaultEventLoopPolicy = _UnixDefaultEventLoopPolicy
