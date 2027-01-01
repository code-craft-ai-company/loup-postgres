"""What programs take from the original's importlib._bootstrap_external."""

from importlib.util import cache_from_source, source_from_cache

SOURCE_SUFFIXES = ['.py']
BYTECODE_SUFFIXES = ['.pyc']
EXTENSION_SUFFIXES = []


class SourceFileLoader:
    def __init__(self, fullname, path):
        self.name = fullname
        self.path = path


class SourcelessFileLoader(SourceFileLoader):
    pass
