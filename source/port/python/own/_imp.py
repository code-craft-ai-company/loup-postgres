# The module _imp.

check_hash_based_pycs = 'default'


def lock_held():
    return False


def acquire_lock():
    pass


def release_lock():
    pass


def extension_suffixes():
    return []


def is_builtin(name, /):
    import sys
    return -1 if name in ('sys', 'builtins') else int(name in sys.builtin_module_names)


def is_frozen(name, /):
    return False
