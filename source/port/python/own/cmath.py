"""This module provides access to mathematical functions for complex
numbers."""

# After Modules/cmathmodule.c.

import math as _m
from math import copysign as _copysign, hypot as _hypot, inf, nan, pi, e, tau

infj = complex(0.0, inf)
nanj = complex(0.0, nan)
_LARGE = 1.7976931348623157e+308 / 4.0
_SQRT_LARGE = _m.sqrt(_LARGE)
_LOG_LARGE = _m.log(_LARGE)
_TINY = 2.2250738585072014e-308
_LN2 = 0.6931471805599453094
_LN10 = 2.302585092994045684


def _table(text):
    words = {'P': pi, 'P14': 0.25 * pi, 'P12': 0.5 * pi, 'P34': 0.75 * pi, 'INF': inf, 'N': nan, 'U': -9.5426319407711027e33}

    def one(w):
        v = words.get(w.lstrip('-'))
        if v is None:
            v = float(w.lstrip('-'))
        return -v if w[0] == '-' else v
    return [[complex(*map(one, c.split(','))) for c in row.split()] for row in text.split('\n') if row]


_acos = _table('''
P34,INF P,INF P,INF P,-INF P,-INF P34,-INF N,INF
P12,INF U,U U,U U,U U,U P12,-INF N,N
P12,INF U,U P12,0. P12,-0. U,U P12,-INF P12,N
P12,INF U,U P12,0. P12,-0. U,U P12,-INF P12,N
P12,INF U,U U,U U,U U,U P12,-INF N,N
P14,INF 0.,INF 0.,INF 0.,-INF 0.,-INF P14,-INF N,INF
N,INF N,N N,N N,N N,N N,-INF N,N
''')
_acosh = _table('''
INF,-P34 INF,-P INF,-P INF,P INF,P INF,P34 INF,N
INF,-P12 U,U U,U U,U U,U INF,P12 N,N
INF,-P12 U,U 0.,-P12 0.,P12 U,U INF,P12 N,N
INF,-P12 U,U 0.,-P12 0.,P12 U,U INF,P12 N,N
INF,-P12 U,U U,U U,U U,U INF,P12 N,N
INF,-P14 INF,-0. INF,-0. INF,0. INF,0. INF,P14 INF,N
INF,N N,N N,N N,N N,N INF,N N,N
''')
_asinh = _table('''
-INF,-P14 -INF,-0. -INF,-0. -INF,0. -INF,0. -INF,P14 -INF,N
-INF,-P12 U,U U,U U,U U,U -INF,P12 N,N
-INF,-P12 U,U -0.,-0. -0.,0. U,U -INF,P12 N,N
INF,-P12 U,U 0.,-0. 0.,0. U,U INF,P12 N,N
INF,-P12 U,U U,U U,U U,U INF,P12 N,N
INF,-P14 INF,-0. INF,-0. INF,0. INF,0. INF,P14 INF,N
INF,N N,N N,-0. N,0. N,N INF,N N,N
''')
_atanh = _table('''
-0.,-P12 -0.,-P12 -0.,-P12 -0.,P12 -0.,P12 -0.,P12 -0.,N
-0.,-P12 U,U U,U U,U U,U -0.,P12 N,N
-0.,-P12 U,U -0.,-0. -0.,0. U,U -0.,P12 -0.,N
0.,-P12 U,U 0.,-0. 0.,0. U,U 0.,P12 0.,N
0.,-P12 U,U U,U U,U U,U 0.,P12 N,N
0.,-P12 0.,-P12 0.,-P12 0.,P12 0.,P12 0.,P12 0.,N
0.,-P12 N,N N,N N,N N,N 0.,P12 N,N
''')
_cosh = _table('''
INF,N U,U INF,0. INF,-0. U,U INF,N INF,N
N,N U,U U,U U,U U,U N,N N,N
N,0. U,U 1.,0. 1.,-0. U,U N,0. N,0.
N,0. U,U 1.,-0. 1.,0. U,U N,0. N,0.
N,N U,U U,U U,U U,U N,N N,N
INF,N U,U INF,-0. INF,0. U,U INF,N INF,N
N,N N,N N,0. N,0. N,N N,N N,N
''')
_exp = _table('''
0.,0. U,U 0.,-0. 0.,0. U,U 0.,0. 0.,0.
N,N U,U U,U U,U U,U N,N N,N
N,N U,U 1.,-0. 1.,0. U,U N,N N,N
N,N U,U 1.,-0. 1.,0. U,U N,N N,N
N,N U,U U,U U,U U,U N,N N,N
INF,N U,U INF,-0. INF,0. U,U INF,N INF,N
N,N N,N N,-0. N,0. N,N N,N N,N
''')
_log = _table('''
INF,-P34 INF,-P INF,-P INF,P INF,P INF,P34 INF,N
INF,-P12 U,U U,U U,U U,U INF,P12 N,N
INF,-P12 U,U -INF,-P -INF,P U,U INF,P12 N,N
INF,-P12 U,U -INF,-0. -INF,0. U,U INF,P12 N,N
INF,-P12 U,U U,U U,U U,U INF,P12 N,N
INF,-P14 INF,-0. INF,-0. INF,0. INF,0. INF,P14 INF,N
INF,N N,N N,N N,N N,N INF,N N,N
''')
_sinh = _table('''
INF,N U,U -INF,-0. -INF,0. U,U INF,N INF,N
N,N U,U U,U U,U U,U N,N N,N
0.,N U,U -0.,-0. -0.,0. U,U 0.,N 0.,N
0.,N U,U 0.,-0. 0.,0. U,U 0.,N 0.,N
N,N U,U U,U U,U U,U N,N N,N
INF,N U,U INF,-0. INF,0. U,U INF,N INF,N
N,N N,N N,-0. N,0. N,N N,N N,N
''')
_sqrt = _table('''
INF,-INF 0.,-INF 0.,-INF 0.,INF 0.,INF INF,INF N,INF
INF,-INF U,U U,U U,U U,U INF,INF N,N
INF,-INF U,U 0.,-0. 0.,0. U,U INF,INF N,N
INF,-INF U,U 0.,-0. 0.,0. U,U INF,INF N,N
INF,-INF U,U U,U U,U U,U INF,INF N,N
INF,-INF INF,-0. INF,-0. INF,0. INF,0. INF,INF INF,N
INF,-INF N,N N,N N,N N,N INF,INF N,N
''')
_tanh = _table('''
-1.,0. U,U -1.,-0. -1.,0. U,U -1.,0. -1.,0.
N,N U,U U,U U,U U,U N,N N,N
N,N U,U -0.,-0. -0.,0. U,U N,N N,N
N,N U,U 0.,-0. 0.,0. U,U N,N N,N
N,N U,U U,U U,U U,U N,N N,N
1.,0. U,U 1.,-0. 1.,0. U,U 1.,0. 1.,0.
N,N N,N N,-0. N,0. N,N N,N N,N
''')
_rect = _table('''
INF,N U,U -INF,0. -INF,-0. U,U INF,N INF,N
N,N U,U U,U U,U U,U N,N N,N
0.,0. U,U -0.,0. -0.,-0. U,U 0.,0. 0.,0.
0.,0. U,U 0.,-0. 0.,0. U,U 0.,0. 0.,0.
N,N U,U U,U U,U U,U N,N N,N
INF,N U,U INF,-0. INF,0. U,U INF,N INF,N
N,N N,N N,0. N,0. N,N N,N N,N
''')


def _kind(d):
    if _m.isfinite(d):
        if d:
            return 4 if d > 0 else 1
        return 3 if _copysign(1.0, d) == 1.0 else 2
    if d != d:
        return 6
    return 5 if d > 0 else 0


def _special(z, table):
    if _m.isfinite(z.real) and _m.isfinite(z.imag):
        return None
    return table[_kind(z.real)][_kind(z.imag)]


def _z(z):
    if isinstance(z, complex):
        return z
    if isinstance(z, str):
        raise TypeError('must be real number, not str')
    if isinstance(z, (int, float)):
        return complex(float(z), 0.0)
    f = getattr(type(z), '__complex__', None)
    if f is not None or hasattr(type(z), '__float__') or hasattr(type(z), '__index__'):
        return complex(z)
    raise TypeError('must be real number, not ' + type(z).__name__)


def _over(f, x):
    try:
        return f(x)
    except OverflowError:
        return -inf if f is _m.sinh and x < 0.0 else inf


def _half_log(z):
    return _m.log(_hypot(z.real / 2.0, z.imag / 2.0)) + _LN2 * 2.0


def _big(z):
    return abs(z.real) > _LARGE or abs(z.imag) > _LARGE


def _checked(re, im):
    if _m.isinf(re) or _m.isinf(im):
        raise OverflowError('math range error')
    return complex(re, im)


def acos(z, /):
    """Return the arc cosine of z."""
    z = _z(z)
    r = _special(z, _acos)
    if r is not None:
        return r
    if _big(z):
        h = _half_log(z)
        return complex(_m.atan2(abs(z.imag), z.real),
                       -_copysign(h, z.imag) if z.real < 0.0 else _copysign(h, -z.imag))
    a = sqrt(complex(1.0 - z.real, -z.imag))
    b = sqrt(complex(1.0 + z.real, z.imag))
    return complex(2.0 * _m.atan2(a.real, b.real), _m.asinh(b.real * a.imag - b.imag * a.real))


def acosh(z, /):
    """Return the inverse hyperbolic cosine of z."""
    z = _z(z)
    r = _special(z, _acosh)
    if r is not None:
        return r
    if _big(z):
        return complex(_half_log(z), _m.atan2(z.imag, z.real))
    a = sqrt(complex(z.real - 1.0, z.imag))
    b = sqrt(complex(z.real + 1.0, z.imag))
    return complex(_m.asinh(a.real * b.real + a.imag * b.imag), 2.0 * _m.atan2(a.imag, b.real))


def asin(z, /):
    """Return the arc sine of z."""
    z = _z(z)
    s = asinh(complex(-z.imag, z.real))
    return complex(s.imag, -s.real)


def asinh(z, /):
    """Return the inverse hyperbolic sine of z."""
    z = _z(z)
    r = _special(z, _asinh)
    if r is not None:
        return r
    if _big(z):
        h = _half_log(z)
        return complex(_copysign(h, z.real) if z.imag >= 0.0 else -_copysign(h, -z.real), _m.atan2(z.imag, abs(z.real)))
    a = sqrt(complex(1.0 + z.imag, -z.real))
    b = sqrt(complex(1.0 - z.imag, z.real))
    return complex(_m.asinh(a.real * b.imag - b.real * a.imag), _m.atan2(z.imag, a.real * b.real - a.imag * b.imag))


def atan(z, /):
    """Return the arc tangent of z."""
    z = _z(z)
    s = atanh(complex(-z.imag, z.real))
    return complex(s.imag, -s.real)


def atanh(z, /):
    """Return the inverse hyperbolic tangent of z."""
    z = _z(z)
    r = _special(z, _atanh)
    if r is not None:
        return r
    x, y = z.real, z.imag
    if x < 0.0:
        r = atanh(complex(-x, -y))
        return complex(-r.real, -r.imag)
    ay = abs(y)
    if x > _SQRT_LARGE or ay > _SQRT_LARGE:
        h = _hypot(x / 2.0, y / 2.0)
        return complex(x / 4.0 / h / h, -_copysign(pi / 2.0, -y))
    if x == 1.0 and ay < _m.sqrt(_TINY):
        if ay == 0.0:
            raise ValueError('math domain error')
        return complex(-_m.log(_m.sqrt(ay) / _m.sqrt(_hypot(ay, 2.0))), _copysign(_m.atan2(2.0, -ay) / 2, y))
    return complex(_m.log1p(4.0 * x / ((1 - x) * (1 - x) + ay * ay)) / 4.0,
                   -_m.atan2(-2.0 * y, (1 - x) * (1 + x) - ay * ay) / 2.0)


def cos(z, /):
    """Return the cosine of z."""
    z = _z(z)
    return cosh(complex(-z.imag, z.real))


def _hyperbolic(z, table, f, g, sign):
    x, y = z.real, z.imag
    if not _m.isfinite(x) or not _m.isfinite(y):
        if _m.isinf(x) and _m.isfinite(y) and y != 0.0:
            a, b = _copysign(inf, _m.cos(y)), _copysign(inf, _m.sin(y))
            return complex(a, b) if x > 0 else complex(a, -b) if sign else complex(-a, b)
        if _m.isinf(y) and not x != x:
            raise ValueError('math domain error')
        return table[_kind(x)][_kind(y)]
    if abs(x) > _LOG_LARGE:
        x -= _copysign(1.0, x)
        return _checked(_m.cos(y) * _over(f, x) * e, _m.sin(y) * _over(g, x) * e)
    return _checked(_m.cos(y) * f(x), _m.sin(y) * g(x))


def cosh(z, /):
    """Return the hyperbolic cosine of z."""
    return _hyperbolic(_z(z), _cosh, _m.cosh, _m.sinh, True)


def sinh(z, /):
    """Return the hyperbolic sine of z."""
    return _hyperbolic(_z(z), _sinh, _m.sinh, _m.cosh, False)


def exp(z, /):
    """Return the exponential value e**z."""
    z = _z(z)
    x, y = z.real, z.imag
    if not _m.isfinite(x) or not _m.isfinite(y):
        if _m.isinf(x) and _m.isfinite(y) and y != 0.0:
            v = inf if x > 0 else 0.0
            return complex(_copysign(v, _m.cos(y)), _copysign(v, _m.sin(y)))
        if _m.isinf(y) and (_m.isfinite(x) or x == inf):
            raise ValueError('math domain error')
        return _exp[_kind(x)][_kind(y)]
    if x > _LOG_LARGE:
        v = _over(_m.exp, x - 1.0)
        return _checked(v * _m.cos(y) * e, v * _m.sin(y) * e)
    v = _m.exp(x)
    return _checked(v * _m.cos(y), v * _m.sin(y))


def _ln(z):
    r = _special(z, _log)
    if r is not None:
        return r, False
    ax, ay = abs(z.real), abs(z.imag)
    bad = False
    if ax > _LARGE or ay > _LARGE:
        re = _m.log(_hypot(ax / 2.0, ay / 2.0)) + _LN2
    elif ax < _TINY and ay < _TINY:
        if ax > 0.0 or ay > 0.0:
            re = _m.log(_hypot(_m.ldexp(ax, 53), _m.ldexp(ay, 53))) - 53 * _LN2
        else:
            re = -inf
            bad = True
    else:
        h = _hypot(ax, ay)
        if 0.71 <= h <= 1.73:
            am, an = (ax, ay) if ax > ay else (ay, ax)
            re = _m.log1p((am - 1) * (am + 1) + an * an) / 2.0
        else:
            re = _m.log(h)
    return complex(re, _m.atan2(z.imag, z.real)), bad


def log(z, base=None, /):
    """log(z[, base]) -> the logarithm of z to the given base."""
    r, bad = _ln(_z(z))
    if base is not None:
        b, bad = _ln(_z(base))
        if not b:
            raise ValueError('math domain error')
        r = r / b
    if bad:
        raise ValueError('math domain error')
    return r


def log10(z, /):
    """Return the base-10 logarithm of z."""
    r, bad = _ln(_z(z))
    if bad:
        raise ValueError('math domain error')
    return complex(r.real / _LN10, r.imag / _LN10)


def sin(z, /):
    """Return the sine of z."""
    z = _z(z)
    s = sinh(complex(-z.imag, z.real))
    return complex(s.imag, -s.real)


def sqrt(z, /):
    """Return the square root of z."""
    z = _z(z)
    r = _special(z, _sqrt)
    if r is not None:
        return r
    if z.real == 0.0 and z.imag == 0.0:
        return complex(0.0, z.imag)
    ax, ay = abs(z.real), abs(z.imag)
    if ax < _TINY and ay < _TINY:
        ax = _m.ldexp(ax, 53)
        s = _m.ldexp(_m.sqrt(ax + _hypot(ax, _m.ldexp(ay, 53))), -27)
    else:
        ax /= 8.0
        s = 2.0 * _m.sqrt(ax + _hypot(ax, ay / 8.0))
    d = ay / (2.0 * s)
    return complex(s, _copysign(d, z.imag)) if z.real >= 0.0 else complex(d, _copysign(s, z.imag))


def tan(z, /):
    """Return the tangent of z."""
    z = _z(z)
    s = tanh(complex(-z.imag, z.real))
    return complex(s.imag, -s.real)


def tanh(z, /):
    """Return the hyperbolic tangent of z."""
    z = _z(z)
    x, y = z.real, z.imag
    if not _m.isfinite(x) or not _m.isfinite(y):
        if _m.isinf(x) and _m.isfinite(y) and y != 0.0:
            return complex(1.0 if x > 0 else -1.0, _copysign(0.0, 2.0 * _m.sin(y) * _m.cos(y)))
        if _m.isinf(y) and _m.isfinite(x):
            raise ValueError('math domain error')
        return _tanh[_kind(x)][_kind(y)]
    if abs(x) > _LOG_LARGE:
        return complex(_copysign(1.0, x), 4.0 * _m.sin(y) * _m.cos(y) * _m.exp(-2.0 * abs(x)))
    tx = _m.tanh(x)
    ty = _m.tan(y)
    cx = 1.0 / _m.cosh(x)
    txty = tx * ty
    below = 1.0 + txty * txty
    return complex(tx * (1.0 + ty * ty) / below, ((ty / below) * cx) * cx)


def phase(z, /):
    """Return argument, also known as the phase angle, of a complex."""
    z = _z(z)
    return _m.atan2(z.imag, z.real)


def polar(z, /):
    """Convert a complex from rectangular coordinates to polar coordinates."""
    z = _z(z)
    try:
        r = abs(z)
    except OverflowError:
        raise OverflowError('math range error') from None
    return r, phase(z)


def rect(r, phi, /):
    """Convert from polar coordinates to rectangular coordinates."""
    r, phi = _m.fabs(r) * _copysign(1.0, r), _m.fabs(phi) * _copysign(1.0, phi)
    if not _m.isfinite(r) or not _m.isfinite(phi):
        if _m.isinf(r) and _m.isfinite(phi) and phi != 0.0:
            a, b = _copysign(inf, _m.cos(phi)), _copysign(inf, _m.sin(phi))
            return complex(a, b) if r > 0 else complex(-a, -b)
        if r != 0.0 and r == r and _m.isinf(phi):
            raise ValueError('math domain error')
        return _rect[_kind(r)][_kind(phi)]
    if phi == 0.0:
        return complex(r, r * phi)
    return complex(r * _m.cos(phi), r * _m.sin(phi))


def isfinite(z, /):
    """Return True if both the real and imaginary parts of z are finite, else False."""
    z = _z(z)
    return _m.isfinite(z.real) and _m.isfinite(z.imag)


def isnan(z, /):
    """Checks if the real or imaginary part of z not a number (NaN)."""
    z = _z(z)
    return _m.isnan(z.real) or _m.isnan(z.imag)


def isinf(z, /):
    """Checks if the real or imaginary part of z is infinite."""
    z = _z(z)
    return _m.isinf(z.real) or _m.isinf(z.imag)


def isclose(a, b, *, rel_tol=1e-09, abs_tol=0.0):
    """Determine whether two complex numbers are close in value."""
    a, b = _z(a), _z(b)
    if rel_tol < 0.0 or abs_tol < 0.0:
        raise ValueError('tolerances must be non-negative')
    if a == b:
        return True
    if isinf(a) or isinf(b):
        return False
    diff = abs(a - b)
    return diff <= rel_tol * abs(b) or diff <= rel_tol * abs(a) or diff <= abs_tol


del _table


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
