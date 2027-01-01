#!/usr/bin/env python3
"""Copies the standard library of Python 3.12 into source/port/python/lib, with the changes below.

Usage: vendor.py CPYTHON_SOURCE

Modules that Python has in C are in source/port/python/own (Python) or in Loup. What cannot work in the server (sockets,
processes, windows, compilers of extensions, the tests) is left out.
"""
import os, shutil, sys

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "source", "port", "python", "lib")

LEFT_OUT = set("""
__hello__.py __phello__ _aix_support.py _osx_support.py _pyio.py aifc.py bz2.py cProfile.py cgi.py cgitb.py compileall.py
crypt.py ctypes curses dbm ensurepip ftplib.py http idlelib imaplib.py importlib io.py lib2to3 lzma.py mailbox.py
modulefinder.py msilib multiprocessing nntplib.py pipes.py poplib.py profile.py pstats.py pty.py py_compile.py
pydoc_data shelve.py site-packages site.py smtplib.py socket.py socketserver.py sqlite3 ssl.py sunau.py
symtable.py telnetlib.py test tkinter trace.py tracemalloc.py tty.py turtle.py turtledemo venv webbrowser.py wsgiref xmlrpc
zipapp.py zipimport.py _pylong.py LICENSE.txt __pycache__ _sitebuiltins.py
""".split())

# Parts of packages that belong to other systems or that source/port/python/own has.
PARTS = ("asyncio/proactor_events.py", "asyncio/unix_events.py", "asyncio/windows_events.py", "asyncio/windows_utils.py")

# The messages of the modules in C, where those in Python have others.
CHANGES = {
    # (our _json indents, too)
    "json/encoder.py": [
        ("""        if (_one_shot and c_make_encoder is not None
                and self.indent is None):
""", """        if _one_shot and c_make_encoder is not None:
"""),
    ],
    "_py_abc.py": [
        ("""from _weakrefset import WeakSet
""", """from _weakrefset import WeakSet
from _loup import shape as _shape
"""),
        ("""        # Set up inheritance registry
""", """        if '__abc_tpflags__' in namespace:
            _shape(cls, 1 if cls.__abc_tpflags__ == 1 << 5 else 2)
            del cls.__abc_tpflags__
        # Set up inheritance registry
"""),
        ("""        cls._abc_registry.add(subclass)
""", """        cls._abc_registry.add(subclass)
        _shape(subclass, cls)
"""),
    ],
    "_pydatetime.py": [
        ("""raise ValueError('year must be in %d..%d' % (MINYEAR, MAXYEAR), year)""", """raise ValueError('year %i is out of range' % year)"""),
        ("""raise ValueError('month must be in 1..12', month)""", """raise ValueError('month must be in 1..12')"""),
        ("""raise ValueError('day must be in 1..%d' % dim, day)""", """raise ValueError('day is out of range for month')"""),
        ("""'hour must be in 0..23', hour)""", """'hour must be in 0..23')"""),
        ("""'minute must be in 0..59', minute)""", """'minute must be in 0..59')"""),
        ("""'second must be in 0..59', second)""", """'second must be in 0..59')"""),
        ("""'microsecond must be in 0..999999', microsecond)""", """'microsecond must be in 0..999999')"""),
        ("""'fold must be either 0 or 1', fold)""", """'fold must be either 0 or 1')"""),
        (""""timedelta # of days is too large: %d" % d)""", """"days=%d; must have magnitude <= 999999999" % d)"""),
        ("""raise OverflowError("result out of range")""", """raise OverflowError("date value out of range")"""),
        ("""f"Invalid weekday: {day} (range is [1, 7])\"""", """f"Invalid day: {day} (range is [1, 7])\""""),
        ("""return (f'{self.__class__.__name__}'
                f'(year=""", """return (f'datetime.{self.__class__.__name__}'
                f'(year="""),
    ],
    "_pydecimal.py": [
        ("""raise error(explanation)""", """raise error([condition])"""),
        ("""[f.__name__ for f, v in self.flags.items() if v]""", """[f.__name__ for f in _printed if self.flags.get(f)]"""),
        ("""[t.__name__ for t, v in self.traps.items() if v]""", """[t.__name__ for t in _printed if self.traps.get(t)]"""),
        ("""# Map conditions (per the spec) to signals
""", """# In the order in which they are printed.
_printed = [Clamped, InvalidOperation, DivisionByZero, Inexact, FloatOperation, Overflow, Rounded, Subnormal, Underflow]

# Map conditions (per the spec) to signals
"""),
    ],
}


def main():
    source = os.path.join(sys.argv[1], "Lib")
    shutil.rmtree(OUT, ignore_errors=True)
    for folder, folders, files in os.walk(source):
        rel = os.path.relpath(folder, source)
        folders[:] = sorted(d for d in folders if d not in ("__pycache__", "test", "tests") and not (rel == "." and d in LEFT_OUT))
        for name in sorted(files):
            if not name.endswith(".py") or (rel == "." and name in LEFT_OUT):
                continue
            where = os.path.normpath(os.path.join(rel, name))
            if where in PARTS:
                continue
            text = open(os.path.join(folder, name), encoding="utf-8").read()
            for old, new in CHANGES.get(where, ()):
                if old not in text:
                    sys.exit("%s: no longer there: %s" % (where, old))
                text = text.replace(old, new)
            os.makedirs(os.path.join(OUT, rel), exist_ok=True)
            with open(os.path.join(OUT, where), "w", encoding="utf-8") as f:
                f.write(text)


main()
