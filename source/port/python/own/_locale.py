# The module _locale: programs run in the locale C.

LC_CTYPE, LC_NUMERIC, LC_TIME, LC_COLLATE, LC_MONETARY, LC_MESSAGES, LC_ALL = 0, 1, 2, 3, 4, 5, 6
CHAR_MAX = 127
CODESET, RADIXCHAR, THOUSEP = 14, 65536, 65537
D_T_FMT, D_FMT, T_FMT, T_FMT_AMPM, AM_STR, PM_STR = 131112, 131113, 131114, 131115, 131110, 131111
(DAY_1, DAY_2, DAY_3, DAY_4, DAY_5, DAY_6, DAY_7) = range(131079, 131086)
(ABDAY_1, ABDAY_2, ABDAY_3, ABDAY_4, ABDAY_5, ABDAY_6, ABDAY_7) = range(131072, 131079)
Error = type('Error', (Exception,), {'__module__': 'locale'})


def setlocale(category, locale=None, /):
    """Activates/queries locale processing."""
    if locale in (None, '', 'C', 'POSIX'):
        return 'C'
    raise Error('unsupported locale setting')


def localeconv():
    """Returns numeric and monetary locale-specific parameters."""
    r = dict.fromkeys(('int_curr_symbol', 'currency_symbol', 'mon_decimal_point', 'mon_thousands_sep', 'positive_sign',
                       'negative_sign'), '')
    r.update(dict.fromkeys(('int_frac_digits', 'frac_digits', 'p_cs_precedes', 'p_sep_by_space', 'n_cs_precedes',
                            'n_sep_by_space', 'p_sign_posn', 'n_sign_posn'), CHAR_MAX))
    r.update(mon_grouping=[], decimal_point='.', thousands_sep='', grouping=[])
    return r


def getencoding():
    """Get the current locale encoding."""
    return 'utf-8'


def nl_langinfo(key, /):
    """Return the value for the locale information associated with key."""
    days = ('Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday')
    if ABDAY_1 <= key <= ABDAY_7:
        return days[key - ABDAY_1][:3]
    if DAY_1 <= key <= DAY_7:
        return days[key - DAY_1]
    return {CODESET: 'UTF-8', RADIXCHAR: '.', D_T_FMT: '%a %b %e %H:%M:%S %Y', D_FMT: '%m/%d/%y', T_FMT: '%H:%M:%S',
            T_FMT_AMPM: '%I:%M:%S %p', AM_STR: 'AM', PM_STR: 'PM'}.get(key, '')


def strcoll(a, b, /):
    return (a > b) - (a < b)


def strxfrm(s, /):
    return s


def gettext(msg, /):
    return msg


def dgettext(domain, msg, /):
    return msg


def dcgettext(domain, msg, category, /):
    return msg


def textdomain(domain, /):
    return domain or 'messages'


def bindtextdomain(domain, dir, /):
    return dir


def bind_textdomain_codeset(domain, codeset, /):
    return codeset


from _loup import native as _mark_native
_mark_native(globals())
del _mark_native
