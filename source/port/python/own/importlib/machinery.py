"""The machinery of importlib: finders, loaders, hooks, etc."""

from importlib.util import _Spec as ModuleSpec

SOURCE_SUFFIXES = ['.py']
BYTECODE_SUFFIXES = ['.pyc']
DEBUG_BYTECODE_SUFFIXES = OPTIMIZED_BYTECODE_SUFFIXES = BYTECODE_SUFFIXES
EXTENSION_SUFFIXES = []


def all_suffixes():
    """Returns a list of all recognized module suffixes for this process"""
    return SOURCE_SUFFIXES + BYTECODE_SUFFIXES + EXTENSION_SUFFIXES


class BuiltinImporter:
    """Meta path import for built-in modules."""


class FrozenImporter:
    """Meta path import for frozen modules."""


class PathFinder:
    """Meta path finder for sys.path and package __path__ attributes."""


class FileFinder:
    """File-based finder."""


class SourceFileLoader:
    """Concrete implementation of SourceLoader using the file system."""


class SourcelessFileLoader:
    """Loader which handles sourceless file imports."""


class ExtensionFileLoader:
    """Loader for extension modules."""


class NamespaceLoader:
    pass


class WindowsRegistryFinder:
    pass
