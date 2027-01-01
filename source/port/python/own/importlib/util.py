"""Utility code for constructing importers, etc."""

import sys


def resolve_name(name, package):
    """Resolve a relative module name to an absolute one."""
    if not name.startswith('.'):
        return name
    elif not package:
        raise ImportError(f'no package specified for {repr(name)} (required for relative module names)')
    level = 0
    for character in name:
        if character != '.':
            break
        level += 1
    bits = package.rsplit('.', level - 1)
    if len(bits) < level:
        raise ImportError('attempted relative import beyond top-level package')
    base = bits[0]
    return f'{base}.{name[level:]}' if name[level:] else base


class _Spec:
    def __init__(self, name, origin, package):
        self.name = name
        self.loader = None
        self.origin = origin
        self.submodule_search_locations = [] if package else None
        self.parent = name if package else name.rpartition('.')[0]
        self.has_location = origin is not None

    def __repr__(self):
        return 'ModuleSpec(name=%r, loader=%r, origin=%r)' % (self.name, self.loader, self.origin)


def find_spec(name, package=None):
    """Return the spec for the specified module."""
    name = resolve_name(name, package) if name.startswith('.') else name
    module = sys.modules.get(name)
    if module is None:
        try:
            __import__(name)
        except ImportError:
            return None
        module = sys.modules[name]
    return _Spec(name, getattr(module, '__file__', None), hasattr(module, '__path__'))


def module_from_spec(spec):
    """Create a module based on the provided spec."""
    return type(sys)(spec.name)
