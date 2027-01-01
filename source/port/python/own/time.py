"""This module provides various functions to manipulate time values.

There are two standard representations of time.  One is the number
of seconds since the Epoch, in UTC (a.k.a. GMT).  It may be an integer
or a floating point number (to represent fractions of seconds).
The epoch is the point where the time starts, the return value of time.gmtime(0).
It is January 1, 1970, 00:00:00 (UTC) on all platforms.

The other representation is a tuple of 9 integers giving local time."""

# After Modules/timemodule.c.

import _posix
from _structseq import make as _make

struct_time = _make('time.struct_time', 'tm_year tm_mon tm_mday tm_hour tm_min tm_sec tm_wday tm_yday tm_isdst',
                    'tm_zone tm_gmtoff', """The time value as returned by gmtime(), localtime(), and strptime(), and
 accepted by asctime(), mktime() and strftime().  May be considered as a
 sequence of 9 integers.

 Note that several fields' values are not the same as those defined by
 the C language standard for struct tm.  For example, the value of the
 field tm_year is the actual year, not year - 1900.  See individual
 fields' descriptions for details.""")

CLOCK_REALTIME = 0
CLOCK_MONOTONIC = 1
CLOCK_PROCESS_CPUTIME_ID = 2
CLOCK_THREAD_CPUTIME_ID = 3
CLOCK_MONOTONIC_RAW = 4
CLOCK_BOOTTIME = 7
CLOCK_TAI = 11
_STRUCT_TM_ITEMS = 11


def time():
    """time() -> floating point number

Return the current time in seconds since the Epoch.
Fractions of a second may be present if the system clock provides them."""
    return _posix.now() / 1000000000


def time_ns():
    """time_ns() -> int

Return the current time in nanoseconds since the Epoch."""
    return _posix.now()


def monotonic():
    """monotonic() -> float

Monotonic clock, cannot go backward."""
    return _posix.monotonic() / 1000000000


def monotonic_ns():
    """monotonic_ns() -> int

Monotonic clock, cannot go backward, as nanoseconds."""
    return _posix.monotonic()


def perf_counter():
    """perf_counter() -> float

Performance counter for benchmarking."""
    return _posix.monotonic() / 1000000000


def perf_counter_ns():
    """perf_counter_ns() -> int

Performance counter for benchmarking as nanoseconds."""
    return _posix.monotonic()


def process_time_ns():
    """process_time() -> int

Process time for profiling as nanoseconds:
sum of the kernel and user-space CPU time."""
    fd = _posix.open('/proc/self/schedstat', 0, 0)
    if fd < 0:
        return _posix.monotonic()
    text = _posix.read(fd, 100)
    _posix.close(fd)
    return int(text.split()[0])


def process_time():
    """process_time() -> float

Process time for profiling: sum of the kernel and user-space CPU time."""
    return process_time_ns() / 1000000000


thread_time_ns = process_time_ns
thread_time = process_time


def clock_gettime_ns(clk_id, /):
    """clock_gettime_ns(clk_id) -> int

Return the time of the specified clock clk_id as nanoseconds."""
    if clk_id == CLOCK_REALTIME:
        return _posix.now()
    if clk_id in (CLOCK_PROCESS_CPUTIME_ID, CLOCK_THREAD_CPUTIME_ID):
        return process_time_ns()
    if clk_id in (CLOCK_MONOTONIC, CLOCK_MONOTONIC_RAW, CLOCK_BOOTTIME):
        return _posix.monotonic()
    raise OSError(22, 'Invalid argument')


def clock_gettime(clk_id, /):
    """clock_gettime(clk_id) -> float

Return the time of the specified clock clk_id."""
    return clock_gettime_ns(clk_id) / 1000000000


def clock_getres(clk_id, /):
    """clock_getres(clk_id) -> floating point number

Return the resolution (precision) of the specified clock clk_id."""
    return 1e-09


def get_clock_info(name, /):
    """get_clock_info(name: str) -> dict

Get information of the specified clock."""
    from types import SimpleNamespace
    known = {'time': ('CLOCK_REALTIME', False, True), 'monotonic': ('CLOCK_MONOTONIC', True, False),
             'perf_counter': ('CLOCK_MONOTONIC', True, False), 'process_time': ('CLOCK_PROCESS_CPUTIME_ID', True, False),
             'thread_time': ('CLOCK_THREAD_CPUTIME_ID', True, False)}
    if name not in known:
        raise ValueError('unknown clock')
    clock, monotonic, adjustable = known[name]
    return SimpleNamespace(implementation='clock_gettime(%s)' % clock, monotonic=monotonic, adjustable=adjustable,
                           resolution=1e-09)


def sleep(seconds, /):
    """sleep(seconds)

Delay execution for a given number of seconds.  The argument may be
a floating point number for subsecond precision."""
    if isinstance(seconds, float) and seconds != seconds:
        raise ValueError('Invalid value NaN (not a number)')
    if not isinstance(seconds, (int, float)):
        seconds = seconds.__index__() if hasattr(seconds, '__index__') else _not_number(seconds)
    if seconds < 0:
        raise ValueError('sleep length must be non-negative')
    if seconds > 9223372036:
        raise OverflowError('timestamp too large to convert to C _PyTime_t')
    _posix.sleep(int(seconds * 1000000 + 0.999999))


def _not_number(x):
    raise TypeError("'%s' object cannot be interpreted as an integer" % type(x).__name__)


def _seconds(when):
    if when is None:
        return _posix.now() // 1000000000
    if isinstance(when, float):
        if when != when:
            raise ValueError('Invalid value NaN (not a number)')
        if not -9.3e18 < when < 9.2e18:
            raise OverflowError('timestamp out of range for platform time_t')
        return int(when // 1)
    if not isinstance(when, int):
        when = when.__index__() if hasattr(when, '__index__') else _not_number(when)
    if not -9223372036854775808 <= when <= 9223372036854775807:
        raise OverflowError('timestamp out of range for platform time_t')
    return when


def _broken(when, local):
    t = _posix.broken(when, local)
    if t is None:
        raise OverflowError('timestamp out of range for platform time_t')
    return t


def gmtime(seconds=None, /):
    """gmtime([seconds]) -> (tm_year, tm_mon, tm_mday, tm_hour, tm_min,
                       tm_sec, tm_wday, tm_yday, tm_isdst)

Convert seconds since the Epoch to a time tuple expressing UTC (a.k.a.
GMT).  When 'seconds' is not passed in, convert the current time instead.

If the platform supports the tm_gmtoff and tm_zone, they are available as
attributes only."""
    t = _broken(_seconds(seconds), False)
    return struct_time(t[:9] + ('UTC', 0))


def localtime(seconds=None, /):
    """localtime([seconds]) -> (tm_year,tm_mon,tm_mday,tm_hour,tm_min,
                          tm_sec,tm_wday,tm_yday,tm_isdst)

Convert seconds since the Epoch to a time tuple expressing local time.
When 'seconds' is not passed in, convert the current time instead."""
    return struct_time(_broken(_seconds(seconds), True))


def _fields(t, name):
    if not isinstance(t, tuple):
        raise TypeError('Tuple or struct_time argument required')
    if len(t) != 9:
        raise TypeError('%s(): illegal time tuple argument' % name)
    for x in t:
        if not isinstance(x, int):
            _not_number(x)
    return list(t)


def _checked(t, name):
    y, mon, day, hour, minute, sec, wday, yday, isdst = _fields(t, name)
    mon = mon or 1
    if not 1 <= mon <= 12:
        raise ValueError('month out of range')
    day = day or 1
    if not 1 <= day <= 31:
        raise ValueError('day of month out of range')
    if not 0 <= hour <= 23:
        raise ValueError('hour out of range')
    if not 0 <= minute <= 59:
        raise ValueError('minute out of range')
    if not 0 <= sec <= 61:
        raise ValueError('seconds out of range')
    if wday < -1:
        raise ValueError('day of week out of range')
    yday = yday or 1
    if not 1 <= yday <= 366:
        raise ValueError('day of year out of range')
    return y, mon, day, hour, minute, sec, wday % 7, yday, max(-1, min(1, isdst))


def strftime(format, t=None, /):
    """strftime(format[, tuple]) -> string

Convert a time tuple to a string according to a format specification.
See the library reference manual for formatting codes. When the time tuple
is not present, current time as returned by localtime() is used."""
    if not isinstance(format, str):
        raise TypeError('strftime() argument 1 must be str, not %s' % type(format).__name__)
    if t is None:
        t = localtime()
    zone = offset = None
    if type(t) is struct_time:
        zone = t.tm_zone
        offset = t.tm_gmtoff
    fields = _checked(t, 'strftime')
    if zone is None:
        zone = tzname[1 if fields[8] > 0 else 0]
    if offset is None:
        offset = -(altzone if fields[8] > 0 else timezone)
    return _posix.strftime(format, fields + (zone, offset))


_days = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')
_months = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')


def asctime(t=None, /):
    """asctime([tuple]) -> string

Convert a time tuple to a string, e.g. 'Sat Jun 06 16:26:11 1998'.
When the time tuple is not present, current time as returned by localtime()
is used."""
    if t is None:
        t = localtime()
    f = _checked(t, 'asctime')
    return '%s %s%3d %.2d:%.2d:%.2d %d' % (_days[f[6]], _months[f[1] - 1], f[2], f[3], f[4], f[5], f[0])


def ctime(seconds=None, /):
    """ctime(seconds) -> string

Convert a time in seconds since the Epoch to a string in local time.
This is equivalent to asctime(localtime(seconds)). When the time tuple is
not present, current time as returned by localtime() is used."""
    return asctime(localtime(seconds))


def _day_number(y, m, d):
    "Days from 1970-01-01 (proleptic Gregorian calendar)"
    y -= m <= 2
    era = y // 400
    yoe = y - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    return era * 146097 + yoe * 365 + yoe // 4 - yoe // 100 + doy - 719468


def mktime(t, /):
    """mktime(tuple) -> floating point number

Convert a time tuple in local time to seconds since the Epoch.
Note that mktime(gmtime(0)) will not generally return zero for most
time zones; instead the returned value will either be equal to that
of the timezone or altzone attributes on the time module."""
    y, mon, day, hour, minute, sec, _, _, isdst = _fields(t, 'mktime')
    y += (mon - 1) // 12
    mon = (mon - 1) % 12 + 1
    wall = (_day_number(y, mon, 1) + day - 1) * 86400 + hour * 3600 + minute * 60 + sec
    if not -67768040609740800 <= wall <= 67767976233532799:
        raise OverflowError('mktime argument out of range')
    found = []
    for near in (wall - 86400, wall + 86400):
        offset = _broken(near, True)[10]
        b = _broken(wall - offset, True)
        found.append((wall - offset, b[10] == offset, b[8]))
    good = [f for f in found if f[1]]
    if not good:
        return float(found[0][0])
    if isdst >= 0:
        for f in good:
            if f[2] == (isdst > 0):
                return float(f[0])
        other = _broken(good[0][0], True)
        if isdst > 0 and daylight:
            return float(good[0][0] - 3600)
        if isdst == 0 and other[8] > 0:
            return float(good[0][0] + 3600)
    return float(good[0][0])


def strptime(string, format='%a %b %d %H:%M:%S %Y', /):
    """strptime(string, format) -> struct_time

Parse a string to a time tuple according to a format specification.
See the library reference manual for formatting codes (same as
strftime())."""
    import _strptime
    return _strptime._strptime_time(string, format)


def tzset():
    """tzset()

Initialize, or reinitialize, the local timezone to the value stored in
os.environ['TZ']."""
    global timezone, altzone, daylight, tzname
    year = _posix.broken(_posix.now() // 1000000000, False)[0]
    start = _day_number(year, 1, 1) * 86400
    a = _broken(start, True)
    b = _broken(start + 86400 * 182, True)
    if a[10] < b[10]:
        timezone, altzone, tzname = -a[10], -b[10], (a[9], b[9])
    else:
        timezone, altzone, tzname = -b[10], -a[10], (b[9], a[9])
    daylight = int(a[10] != b[10])


tzset()


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
