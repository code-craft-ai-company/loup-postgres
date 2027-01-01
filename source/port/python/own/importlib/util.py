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


def cache_from_source(path, debug_override=None, *, optimization=None):
    """Given the path to a .py file, return the path to its .pyc file."""
    head, _, tail = path.rpartition('/')
    base = tail.rpartition('.')[0] or tail
    almost = '%s.%s' % (base, sys.implementation.cache_tag)
    optimization = '' if optimization is None else str(optimization)
    if optimization != '':
        if not optimization.isalnum():
            raise ValueError('{!r} is not alphanumeric'.format(optimization))
        almost += '.opt-' + optimization
    return (head + '/' if head else '') + '__pycache__/' + almost + '.pyc'


def source_from_cache(path):
    """Given the path to a .pyc. file, return the path to its .py file."""
    head, _, file = path.rpartition('/')
    head, _, cache = head.rpartition('/')
    if cache != '__pycache__':
        raise ValueError('__pycache__ not bottom-level directory in %r' % (path,))
    dots = file.count('.')
    if dots not in {2, 3}:
        raise ValueError('expected only 2 or 3 dots in %r' % (file,))
    return (head + '/' if head else '') + file.partition('.')[0] + '.py'
