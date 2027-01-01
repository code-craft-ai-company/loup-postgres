"""What programs take from the original's importlib._bootstrap."""

from importlib.util import _Spec as ModuleSpec


def _load(spec):
    import sys
    __import__(spec.name)
    return sys.modules[spec.name]
