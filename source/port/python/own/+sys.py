from _structseq import make as _make

version_info = _make('sys.version_info', 'major minor micro releaselevel serial', doc="""sys.version_info

Version information as a named tuple.""")((3, 12, 3, 'final', 0))
float_info = _make('sys.float_info', 'max max_exp max_10_exp min min_exp min_10_exp dig mant_dig epsilon radix rounds')((
    1.7976931348623157e+308, 1024, 308, 2.2250738585072014e-308, -1021, -307, 15, 53, 2.220446049250313e-16, 2, 1))
int_info = _make('sys.int_info', 'bits_per_digit sizeof_digit default_max_str_digits str_digits_check_threshold')((
    30, 4, 4300, 640))
hash_info = _make('sys.hash_info', 'width modulus inf nan imag algorithm hash_bits seed_bits cutoff')((
    64, 2305843009213693951, 314159, 0, 1000003, 'siphash13', 64, 128, 0))
thread_info = _make('sys.thread_info', 'name lock version')((None, None, None))
flags = _make('sys.flags', 'debug inspect interactive optimize dont_write_bytecode no_user_site no_site ignore_environment '
              'verbose bytes_warning quiet hash_randomization isolated dev_mode utf8_mode warn_default_encoding safe_path '
              'int_max_str_digits')((0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, False, 0, 0, False, 4300))
float_repr_style = 'short'
abiflags = ''
_git = ('CPython', '', '')
_framework = ''
_home = None
_stdlib_dir = '/usr/lib/python3.12'
_xoptions = {}
pycache_prefix = None
path_importer_cache = {}
orig_argv = []
builtin_module_names = ('_abc', '_codecs', '_collections', '_functools', '_sre', '_struct', '_thread', '_weakref', 'array',
                        'atexit', 'binascii', 'builtins', 'cmath', 'errno', 'gc', 'itertools', 'marshal', 'math', 'posix',
                        'sys', 'time', 'unicodedata')
stdlib_module_names = frozenset(builtin_module_names)
_digits = [4300]


def _implementation():
    def init(self, /, **names):
        self.__dict__.update(names)

    def show(self):
        name = 'namespace' if type(self) is SimpleNamespace else type(self).__name__
        d = self.__dict__
        if id(self) in shown:
            return name + '(...)'
        shown.append(id(self))
        try:
            return '%s(%s)' % (name, ', '.join('%s=%r' % i for i in d.items()))
        finally:
            shown.pop()

    def equal(self, other):
        if not isinstance(other, SimpleNamespace):
            return NotImplemented
        return self.__dict__ == other.__dict__

    def reduce(self):
        return type(self), (), self.__dict__
    shown = []
    SimpleNamespace = type('SimpleNamespace', (), {
        '__module__': 'types', '__doc__': 'A simple attribute-based namespace.\n\nSimpleNamespace(**kwargs)',
        '__init__': init, '__repr__': show, '__eq__': equal, '__reduce__': reduce, '__hash__': None})
    return SimpleNamespace(name='cpython', cache_tag='cpython-312', version=version_info, hexversion=51119088,
                           _multiarch='x86_64-linux-gnu')


implementation = _implementation()
del _implementation


def getfilesystemencodeerrors():
    "Return the error mode used Unicode to OS filename conversion."
    return 'surrogateescape'


def get_int_max_str_digits():
    "Return the maximum string digits limit for non-binary int<->str conversions."
    return _digits[0]


def set_int_max_str_digits(maxdigits):
    "Set the maximum string digits limit for non-binary int<->str conversions."
    if maxdigits and maxdigits < 640:
        raise ValueError('maxdigits must be 0 or larger than 640')
    _digits[0] = maxdigits


def getswitchinterval():
    return 0.005


def setswitchinterval(interval, /):
    pass


def getallocatedblocks():
    return 0


def _clear_type_cache():
    pass


def _current_frames():
    return {}


def displayhook(object, /):
    "Print an object to sys.stdout and also save it in builtins._"
    if object is None:
        return
    import builtins
    builtins._ = None
    print(repr(object))
    builtins._ = object


def excepthook(exctype, value, traceback, /):
    "Handle an exception by displaying it with a traceback on sys.stderr."
    from traceback import print_exception
    print_exception(exctype, value, traceback)


def unraisablehook(unraisable, /):
    excepthook(unraisable.exc_type, unraisable.exc_value, unraisable.exc_traceback)


_asyncgen_hooks = _make('sys.asyncgen_hooks', 'firstiter finalizer')((None, None))
_origin_depth = 0


def get_asyncgen_hooks():
    """Return the installed asynchronous generators hooks."""
    return _asyncgen_hooks


def set_asyncgen_hooks(firstiter=..., finalizer=...):
    """Set a finalizer for async generators objects."""
    global _asyncgen_hooks
    a, b = _asyncgen_hooks
    _asyncgen_hooks = type(_asyncgen_hooks)((a if firstiter is ... else firstiter, b if finalizer is ... else finalizer))


def get_coroutine_origin_tracking_depth():
    """Check status of origin tracking for coroutine objects in this thread."""
    return _origin_depth


def set_coroutine_origin_tracking_depth(depth):
    """Enable or disable origin tracking for coroutine objects in this thread."""
    global _origin_depth
    if depth < 0:
        raise ValueError('depth must be >= 0')
    _origin_depth = depth


__displayhook__ = displayhook
__excepthook__ = excepthook
__unraisablehook__ = unraisablehook
del _make
