#!/usr/bin/env python3
"""
Differential corpus for the date/time types date, time, timetz, timestamp, timestamptz and interval (roadmap
E09.7) against a reference PostgreSQL 19.0 server. Stdlib only.

    python3 -I tests/harness/tools/diff_datetime.py --port 55120 --emit tests/unit/adt [--quiet]

The server must trust the connecting user and should be a --no-locale -E UTF8 cluster (as the regression
database). Every case calls one internal function, named by pg_proc.prosrc, on arguments of given SQL types,
under one settings triple (DateStyle, IntervalStyle, TimeZone). Arguments are written as SQL literals, parsed by
the reference under the case's settings, and recorded as their binary values (the types' send functions), so a
case tests the function alone. The result is recorded the same way (by-value words, interval and timetz fields,
float8 bit patterns, output texts), or the error's SQLSTATE, upstream file/line/routine, message, detail, hint.

Output (--emit DIR): DIR/data/datetime_<area>.txt (interpreted subset: tests/unit/adt/generated_datetime_<area>_test.lpscr
reads it) and DIR/data/datetime_heavy_<area>.txt (the rest: only the native runner tools/datetime/check reads it),
plus the runners themselves. Data format (UTF-8, tab-separated, \\t \\n \\\\ escapes in text):

    #settings <idx>\\t<DateStyle>\\t<IntervalStyle>\\t<TimeZone>
    <idx>\\t<prosrc>\\t<resultkind>\\t<arg>...\\t=\\t<expected>

    arg       N | w:<int> (date int32; time, timestamp, timestamptz int64; int4/int8/oid; bool 0/1; float8 bits)
                | iv:<time>,<day>,<month> | tz:<time>,<zone> | s:<text> | ta:<elem>,<elem>... (cstring[])
    kind      w | b | f | iv | tz | s | set:<kind>   (set: a set-returning function; the values joined by ',')
    expected  ok|<value> | null | err|<sqlstate>|<file>|<line>|<routine>|<message>|<detail>|<hint>

The areas "extract" (extract(), numeric results), "tochar" (to_char of timestamp, timestamptz and interval) and
"numfmt" (to_char of numeric, int4, int8, float4, float8, and to_number) are formatting.c's to-char half and
extract (E09.9); `--areas extract,tochar,numfmt` regenerates them. Numeric arguments are written as their text
(nm:<text>) and numeric results as numeric_out's text. The area "network" (`--areas network`) is not date/time
at all: the inet, cidr, macaddr and macaddr8 functions (E09.13), arguments written as their input text
(inet:<text>, cidr:..., macaddr:..., macaddr8:...) and results as text(inet) / the mac types' output.

Cases whose result depends on the current time are left out ('now', 'today', ..., time zone inputs of time
with time zone that need today's date), and so are functions returning numeric (extract(); numeric is a later
merge), to_char (E09.9), the binary send/recv functions, random(), aggregates' support functions, range
constructors and the pg_stat_* accessors. to_timestamp(text, text) and to_date(text, text) (formatting.c's from-char
half, E09.16) are the area "fromchar": every call of the regression tests, the jsonpath .datetime() templates of
jsonb_jsonpath.sql, and edge cases. `--areas fromchar` regenerates only that area's files, leaving the others.
"""
import argparse
import getpass
import os
import re
import struct
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
from diff_types import Conn  # noqa: E402

REGRESS_SQL = os.path.join(ROOT, "tests", "upstream", "src", "test", "regress", "sql")
REGRESS_FILES = ["date", "time", "timetz", "timestamp", "timestamptz", "interval", "horology"]

# ---------------------------------------------------------------- settings

REG = ("Postgres, MDY", "postgres", "America/Los_Angeles")      # pg_regress (PGDATESTYLE, PGTZ)
SETTINGS_NAMED = {
    "reg": REG,
    "iso_utc": ("ISO, MDY", "postgres", "UTC"),
    "iso_ymd_la": ("ISO, YMD", "postgres", "America/Los_Angeles"),
    "sql_dmy_la": ("SQL, DMY", "postgres", "America/Los_Angeles"),
    "german_moscow": ("German, DMY", "postgres", "Europe/Moscow"),
    "pg_dmy_lh": ("Postgres, DMY", "postgres", "Australia/Lord_Howe"),
    "iso_kath": ("ISO, MDY", "postgres", "Asia/Kathmandu"),
    "iso_pst8pdt": ("ISO, MDY", "postgres", "PST8PDT"),
    "iso_posix": ("ISO, MDY", "postgres", "EST5EDT,M3.2.0,M11.1.0"),
    "iso_off": ("ISO, MDY", "postgres", "-08:00"),
    "iso_utc3": ("ISO, MDY", "postgres", "UTC+3"),
    "iso_ivoff": ("ISO, MDY", "postgres", "INTERVAL '-08:00' HOUR TO MINUTE"),
    "iso_lh": ("ISO, MDY", "postgres", "Australia/Lord_Howe"),
    "iso_moscow": ("ISO, MDY", "postgres", "Europe/Moscow"),
    "iso_la": ("ISO, MDY", "postgres", "America/Los_Angeles"),
}
DATESTYLES = [s + ", " + o for s in ("ISO", "SQL", "Postgres", "German") for o in ("MDY", "DMY", "YMD")]
INTERVALSTYLES = ["postgres", "postgres_verbose", "sql_standard", "iso_8601"]
OUT_ZONES = ["UTC", "America/Los_Angeles", "Europe/Moscow", "Australia/Lord_Howe", "Asia/Kathmandu",
             "EST5EDT,M3.2.0,M11.1.0", "-08:00", "UTC+3", "PST8PDT"]
# Zones without DST now: inputs of time with time zone that take the session zone's current offset.
FIXED_ZONE_SETTINGS = ["iso_utc", "iso_kath", "iso_off", "iso_utc3", "iso_ivoff"]

# ---------------------------------------------------------------- SQL types

TYPES = {
    # sql type: (send function, kind of encoding)
    "date": ("date_send", "w4"),
    "time": ("time_send", "w8"),
    "timetz": ("timetz_send", "tz"),
    "timestamp": ("timestamp_send", "w8"),
    "timestamptz": ("timestamptz_send", "w8"),
    "interval": ("interval_send", "iv"),
    "float8": ("float8send", "f"),
    "int4": (None, "int"),
    "int8": (None, "int"),
    "oid": (None, "int"),
    "bool": (None, "bool"),
    "text": (None, "s"),
    "cstring": (None, "s"),
    "_cstring": (None, "ta"),
    "float4": ("float4send", "f4"),
    "numeric": (None, "nm"),
    "inet": (None, "net"),
    "cidr": (None, "net"),
    "macaddr": (None, "net"),
    "macaddr8": (None, "net"),
}
RESULT_KIND = {"date": "w", "time": "w", "timestamp": "w", "timestamptz": "w", "timetz": "tz", "interval": "iv",
               "float8": "f", "int4": "w", "int8": "w", "bool": "b", "text": "s", "cstring": "s", "numeric": "n",
               "inet": "ns", "cidr": "ns", "macaddr": "m6", "macaddr8": "m8"}
CANON = {"timestamp without time zone": "timestamp", "timestamp with time zone": "timestamptz",
         "time without time zone": "time", "time with time zone": "timetz", "integer": "int4", "bigint": "int8",
         "boolean": "bool", "double precision": "float8", "real": "float4", "cstring[]": "_cstring"}


def canon(t):
    return CANON.get(t, t)


def sql_literal(s):
    return "'" + s.replace("'", "''") + "'"


def arg_expr(typ, lit):
    if lit is None:
        return "NULL::" + typ
    if typ == "_cstring":
        return sql_literal("{" + ",".join(lit) + "}") + "::cstring[]"
    if typ == "bool":
        return "true" if lit else "false"
    return sql_literal(str(lit)) + "::" + typ


def hex_int(h, signed=True):
    b = bytes.fromhex(h)
    return int.from_bytes(b, "big", signed=signed)


def decode_send(kind, h):
    b = bytes.fromhex(h)
    if kind in ("w4", "w8", "f"):
        return str(int.from_bytes(b, "big", signed=True))
    if kind == "f4":
        return str(int.from_bytes(b, "big", signed=False))
    if kind == "tz":
        return "{},{}".format(int.from_bytes(b[:8], "big", signed=True), int.from_bytes(b[8:12], "big", signed=True))
    if kind == "iv":
        return "{},{},{}".format(int.from_bytes(b[:8], "big", signed=True), int.from_bytes(b[8:12], "big", signed=True),
                                 int.from_bytes(b[12:16], "big", signed=True))
    raise ValueError(kind)


ARG_PREFIX = {"w4": "w:", "w8": "w:", "f": "w:", "f4": "w:", "tz": "tz:", "iv": "iv:"}


# ---------------------------------------------------------------- reference session


class SafeConn:
    """diff_types.Conn whose query() returns ("ok", None) for a command without rows."""

    def __init__(self, conn):
        self.inner = conn

    def query(self, sql):
        r = self.inner.query(sql)
        return ("ok", None) if r is None else r


class Ref:
    def __init__(self, conn):
        self.conn = SafeConn(conn)
        self.current = None
        self.settings = []          # list of (DateStyle, IntervalStyle, TimeZone) as SHOW reports them
        self.index = {}
        self.argcache = {}
        self.procs = self.load_procs()
        self.typmods = {}
        self.conn.query("SET client_min_messages = warning")

    def load_procs(self):
        q = ("SELECT string_agg(prosrc || '|' || proname || '|' || array_to_string(proargtypes::regtype[]::text[], ',')"
             " || '|' || prorettype::regtype::text || '|' || proretset::text || '|' || proisstrict::text, E'\\n')"
             " FROM pg_proc WHERE prolang = 12 AND prokind = 'f'")
        status, value = self.conn.query(q)
        assert status == "ok", value
        procs = {}
        for row in value.split("\n"):
            prosrc, proname, args, ret, retset, strict = row.split("|")
            types = tuple(canon(t) for t in args.split(",")) if args else ()
            procs.setdefault((prosrc, types), (proname, canon(ret), retset == "true", strict == "true"))
        return procs

    def use(self, s):
        """Switch to settings triple s (as written); returns its index in the emitted settings list."""
        if self.current != s:
            ds, ist, tz = s
            for sql in ("SET DateStyle = " + sql_literal(ds), "SET IntervalStyle = " + sql_literal(ist),
                        ("SET TIME ZONE " + tz) if tz.upper().startswith("INTERVAL") else
                        "SET TimeZone = " + sql_literal(tz)):
                status, v = self.conn.query(sql)
                assert status == "ok", (sql, v)
            self.current = s
        key = s
        if key not in self.index:
            shown = tuple(self.conn.query("SHOW " + g)[1] for g in ("DateStyle", "IntervalStyle", "TimeZone"))
            self.index[key] = len(self.settings)
            self.settings.append(shown)
        return self.index[key]

    def typmod(self, typetext):
        if typetext not in self.typmods:
            status, v = self.conn.query("SELECT to_regtypemod({})".format(sql_literal(typetext)))
            assert status == "ok", (typetext, v)
            self.typmods[typetext] = int(v)
        return self.typmods[typetext]

    def encode_arg(self, typ, lit):
        """The data-file encoding of literal `lit` of SQL type `typ` under the current settings, or None if the
        literal does not parse."""
        if lit is None:
            return "N"
        send, kind = TYPES[typ]
        if kind == "int":
            if typ == "int4" and not -2**31 <= int(lit) < 2**31:
                return None  # int4in would reject the literal: there is no such call
            return "w:" + str(int(lit))
        if kind == "bool":
            return "w:" + ("1" if lit else "0")
        if kind == "s":
            return "s:" + esc(lit)
        if kind == "ta":
            return "ta:" + ",".join(lit)
        if kind == "net":
            return typ + ":" + esc(lit)
        if kind == "nm":
            status, v = self.conn.query("SELECT {}::numeric::text".format(sql_literal(str(lit))))
            return "nm:" + esc(v) if status == "ok" else None
        key = (self.current, typ, lit)
        if key not in self.argcache:
            status, v = self.conn.query("SELECT encode(pg_catalog.{}({}), 'hex')".format(send, arg_expr(typ, lit)))
            self.argcache[key] = ARG_PREFIX[kind] + decode_send(kind, v) if status == "ok" else None
        return self.argcache[key]

    def proc(self, prosrc, argtypes):
        p = self.procs.get((prosrc, tuple(argtypes)))
        if p is None:
            raise SystemExit("diff_datetime.py: no internal function {}({})".format(prosrc, ", ".join(argtypes)))
        return p

    def run(self, settings, prosrc, argtypes, lits):
        """One case: returns (line fields) or None when an argument literal does not parse."""
        idx = self.use(settings)
        proname, ret, retset, strict = self.proc(prosrc, argtypes)
        encs = []
        for t, l in zip(argtypes, lits):
            e = self.encode_arg(t, l)
            if e is None:
                return None
            encs.append(e)
        call = 'pg_catalog."{}"({})'.format(proname, ", ".join(arg_expr(t, l) for t, l in zip(argtypes, lits)))
        if retset:
            send, kind = TYPES[ret]
            sql = ("SELECT coalesce(string_agg(encode(pg_catalog.{}(g), 'hex'), ',' ORDER BY o), '') "
                   "FROM {} WITH ORDINALITY AS t(g, o)".format(send, call))
            rkind = "set:" + RESULT_KIND[ret]
        else:
            rkind = RESULT_KIND[ret]
            send = TYPES.get(ret, (None, None))[0]
            if send:
                sql = "SELECT encode(pg_catalog.{}({}), 'hex')".format(send, call)
            else:
                sql = "SELECT ({})::text".format(call)
        status, v = self.conn.query(sql)
        if status == "err":
            exp = "err|{}|{}|{}|{}|{}|{}|{}".format(v.get("C", ""), v.get("F", ""), v.get("L", ""), v.get("R", ""),
                                                    v.get("M", ""), v.get("D", ""), v.get("H", ""))
        elif v is None:
            exp = "null"
        elif retset:
            send, kind = TYPES[ret]
            exp = "ok|" + ",".join(decode_send(kind, h) for h in v.split(",") if h)
        elif send:
            exp = "ok|" + decode_send(TYPES[ret][1], v)
        elif rkind == "b":
            exp = "ok|" + ("t" if v == "true" else "f")
        else:
            exp = "ok|" + v
        return [str(idx), prosrc, rkind] + encs + ["=", esc(exp)]


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")


# ---------------------------------------------------------------- harvesting the regression tests

TYPE_RE = (r"(timestamp\s*(?:\(\s*\d\s*\))?\s+with(?:out)?\s+time\s+zone|timestamptz(?:\s*\(\s*\d\s*\))?|"
           r"timestamp(?:\s*\(\s*\d\s*\))?|time\s*(?:\(\s*\d\s*\))?\s+with(?:out)?\s+time\s+zone|"
           r"timetz(?:\s*\(\s*\d\s*\))?|time(?:\s*\(\s*\d\s*\))?|date|interval(?:\s*\(\s*\d\s*\))?)")
FIELDS_RE = (r"(\s+(?:year|month|day|hour|minute|second)(?:\s*\(\s*\d\s*\))?"
             r"(?:\s+to\s+(?:month|hour|minute|second)(?:\s*\(\s*\d\s*\))?)?)?")
LIT_RE = r"'((?:[^']|'')*)'"
PAT_PREFIX = re.compile(r"(?<![\w.'])" + TYPE_RE + r"\s*" + LIT_RE + FIELDS_RE, re.I)
PAT_CAST = re.compile(LIT_RE + r"\s*::\s*" + TYPE_RE + r"(?![\w])" + FIELDS_RE, re.I)
PAT_VALID = re.compile(r"pg_input_(?:is_valid|error_info)\s*\(\s*" + LIT_RE + r"\s*,\s*" + LIT_RE, re.I)
TABLE_TYPES = {"date_tbl": "date", "time_tbl": "time(2)", "timetz_tbl": "time(2) with time zone",
               "timestamp_tbl": "timestamp(2) without time zone", "timestamptz_tbl": "timestamp(2) with time zone",
               "interval_tbl": "interval", "interval_muldiv_tbl": "interval", "infinite_interval_tbl": "interval",
               "temp_timestamp": "timestamp with time zone", "timestamptz_tst": "timestamp with time zone"}
NOW_WORDS = re.compile(r"\b(now|today|tomorrow|yesterday|current)\b", re.I)


def base_type(typetext):
    t = re.sub(r"\s+", " ", typetext.lower().strip())
    t = re.sub(r"\(\s*\d\s*\)", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    if t.startswith("interval"):
        return "interval"
    return canon(t) if t in CANON else t


def strip_comments(text):
    """The SQL text without -- comments (outside string literals)."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "'":
            j = i + 1
            while j < n:
                if text[j] == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        j += 2
                        continue
                    break
                j += 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("--", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def literal_spans(text):
    """(offsets of the opening quotes of the string literals, offsets inside a literal)."""
    starts = set()
    inside = set()
    for m in re.finditer(r"'(?:[^']|'')*'", text):
        starts.add(m.start())
        inside.update(range(m.start(), m.end()))
    return starts, inside


def harvest():
    """{(typetext, literal)} from the regression tests' SQL."""
    out = []
    seen = set()

    def add(typetext, lit, fields=""):
        typetext = re.sub(r"\s+", " ", (typetext + (fields or "")).strip()).lower()
        lit = lit.replace("''", "'")
        if NOW_WORDS.search(lit):
            return
        key = (typetext, lit)
        if key not in seen:
            seen.add(key)
            out.append(key)

    for name in REGRESS_FILES:
        text = open(os.path.join(REGRESS_SQL, name + ".sql"), encoding="utf-8").read()
        text = strip_comments(text)
        starts, inside = literal_spans(text)
        for m in PAT_PREFIX.finditer(text):
            if m.start(1) not in inside and m.start(2) - 1 in starts:
                add(m.group(1), m.group(2), m.group(3))
        for m in PAT_CAST.finditer(text):
            if m.start(1) - 1 in starts:
                add(m.group(2), m.group(1), m.group(3))
        for m in PAT_VALID.finditer(text):
            t = m.group(2).replace("''", "'")
            if re.fullmatch(TYPE_RE + FIELDS_RE, t, re.I):
                add(t, m.group(1))
        for m in re.finditer(r"INSERT\s+INTO\s+(\w+)\s*(?:\([^)]*\))?\s*VALUES\s*((?:[^;']|'(?:[^']|'')*')*);", text, re.I | re.S):
            typ = TABLE_TYPES.get(m.group(1).lower())
            if typ:
                for lm in re.finditer(LIT_RE, m.group(2)):
                    add(typ, lm.group(1))
    return out


INPUT_FN = {"date": "date_in", "time": "time_in", "timetz": "timetz_in", "timestamp": "timestamp_in",
            "timestamptz": "timestamptz_in", "interval": "interval_in"}
OUTPUT_FN = {"date": "date_out", "time": "time_out", "timetz": "timetz_out", "timestamp": "timestamp_out",
             "timestamptz": "timestamptz_out", "interval": "interval_out"}
DATE_WORD = re.compile(r"\d{3,}|\d+[-/.]\d+[-/.]\d+|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\b|\bj\d+", re.I)
FIXED_TOKENS = {"am", "pm", "allballs", "zulu", "utc", "gmt", "z", "pst", "pdt", "est", "edt", "cst", "cdt", "mst",
                "mdt", "t", "ut"}


def time_input_needs_today(lit):
    """A time with time zone input whose zone needs today's date: no date, and a zone name or a dynamic abbreviation."""
    if DATE_WORD.search(lit):
        return False
    if "/" in lit:
        return True
    for tok in re.findall(r"[A-Za-z]+", lit):
        if tok.lower() not in FIXED_TOKENS:
            return True
    return False


# ---------------------------------------------------------------- value grids

DATES = ["2000-01-01", "1999-12-31", "2000-02-29", "2001-02-28", "1900-02-28", "2100-03-01", "1970-01-01",
         "1957-04-09", "0001-01-01", "0001-12-31 BC", "4714-11-24 BC", "5874897-12-31", "infinity", "-infinity",
         "2020-03-08", "2038-01-19"]
TIMES = ["00:00", "00:00:00.000001", "12:34:56.789", "23:59:59.999999", "24:00:00", "01:00", "11:59:59.5"]
TIMETZS = ["00:00+00", "12:34:56.789-08", "23:59:59.999999+05:45", "24:00:00-15:59", "01:00+14", "12:00 PST",
           "00:00:00.5-00:30", "23:00-01"]
TSS = ["2000-01-01 00:00", "1999-12-31 23:59:59.999999", "2020-03-08 02:30", "2020-11-01 01:30",
       "2004-02-29 12:00:00.5", "1970-01-01", "4714-11-24 00:00 BC", "294276-12-31 23:59:59.999999",
       "0001-01-01 00:00 BC", "1900-02-28 23:00", "infinity", "-infinity", "2011-03-27 02:00", "2014-10-26 01:00",
       "2020-10-04 02:15", "2001-02-16 20:38:40.12"]
TSTZS = ["2000-01-01 00:00+00", "2020-03-08 10:30+00", "2020-11-01 08:30+00", "2020-11-01 09:30+00",
         "2011-03-26 22:30+00", "2014-10-25 22:30+00", "2020-10-03 15:45+00", "2004-02-29 12:00-08",
         "1970-01-01 00:00 UTC", "4714-11-24 00:00+00 BC", "294276-12-31 23:59:59.999999+00", "1900-01-01 00:00+00",
         "infinity", "-infinity", "2001-02-16 20:38:40.12 America/New_York", "1883-11-18 12:00 PST"]
INTERVALS = ["0", "1 day", "-1 day", "1 mon", "-1 mon", "1 year 2 mons 3 days 04:05:06.789", "00:00:00.000001",
             "-00:00:00.000001", "24:00", "-1 day +25:00", "30 days", "1 mon -30 days", "1.5 mons",
             "178000000 years", "-178000000 years", "2147483647 days", "-2147483648 days", "2147483647 mons",
             "2562047788 hours", "infinity", "-infinity", "1 week", "0.5 sec", "-2 years -11 mons"]
FLOATS = ["0", "1", "-1", "0.5", "2.5", "-0.25", "1e-7", "1e10", "3.5e15", "NaN", "Infinity", "-Infinity", "1e300"]
UNITS = ["microseconds", "milliseconds", "second", "minute", "hour", "day", "week", "month", "quarter", "year",
         "decade", "century", "millennium", "epoch", "julian", "dow", "doy", "isodow", "isoyear", "timezone",
         "timezone_hour", "timezone_minute", "bogus", "MONTH", "msec", "us", "y"]
ZONES = ["UTC", "America/Los_Angeles", "PST", "EST5EDT", "+05", "Asia/Kathmandu", "Australia/Lord_Howe",
         "Europe/Moscow", "bogus/zone", "MSK", "VET", "-03:30", "UTC+3", "GMT", "america/new_york",
         "<+0330>-3:30", "EST5EDT,M3.2.0,M11.1.0", "Z", "foobar"]
# timetz_zone takes a zone's offset at the current time: only zones whose offset has not changed since 2000.
TIMETZ_ZONES = ["UTC", "PST", "+05", "Asia/Kathmandu", "bogus/zone", "-03:30", "UTC+3", "GMT", "<+0330>-3:30", "Z",
                "foobar"]
ZONE_INTERVALS = ["0", "-08:00", "05:45", "1 day", "-15:59:59", "16:00", "1 mon", "00:00:00.5", "infinity"]
INT4S = [-2147483648, -1, 0, 1, 3, 6, 7, 12, 2147483647]
STRIDES = ["15 minutes", "1 day", "1 week", "7 days 1 hour", "0", "-1 hour", "1 mon", "00:00:00.000001",
           "infinity", "1 year"]


# ---------------------------------------------------------------- the corpus


def corpus(ref, areas):
    def case(area, settings, prosrc, argtypes, lits):
        r = ref.run(SETTINGS_NAMED[settings] if isinstance(settings, str) else settings, prosrc, argtypes, lits)
        if r is not None:
            areas.setdefault(area, []).append(r)

    harvested = harvest()

    # ---- input functions: the regression tests' literals and an edge corpus
    edge = edge_inputs()
    inputs = []
    for typetext, lit in harvested + edge:
        inputs.append((base_type(typetext), typetext, lit))
    for base, typetext, lit in inputs:
        if base not in INPUT_FN:
            continue
        typmod = ref.typmod(typetext)
        area = "in_" + base
        if base in ("timetz",) and time_input_needs_today(lit):
            settings_list = FIXED_ZONE_SETTINGS
        elif base == "interval":
            settings_list = [REG, ("ISO, MDY", "sql_standard", "UTC"), ("ISO, MDY", "iso_8601", "UTC"),
                             ("SQL, DMY", "postgres_verbose", "UTC")]
        else:
            settings_list = ["reg", "iso_utc", "iso_ymd_la", "sql_dmy_la", "german_moscow", "pg_dmy_lh", "iso_kath",
                             "iso_posix"]
        for s in settings_list:
            if base == "date":
                case(area, s, "date_in", ["cstring"], [lit])
            else:
                case(area, s, INPUT_FN[base], ["cstring", "oid", "int4"], [lit, 0, -1])
                if typmod != -1:
                    case(area, s, INPUT_FN[base], ["cstring", "oid", "int4"], [lit, 0, typmod])

    # ---- output functions under every DateStyle / IntervalStyle (values: the parsed inputs)
    outvals = {}
    for base, typetext, lit in inputs:
        if base in OUTPUT_FN and not (base == "timetz" and time_input_needs_today(lit)):
            outvals.setdefault(base, [])
            if lit not in outvals[base]:
                outvals[base].append(lit)
    for base, lits in outvals.items():
        for lit in lits:
            if base == "interval":
                for ist in INTERVALSTYLES:
                    for ds in ("ISO, MDY", "Postgres, MDY", "SQL, DMY"):
                        case("out_interval", (ds, ist, "UTC"), "interval_out", ["interval"], [lit])
            elif base in ("timestamptz",):
                for ds in DATESTYLES:
                    case("out_timestamptz", (ds, "postgres", "America/Los_Angeles"), "timestamptz_out",
                         ["timestamptz"], [lit])
                for z in OUT_ZONES:
                    case("out_timestamptz_zones", ("Postgres, MDY", "postgres", z), "timestamptz_out",
                         ["timestamptz"], [lit])
                    case("out_timestamptz_zones", ("ISO, MDY", "postgres", z), "timestamptz_out", ["timestamptz"],
                         [lit])
            elif base == "timetz":
                for ds in DATESTYLES:
                    case("out_time", (ds, "postgres", "UTC"), "timetz_out", ["timetz"], [lit])
            else:
                for ds in DATESTYLES:
                    case("out_" + ("time" if base == "time" else base), (ds, "postgres", "America/Los_Angeles"),
                         OUTPUT_FN[base], [base], [lit])

    # ---- typmod functions
    for fn in ("timestamptypmodin", "timestamptztypmodin", "timetypmodin", "timetztypmodin"):
        for arr in (["0"], ["3"], ["6"], ["7"], ["-1"], ["1", "2"], ["x"], []):
            case("typmod", "reg", fn, ["_cstring"], [arr])
    for arr in (["3"], ["6"], ["7"], ["-1"], ["32767"], ["4"], ["2"], ["1024"], ["6144"], ["7168"], ["1", "2"],
                ["2", "3"], ["3", "3", "3"], ["1024", "7"], ["8"], ["0"], ["65535"], []):
        case("typmod", "reg", "intervaltypmodin", ["_cstring"], [arr])
    for fn in ("timestamptypmodout", "timestamptztypmodout", "timetypmodout", "timetztypmodout"):
        for tm in (-1, 0, 3, 6):
            case("typmod", "reg", fn, ["int4"], [tm])
    for tm in (-1, 0, 3, 6, 65535, 458751, 268435459, 2147418112, 2147483647, 196608 + 65535, 65536 * 4 + 2,
               (1 << 26) | 65535, 1 << 16, (6 << 16) | 3):
        case("typmod", "reg", "intervaltypmodout", ["int4"], [tm])

    # ---- scale (typmod coercion) functions
    for p in (-1, 0, 1, 2, 3, 5, 6, 7):
        for v in TSS:
            case("scale", "reg", "timestamp_scale", ["timestamp", "int4"], [v, p])
        for v in TSTZS:
            case("scale", "reg", "timestamptz_scale", ["timestamptz", "int4"], [v, p])
        for v in TIMES:
            case("scale", "reg", "time_scale", ["time", "int4"], [v, p])
        for v in TIMETZS:
            case("scale", "reg", "timetz_scale", ["timetz", "int4"], [v, p])
    for v in INTERVALS + ["1 year 2 mons 3 days 04:05:06.789123", "-1 day -00:00:00.5555555"]:
        for tm in (-1, 0, 3, 6, 458751, 2147418112 | 2, (1 << 18) | 65535, (4 << 16) | 65535, (8 << 16) | 65535,
                   (1024 << 16) | 65535, (6144 << 16) | 2, (7168 << 16) | 65535, (2 << 16) | 65535,
                   (6 << 16) | 65535, (12 << 16) | 65535, (1032 << 16) | 65535, (3072 << 16) | 65535):
            case("scale", "reg", "interval_scale", ["interval", "int4"], [v, tm])

    # ---- comparisons (by value) and cross-type comparisons (depend on TimeZone)
    for a in DATES:
        for b in DATES:
            for fn in ("date_eq", "date_ne", "date_lt", "date_le", "date_gt", "date_ge", "date_cmp", "date_larger",
                       "date_smaller", "date_mi"):
                case("cmp", "reg", fn, ["date", "date"], [a, b])
    for a in TIMES:
        for b in TIMES:
            for fn in ("time_eq", "time_ne", "time_lt", "time_le", "time_gt", "time_ge", "time_cmp", "time_larger",
                       "time_smaller", "time_mi_time"):
                case("cmp", "reg", fn, ["time", "time"], [a, b])
    for a in TIMETZS:
        for b in TIMETZS:
            for fn in ("timetz_eq", "timetz_ne", "timetz_lt", "timetz_le", "timetz_gt", "timetz_ge", "timetz_cmp",
                       "timetz_larger", "timetz_smaller"):
                case("cmp", "reg", fn, ["timetz", "timetz"], [a, b])
    for typ, vals in (("timestamp", TSS), ("timestamptz", TSTZS)):
        for a in vals:
            for b in vals:
                for fn in ("timestamp_eq", "timestamp_ne", "timestamp_lt", "timestamp_le", "timestamp_gt",
                           "timestamp_ge", "timestamp_cmp", "timestamp_larger", "timestamp_smaller", "timestamp_mi"):
                    case("cmp_ts", "reg", fn, [typ, typ], [a, b])
    for a in INTERVALS:
        for b in INTERVALS:
            for fn in ("interval_eq", "interval_ne", "interval_lt", "interval_le", "interval_gt", "interval_ge",
                       "interval_cmp", "interval_larger", "interval_smaller", "interval_pl", "interval_mi"):
                case("cmp_interval", "reg", fn, ["interval", "interval"], [a, b])
    cross = [("date", "timestamp", "date_{}_timestamp", DATES, TSS), ("date", "timestamptz", "date_{}_timestamptz",
             DATES, TSTZS), ("timestamp", "date", "timestamp_{}_date", TSS, DATES),
             ("timestamptz", "date", "timestamptz_{}_date", TSTZS, DATES),
             ("timestamp", "timestamptz", "timestamp_{}_timestamptz", TSS, TSTZS),
             ("timestamptz", "timestamp", "timestamptz_{}_timestamp", TSTZS, TSS)]
    for s in ("reg", "iso_lh", "iso_kath"):
        for ta, tb, pat, va, vb in cross:
            for a in va[::2] if s != "reg" else va:
                for b in vb[::2] if s != "reg" else vb:
                    for op in ("eq", "ne", "lt", "le", "gt", "ge", "cmp"):
                        case("cmp_cross", s, pat.format(op), [ta, tb], [a, b])

    # ---- arithmetic
    for s in ("reg", "iso_lh", "iso_moscow", "iso_utc"):
        for v in TSTZS:
            for iv in INTERVALS:
                case("arith_tstz", s, "timestamptz_pl_interval", ["timestamptz", "interval"], [v, iv])
                case("arith_tstz", s, "timestamptz_mi_interval", ["timestamptz", "interval"], [v, iv])
    for v in TSTZS[::2]:
        for iv in INTERVALS[::2]:
            for z in ("UTC", "Australia/Lord_Howe", "America/Los_Angeles", "bogus"):
                case("arith_tstz", "reg", "timestamptz_pl_interval_at_zone", ["timestamptz", "interval", "text"],
                     [v, iv, z])
                case("arith_tstz", "reg", "timestamptz_mi_interval_at_zone", ["timestamptz", "interval", "text"],
                     [v, iv, z])
    for v in TSS:
        for iv in INTERVALS:
            case("arith", "reg", "timestamp_pl_interval", ["timestamp", "interval"], [v, iv])
            case("arith", "reg", "timestamp_mi_interval", ["timestamp", "interval"], [v, iv])
    for v in DATES:
        for iv in INTERVALS:
            case("arith", "reg", "date_pl_interval", ["date", "interval"], [v, iv])
            case("arith", "reg", "date_mi_interval", ["date", "interval"], [v, iv])
        for n in INT4S:
            case("arith", "reg", "date_pli", ["date", "int4"], [v, n])
            case("arith", "reg", "date_mii", ["date", "int4"], [v, n])
    for v in TIMES:
        for iv in INTERVALS:
            case("arith", "reg", "time_pl_interval", ["time", "interval"], [v, iv])
            case("arith", "reg", "time_mi_interval", ["time", "interval"], [v, iv])
    for v in TIMETZS:
        for iv in INTERVALS:
            case("arith", "reg", "timetz_pl_interval", ["timetz", "interval"], [v, iv])
            case("arith", "reg", "timetz_mi_interval", ["timetz", "interval"], [v, iv])
    for iv in INTERVALS:
        case("arith", "reg", "interval_um", ["interval"], [iv])
        case("arith", "reg", "interval_justify_days", ["interval"], [iv])
        case("arith", "reg", "interval_justify_hours", ["interval"], [iv])
        case("arith", "reg", "interval_justify_interval", ["interval"], [iv])
        case("arith", "reg", "interval_finite", ["interval"], [iv])
        case("arith", "reg", "interval_time", ["interval"], [iv])
        for f in FLOATS:
            case("arith_mul", "reg", "interval_mul", ["interval", "float8"], [iv, f])
            case("arith_mul", "reg", "interval_div", ["interval", "float8"], [iv, f])
            case("arith_mul", "reg", "mul_d_interval", ["float8", "interval"], [f, iv])
    for iv in ["1 day 2 hours 3 minutes 4.5 seconds", "-1 mon 29 days 23:59:59.999999", "35 days 47:00",
               "-35 days -47:00", "1 mon -1 day", "-1 mon 1 day", "1 year -13 mons", "29 days 24:00",
               "2147483647 mons 2147483647 days", "-2147483648 mons -2147483648 days", "2147483647 days 24:00",
               "-2147483648 days -24:00", "6 mons 5 days 4 hours 3 mins 2 seconds"]:
        for fn in ("interval_justify_days", "interval_justify_hours", "interval_justify_interval"):
            case("arith", "reg", fn, ["interval"], [iv])
    for s in ("reg", "iso_lh", "iso_moscow"):
        for a in TSTZS:
            for b in TSTZS:
                case("age", s, "timestamptz_age", ["timestamptz", "timestamptz"], [a, b])
    for a in TSS:
        for b in TSS:
            case("age", "reg", "timestamp_age", ["timestamp", "timestamp"], [a, b])

    # ---- conversions
    for s in ("reg", "iso_lh", "iso_kath", "iso_utc"):
        for v in DATES:
            case("conv", s, "date_timestamptz", ["date"], [v])
            case("conv", s, "date_timestamp", ["date"], [v])
            case("conv", s, "date_finite", ["date"], [v])
        for v in TSS:
            for fn, rt in (("timestamp_date", "date"), ("timestamp_time", "time"), ("timestamp_timestamptz", "x"),
                           ("timestamp_finite", "b"), ("timestamp_at_local", "x")):
                case("conv", s, fn, ["timestamp"], [v])
        for v in TSTZS:
            for fn in ("timestamptz_date", "timestamptz_time", "timestamptz_timestamp", "timestamptz_timetz",
                       "timestamp_finite", "timestamptz_at_local"):
                case("conv", s, fn, ["timestamptz"], [v])
        for v in TIMES:
            case("conv", s, "time_interval", ["time"], [v])
        for v in TIMETZS:
            case("conv", s, "timetz_time", ["timetz"], [v])
        for d in DATES[::2]:
            for t in TIMES:
                case("conv", s, "datetime_timestamp", ["date", "time"], [d, t])
            for t in TIMETZS:
                case("conv", s, "datetimetz_timestamptz", ["date", "timetz"], [d, t])
    # time_timetz and timetz_at_local take the session zone's offset at the current time: fixed zones only
    for s in FIXED_ZONE_SETTINGS:
        for v in TIMES:
            case("conv", s, "time_timetz", ["time"], [v])
        for v in TIMETZS:
            case("conv", s, "timetz_at_local", ["timetz"], [v])
    for f in FLOATS + ["-210866803200", "-210866803200.000001", "9224318016000", "9224318015999.999999",
                       "1234567890.123456", "-1.5", "1e15", "0.0000005", "0.0000015"]:
        case("conv", "reg", "float8_timestamptz", ["float8"], [f])

    # ---- time zones
    for z in ZONES:
        for v in TSS:
            case("zone", "reg", "timestamp_zone", ["text", "timestamp"], [z, v])
        for v in TSTZS:
            case("zone", "reg", "timestamptz_zone", ["text", "timestamptz"], [z, v])
        if z in TIMETZ_ZONES:
            for v in TIMETZS:
                case("zone", "iso_utc", "timetz_zone", ["text", "timetz"], [z, v])
    for iv in ZONE_INTERVALS:
        for v in TSS:
            case("zone", "reg", "timestamp_izone", ["interval", "timestamp"], [iv, v])
        for v in TSTZS:
            case("zone", "reg", "timestamptz_izone", ["interval", "timestamptz"], [iv, v])
        for v in TIMETZS:
            case("zone", "reg", "timetz_izone", ["interval", "timetz"], [iv, v])

    # ---- date_trunc, date_part (float8), date_bin
    for u in UNITS:
        for v in TSS:
            case("trunc", "reg", "timestamp_trunc", ["text", "timestamp"], [u, v])
            case("part", "reg", "timestamp_part", ["text", "timestamp"], [u, v])
        for s in ("reg", "iso_lh", "iso_kath"):
            for v in TSTZS:
                case("trunc", s, "timestamptz_trunc", ["text", "timestamptz"], [u, v])
                case("part", s, "timestamptz_part", ["text", "timestamptz"], [u, v])
        for v in TSTZS[::2]:
            for z in ("UTC", "America/Los_Angeles", "Australia/Lord_Howe", "Asia/Kathmandu", "VET", "GMT", "bogus"):
                case("trunc", "reg", "timestamptz_trunc_zone", ["text", "timestamptz", "text"], [u, v, z])
        for v in INTERVALS:
            case("trunc", "reg", "interval_trunc", ["text", "interval"], [u, v])
            case("part", "reg", "interval_part", ["text", "interval"], [u, v])
        for v in TIMES:
            case("part", "reg", "time_part", ["text", "time"], [u, v])
        for v in TIMETZS:
            case("part", "reg", "timetz_part", ["text", "timetz"], [u, v])
    for st in STRIDES:
        for v in TSS[::2]:
            for o in ("2001-01-01", "1970-01-01 00:07", "infinity", "4714-11-24 BC"):
                case("bin", "reg", "timestamp_bin", ["interval", "timestamp", "timestamp"], [st, v, o])
        for v in TSTZS[::2]:
            for o in ("2001-01-01 00:00+00", "1970-01-01 00:07-08", "-infinity"):
                case("bin", "reg", "timestamptz_bin", ["interval", "timestamptz", "timestamptz"], [st, v, o])

    # ---- make_*
    for y in (2000, -1, 0, 1, 2024, 5874897, 5874898, -4713, -4714, 294276, 294277, 2147483647):
        for m in (1, 2, 12, 13, 0):
            for d in (1, 28, 29, 31, 32, 0):
                case("make", "reg", "make_date", ["int4", "int4", "int4"], [y, m, d])
    for h in (0, 23, 24, 25, -1):
        for mi in (0, 59, 60):
            for sec in ("0", "59.999999", "60", "1.5", "-1", "59.9999999", "NaN"):
                case("make", "reg", "make_time", ["int4", "int4", "float8"], [h, mi, sec])
    for y, m, d in ((2020, 3, 8), (2020, 11, 1), (2000, 2, 29), (-44, 3, 15), (294276, 12, 31), (0, 1, 1),
                    (2023, 2, 29), (1, 1, 1)):
        for h, mi in ((0, 0), (2, 30), (1, 30), (23, 59), (24, 0), (25, 0)):
            for sec in ("0", "59.999999", "60", "30.5"):
                case("make", "reg", "make_timestamp", ["int4"] * 5 + ["float8"], [y, m, d, h, mi, sec])
                case("make", "reg", "make_timestamptz", ["int4"] * 5 + ["float8"], [y, m, d, h, mi, sec])
                for z in ("UTC", "America/New_York", "+05:30", "bogus", "EST5EDT"):
                    if sec == "0":
                        case("make", "reg", "make_timestamptz_at_timezone", ["int4"] * 5 + ["float8", "text"],
                             [y, m, d, h, mi, sec, z])
    for vals in ((0, 0, 0, 0, 0, 0, "0"), (1, 2, 3, 4, 5, 6, "7.5"), (-1, -2, -3, -4, -5, -6, "-7.5"),
                 (178956970, 0, 0, 0, 0, 0, "0"), (178956971, 0, 0, 0, 0, 0, "0"), (0, 2147483647, 0, 0, 0, 0, "0"),
                 (0, 0, 306783378, 0, 0, 0, "0"), (0, 0, 306783379, 0, 0, 0, "0"), (0, 0, 0, 2147483647, 0, 0, "0"),
                 (0, 0, 1, 2147483641, 0, 0, "0"), (0, 0, 0, 0, 2147483647, 0, "0"),
                 (0, 0, 0, 0, 0, 2147483647, "0"), (0, 0, 0, 0, 0, 0, "1e300"), (0, 0, 0, 0, 0, 0, "Infinity"),
                 (0, 0, 0, 0, 0, 0, "-Infinity"), (0, 0, 0, 0, 0, 0, "NaN"), (0, 0, 0, 0, 0, 0, "9223372036854.775807"),
                 (0, 0, 0, 0, 2147483647, 0, "0"), (0, 0, 0, 0, 0, 0, "0.0000005"), (1, 0, 0, 0, 0, 0, "Infinity"),
                 (-2147483648, 0, 0, 0, 0, 0, "0")):
        case("make", "reg", "make_interval", ["int4"] * 6 + ["float8"], list(vals))

    # ---- misc: finite, overlaps, in_range, hashes, generate_series
    T = ["2000-01-01 00:00", "2000-01-02 00:00", "2000-01-03 00:00", "infinity", None]
    for a in T:
        for b in T:
            for c in T[:3]:
                for d in T[:3] + [None]:
                    case("misc", "reg", "overlaps_timestamp", ["timestamp"] * 4, [a, b, c, d])
    TT = ["01:00", "02:00", "03:00", None]
    for a in TT:
        for b in TT:
            for c in TT[:3]:
                for d in TT:
                    case("misc", "reg", "overlaps_time", ["time"] * 4, [a, b, c, d])
    TZT = ["01:00+00", "02:00+00", "03:00-01", None]
    for a in TZT:
        for b in TZT[:3]:
            for c in TZT:
                for d in TZT[:3]:
                    case("misc", "reg", "overlaps_timetz", ["timetz"] * 4, [a, b, c, d])
    for a in TSTZS[:4]:
        for b in TSTZS[1:5]:
            case("misc", "reg", "overlaps_timestamp", ["timestamptz"] * 4, [a, b, TSTZS[2], TSTZS[3]])
    offs = ["1 day", "-1 day", "1 mon", "0", "infinity", "-infinity", "00:00:00.000001", "178000000 years"]
    for off in offs:
        for sub in (False, True):
            for less in (False, True):
                for v, b in (("2000-01-01", "2000-01-02"), ("infinity", "2000-01-01"), ("2000-01-01", "infinity"),
                             ("5874897-12-31", "5874897-12-30")):
                    case("misc", "reg", "in_range_date_interval", ["date", "date", "interval", "bool", "bool"],
                         [v, b, off, sub, less])
                for v, b in (("2000-01-01", "2000-01-02"), ("infinity", "2000-01-01"), ("-infinity", "infinity"),
                             ("294276-12-31", "294276-12-30")):
                    case("misc", "reg", "in_range_timestamp_interval",
                         ["timestamp", "timestamp", "interval", "bool", "bool"], [v, b, off, sub, less])
                    case("misc", "reg", "in_range_timestamptz_interval",
                         ["timestamptz", "timestamptz", "interval", "bool", "bool"], [v, b, off, sub, less])
                for v, b in (("01:00", "02:00"), ("23:00", "01:00"), ("00:00", "24:00")):
                    case("misc", "reg", "in_range_time_interval", ["time", "time", "interval", "bool", "bool"],
                         [v, b, off, sub, less])
                    case("misc", "reg", "in_range_timetz_interval",
                         ["timetz", "timetz", "interval", "bool", "bool"], [v + "+01", b + "+00", off, sub, less])
                for v, b in (("1 day", "2 days"), ("infinity", "1 day"), ("-infinity", "infinity"),
                             ("178000000 years", "1 day")):
                    case("misc", "reg", "in_range_interval_interval",
                         ["interval", "interval", "interval", "bool", "bool"], [v, b, off, sub, less])
    for v in DATES:
        case("misc", "reg", "hashdate", ["date"], [v])
        for seed in (0, 1, -1):
            case("misc", "reg", "hashdateextended", ["date", "int8"], [v, seed])
    for v in TIMES:
        case("misc", "reg", "time_hash", ["time"], [v])
        case("misc", "reg", "time_hash_extended", ["time", "int8"], [v, 7])
    for v in TIMETZS:
        case("misc", "reg", "timetz_hash", ["timetz"], [v])
        case("misc", "reg", "timetz_hash_extended", ["timetz", "int8"], [v, 7])
    for v in TSS:
        case("misc", "reg", "timestamp_hash", ["timestamp"], [v])
        case("misc", "reg", "timestamp_hash_extended", ["timestamp", "int8"], [v, 7])
    for v in TSTZS:
        case("misc", "reg", "timestamptz_hash", ["timestamptz"], [v])
        case("misc", "reg", "timestamptz_hash_extended", ["timestamptz", "int8"], [v, 7])
    for v in INTERVALS + ["30 days", "1 mon", "720 hours", "1 day", "24 hours"]:
        case("misc", "reg", "interval_hash", ["interval"], [v])
        case("misc", "reg", "interval_hash_extended", ["interval", "int8"], [v, 7])
    for a, b, st in (("2008-03-01", "2008-03-04", "1 day"), ("2008-03-01", "2008-03-01 12:00", "2 hours"),
                     ("2008-03-04", "2008-03-01", "-18 hours"), ("2008-03-01", "2008-03-04", "0"),
                     ("2008-03-01", "2008-03-04", "-1 day"), ("2008-01-31", "2008-12-31", "1 mon"),
                     ("294276-11-01", "infinity", "1 day"), ("294276-12-31 00:00", "infinity", "12 hours"),
                     ("2008-03-01", "2008-03-02", "infinity"), ("2008-03-01", "2008-03-02", "-infinity"),
                     ("2008-03-01", "2008-03-01 00:00:00.000003", "00:00:00.000001")):
        case("series", "reg", "generate_series_timestamp", ["timestamp", "timestamp", "interval"], [a, b, st])
        for s in ("reg", "iso_lh"):
            case("series", s, "generate_series_timestamptz", ["timestamptz", "timestamptz", "interval"],
                 [a + "+00" if a[-1].isdigit() else a, b + "+00" if b[-1].isdigit() else b, st])
    for a, b, st, z in (("2021-10-31 00:00+02", "2021-11-01 00:00+01", "1 hour", "Europe/Paris"),
                        ("2020-03-07 00:00-08", "2020-03-10 00:00-07", "1 day", "America/Los_Angeles"),
                        ("2020-03-07 00:00-08", "2020-03-10 00:00-07", "1 day", "UTC"),
                        ("2020-03-07 00:00-08", "2020-03-10 00:00-07", "1 day", "bogus"),
                        ("2020-10-03 00:00+00", "2020-10-06 00:00+00", "12 hours", "Australia/Lord_Howe")):
        case("series", "reg", "generate_series_timestamptz_at_zone",
             ["timestamptz", "timestamptz", "interval", "text"], [a, b, st, z])


# ---------------------------------------------------------------- to_timestamp / to_date (area "fromchar")

FROMCHAR_FILES = ["horology", "timestamptz", "text", "polymorphism", "plpgsql"]
# jsonpath_exec.c's templates for .datetime() without an argument
JSONPATH_DEFAULT_TEMPLATES = ["yyyy-mm-dd", "HH24:MI:SS.USTZ", "HH24:MI:SSTZ", "HH24:MI:SS.US", "HH24:MI:SS",
                              "yyyy-mm-dd HH24:MI:SS.USTZ", "yyyy-mm-dd HH24:MI:SSTZ", 'yyyy-mm-dd"T"HH24:MI:SS.USTZ',
                              'yyyy-mm-dd"T"HH24:MI:SSTZ', "yyyy-mm-dd HH24:MI:SS.US", "yyyy-mm-dd HH24:MI:SS",
                              'yyyy-mm-dd"T"HH24:MI:SS.US', 'yyyy-mm-dd"T"HH24:MI:SS']


def fromchar_pairs():
    """(input, format) pairs: the regression tests' calls, the jsonpath templates with their values, edges."""
    out = []
    seen = set()

    def add(a, f):
        if (a, f) not in seen:
            seen.add((a, f))
            out.append((a, f))

    call = re.compile(r"to_(?:timestamp|date)\(\s*" + LIT_RE + r"\s*,\s*" + LIT_RE + r"\s*\)", re.I)
    for name in FROMCHAR_FILES:
        text = strip_comments(open(os.path.join(REGRESS_SQL, name + ".sql"), encoding="utf-8").read())
        for m in call.finditer(text):
            add(m.group(1).replace("''", "'"), m.group(2).replace("''", "'"))
    jtext = open(os.path.join(REGRESS_SQL, "jsonb_jsonpath.sql"), encoding="utf-8").read()
    values = set()
    pat = re.compile(r"""'"((?:[^"'\\]|\\.)*)"',\s*'[^']*?datetime\("((?:[^"\\]|\\.)*)"\)""")
    for m in pat.finditer(jtext):
        v = m.group(1).replace('\\"', '"')
        t = m.group(2).replace('\\"', '"')
        add(v, t)
        values.add(v)
    for m in re.finditer(r"""'"([0-9][^"']*)"'""", jtext):
        values.add(m.group(1))
    for v in sorted(values):
        for t in JSONPATH_DEFAULT_TEMPLATES:
            add(v, t)
    for a, f in FROMCHAR_EDGES:
        add(a, f)
    return out


FROMCHAR_EDGES = [
    # every keyword, upper / lower / mixed spellings
    ("2001-02-03 04:05:06.789012", "YYYY-MM-DD HH24:MI:SS.US"), ("2001-02-03 04:05:06.789", "yyyy-mm-dd hh24:mi:ss.ms"),
    ("2001-02-03 04:05:06.7", "YYYY-MM-DD HH24:MI:SS.MS"), ("2001-02-03 04:05:06.78", "YYYY-MM-DD HH24:MI:SS.MS"),
    ("2001-02-03 04:05:06.1", "YYYY-MM-DD HH24:MI:SS.FF1"), ("2001-02-03 04:05:06.12", "YYYY-MM-DD HH24:MI:SS.FF2"),
    ("2001-02-03 04:05:06.123", "YYYY-MM-DD HH24:MI:SS.FF3"), ("2001-02-03 04:05:06.1234", "YYYY-MM-DD HH24:MI:SS.FF4"),
    ("2001-02-03 04:05:06.12345", "YYYY-MM-DD HH24:MI:SS.FF5"),
    ("2001-02-03 04:05:06.123456", "YYYY-MM-DD HH24:MI:SS.FF6"),
    ("2001-02-03 04:05:06.1234567", "YYYY-MM-DD HH24:MI:SS.FF6"), ("2001-02-03 04:05:06.1", "YYYY-MM-DD HH24:MI:SS.ff6"),
    ("2001-02-03 04:05:06.123456", "YYYY-MM-DD HH24:MI:SS.FF3"), ("12:30:01 AM 2001-01-01", "HH12:MI:SS AM YYYY-MM-DD"),
    ("12:30:01 PM 2001-01-01", "HH12:MI:SS PM YYYY-MM-DD"), ("12:30:01 a.m. 2001-01-01", "HH12:MI:SS A.M. YYYY-MM-DD"),
    ("12:30:01 p.m. 2001-01-01", "HH12:MI:SS p.m. YYYY-MM-DD"), ("1:30 pm 2001-01-01", "HH:MI am YYYY-MM-DD"),
    ("0:30 pm 2001-01-01", "HH:MI am YYYY-MM-DD"), ("13:30 2001-01-01", "HH12:MI YYYY-MM-DD"),
    ("24:00 2001-01-01", "HH24:MI YYYY-MM-DD"), ("23:60 2001-01-01", "HH24:MI YYYY-MM-DD"),
    ("23:59:60 2001-01-01", "HH24:MI:SS YYYY-MM-DD"), ("86399 2001-01-01", "SSSSS YYYY-MM-DD"),
    ("3601 2001-01-01", "SSSS YYYY-MM-DD"), ("86400 2001-01-01", "SSSS YYYY-MM-DD"),
    ("2001 AD", "YYYY AD"), ("2001 BC", "YYYY BC"), ("2001 b.c.", "YYYY B.C."), ("2001 a.d.", "YYYY a.d."),
    ("2001 bc", "YYYY ad"), ("2001 xx", "YYYY AD"), ("0 BC", "YYYY BC"), ("-1", "YYYY"), ("0", "YYYY"),
    ("01 21", "YY CC"), ("00 21", "YY CC"), ("01 21 BC", "YY CC BC"), ("00 21 BC", "YY CC BC"), ("21", "CC"),
    ("21 BC", "CC BC"), ("0", "CC"), ("1 2001", "CC YYYY"), ("99", "YY"), ("69", "YY"), ("70", "YY"),
    ("100", "YYY"), ("519", "YYY"), ("520", "YYY"), ("999", "YYY"), ("1000", "YYY"), ("5", "Y"), ("2", "I"),
    ("12", "IY"), ("123", "IYY"), ("2012", "IYYY"), ("2012 15 3", "IYYY IW ID"), ("2012 15", "IYYY IW"),
    ("2012 105", "IYYY IDDD"), ("2012 15 3", "YYYY IW ID"), ("2012 15 3", "IYYY WW ID"), ("2012 8", "IYYY ID"),
    ("2012 0", "IYYY ID"), ("2012 7", "IYYY ID"), ("2012 53 7", "IYYY IW ID"), ("2012 32", "YYYY WW"),
    ("2012 3 2", "YYYY MM W"), ("2012 3 2 4", "YYYY MM W D"), ("2012 100", "YYYY DDD"), ("2012 0", "YYYY DDD"),
    ("100", "DDD"), ("2012 3 100", "YYYY MM DDD"), ("2012 1 15 100", "YYYY MM DD DDD"),
    ("2451545", "J"), ("0", "J"), ("1", "J"), ("-1", "J"), ("5373484", "J"), ("2147483647", "J"),
    ("2001 1", "YYYY Q"), ("2001 5 3", "YYYY Q MM"), ("2001 x", "YYYY Q"),
    ("2001 VIII", "YYYY RM"), ("2001 viii", "YYYY rm"), ("2001 IX", "YYYY RM"), ("2001 XII", "YYYY RM"),
    ("2001 xi", "YYYY RM"), ("2001 I", "YYYY RM"), ("2001 Q", "YYYY RM"),
    ("2001 January", "YYYY Month"), ("2001 JANUARY", "YYYY MONTH"), ("2001 january", "YYYY month"),
    ("2001 jan", "YYYY Mon"), ("2001 JAN", "YYYY MON"), ("2001 sept", "YYYY mon"), ("2001 Sep", "YYYY Month"),
    ("2001 May", "YYYY TMMonth"), ("2001 may", "YYYY TMMon"), ("2001 Mayo", "YYYY TMMonth"),
    ("2001 7 Monday", "YYYY MM Day"), ("2001 7 mon", "YYYY MM dy"), ("2001 7 TUESDAY", "YYYY MM DAY"),
    ("2001 7 friday", "YYYY MM TMDay"), ("2001 7 fri", "YYYY MM TMDy"), ("2001 7 xyz", "YYYY MM Dy"),
    ("2001 1 7", "YYYY MM D"), ("2001 1 8", "YYYY MM D"),
    ("1,234", "Y,YYY"), ("1,2345", "Y,YYY"), ("1,23", "Y,YYY"), ("12,345", "Y,YYY"), ("-1,234", "Y,YYY"),
    ("1234", "Y,YYY"), (" 1, 234", "Y,YYY"), ("2147483,647", "Y,YYY"), ("2147484,000", "Y,YYY"),
    ("99999999999,123", "Y,YYY"), ("1,234th", "Y,YYYth"),
    # zones
    ("2001-01-01 12:00 +05", "YYYY-MM-DD HH24:MI TZH"), ("2001-01-01 12:00 -05", "YYYY-MM-DD HH24:MI TZH"),
    ("2001-01-01 12:00 05", "YYYY-MM-DD HH24:MI TZH"), ("2001-01-01 12:00-05", "YYYY-MM-DD HH24:MITZH"),
    ("2001-01-01 12:00 -05", "YYYY-MM-DD HH24:MI  TZH"), ("2001-01-01 12:00 +05:30", "YYYY-MM-DD HH24:MI TZH:TZM"),
    ("2001-01-01 12:00 +0530", "YYYY-MM-DD HH24:MI TZHTZM"), ("2001-01-01 12:00 30", "YYYY-MM-DD HH24:MI TZM"),
    ("2001-01-01 12:00 +16", "YYYY-MM-DD HH24:MI TZH"), ("2001-01-01 12:00 +15:60", "YYYY-MM-DD HH24:MI TZH:TZM"),
    ("2001-01-01 12:00 +15:59", "YYYY-MM-DD HH24:MI TZH:TZM"), ("2001-01-01 12:00 +05:30", "YYYY-MM-DD HH24:MI OF"),
    ("2001-01-01 12:00 -05", "YYYY-MM-DD HH24:MI OF"), ("2001-01-01 12:00 5", "YYYY-MM-DD HH24:MI OF"),
    ("2001-01-01 12:00 PST", "YYYY-MM-DD HH24:MI TZ"), ("2001-07-01 12:00 PDT", "YYYY-MM-DD HH24:MI TZ"),
    ("2001-07-01 12:00 pdt", "YYYY-MM-DD HH24:MI tz"), ("2001-07-01 12:00 MSK", "YYYY-MM-DD HH24:MI TZ"),
    ("2001-07-01 12:00 UTC", "YYYY-MM-DD HH24:MI TZ"), ("2001-07-01 12:00 Z", "YYYY-MM-DD HH24:MI TZ"),
    ("2001-07-01 12:00 ESTX", "YYYY-MM-DD HH24:MI TZ"), ("2001-07-01 12:00 +03", "YYYY-MM-DD HH24:MI TZ"),
    ("2001-07-01 12:00 -03:30", "YYYY-MM-DD HH24:MI TZ"), ("2001-07-01 12:00 xyz", "YYYY-MM-DD HH24:MI TZ"),
    ("2001-07-01 12:00 PST +03", "YYYY-MM-DD HH24:MI TZ TZH"),
    ("2001-07-01 12:00 +03 PST", "YYYY-MM-DD HH24:MI TZH TZ"),
    ("2011-03-27 02:30 MSK", "YYYY-MM-DD HH24:MI TZ"), ("1990-06-01 12:00 MSK", "YYYY-MM-DD HH24:MI TZ"),
    ("2001-07-01 12:00 LMT", "YYYY-MM-DD HH24:MI TZ"), ("2001-07-01 12:00", "YYYY-MM-DD HH24:MI TZ"),
    # FX, spaces, separators, literals
    ("2001  01 01", "FXYYYY MM DD"), ("2001 01 01", "FXYYYY MM DD"), ("2001-01-01", "FXYYYY MM DD"),
    ("2001-01 01", "FXYYYY-MM-DD"), ("  2001-01-01", "FXYYYY-MM-DD"), ("2001/01/01", "YYYY-MM-DD"),
    ("2001 01 01", "YYYY-MM-DD"), ("20010101", "YYYY-MM-DD"), ("2001--01--01", "YYYY-MM-DD"),
    ("2001--01--01", "YYYY--MM--DD"), ("2001-01-01", "YYYY  MM  DD"), ("2001x01x01", "YYYYxMMxDD"),
    ("2001x01x01", 'YYYY"x"MM"x"DD'), ("2001xyz01", 'YYYY"xyz"MM'), ("2001 abc 01", 'YYYY "abc" MM'),
    ("2001é01", "YYYYéMM"), ("2001é01", 'YYYY"é"MM'), ("2001-01-01", "YYYY\\-MM-DD"),
    ('2001"01', 'YYYY\\"MM'), ("2001-01-01T10", 'YYYY-MM-DD"T"HH24'), ("2001-01-01 10", 'FXYYYY-MM-DD"T"HH24'),
    ("1 2 3", "FMDD FMMM FMYYYY"), ("01st 02nd 2003rd", "DDth MMth YYYYth"), ("1ST 2ND 2003", "DDTH MMTH YYYY"),
    ("2001 1", "YYYYMM"), ("200101", "YYYYMM"), ("20011", "YYYYMM"), ("2001-1-1", "YYYY-MM-DD"),
    ("2001-123-1", "YYYY-MM-DD"), ("2001-1x-1", "YYYY-MM-DD"), ("2001-x-1", "YYYY-MM-DD"),
    ("2001-1", "YYYY-MMDD"), ("2001-01-", "YYYY-MM-DD"), ("2001", "YYYY-MM-DD"), ("", "YYYY"), ("2001", ""),
    ("   ", "YYYY"), ("x", "YYYY"), ("2001 01 01 extra", "YYYY MM DD"), ("12345", "MM"),
    ("2001-02-30", "YYYY-MM-DD"), ("2001-13-01", "YYYY-MM-DD"), ("2001-00-01", "YYYY-MM-DD"),
    ("2001-01-00", "YYYY-MM-DD"), ("2001-01-01 1 2", "YYYY-MM-DD MM DD"), ("2001-01-01 01", "YYYY-MM-DD MM"),
    ("2001 15", "YYYY HH"), ("2001 0", "YYYY HH12"), ("2001 12", "YYYY HH12"),
    ("1 AM PM", "HH AM PM"), ("1 AM AM", "HH AM AM"), ("1 AM", "HH AM"),
    ("4714-11-24 BC", "YYYY-MM-DD BC"), ("4714-11-23 BC", "YYYY-MM-DD BC"), ("5874897-12-31", "YYYY-MM-DD"),
    ("5874898-01-01", "YYYY-MM-DD"), ("294276-12-31 23:59:59", "YYYY-MM-DD HH24:MI:SS"),
    ("294277-01-01", "YYYY-MM-DD"), ("2147483647", "YYYY"), ("-2147483648", "YYYY"), ("2147483648", "YYYY"),
    ("2147483647", "CC"), ("-2147483647", "CC"), ("2147483647 01", "CC YY"), ("-21474836 01", "CC YY"),
    ("2147483647", "WW"), ("2147483647", "W"), ("2147483647 1", "YYYY DDD"), ("2147483647", "MS"),
    ("999", "MS"), ("1000", "FMMS"), ("2147483647", "FMUS"), ("1234567", "FMUS"), ("2147483647", "SSSS"),
    ("-1", "SSSS"), ("-1", "HH24"), ("-1", "MI"), ("+5", "MI"), (" 5", "MI"), ("  5", "FXMI"),
    ("123456789012345678901234567890", "FMYYYY"), ("2001 1 1", "YYYY FMMM FMDD"),
    ("2001-1-1", "FXYYYY-FMMM-FMDD"), ("2001-01-01 12:00:00 +00", "YYYY-MM-DD HH24:MI:SS OF"),
    ("97 2 16", "YY MM DD"), ("1997 2 16", "YY MM DD"), ("2001 1 IX", "YYYY MM RM"),
    ("2001 1 2001", "YYYY MM YYYY"), ("2001 1 2002", "YYYY MM YYYY"), ("2001 5 1", "YYYY IW MM"),
    ("2001 1 5", "YYYY ID DD"), ("10 2001", "MM SPYYYY"), ("2001 10", "YYYY MMSP"), ("2001", "FMFMYYYY"),
    ("2001", "TMYYYY"), ("2001-01-01", 'YYYY-MM-DD"'), ("2001-01-01", '"YYYY-MM-DD'),
    ("2001 % 01", "YYYY % MM"), ("2001 \t 01", "YYYY MM"), ("2001\t01", "YYYY MM"),
]


def corpus_fromchar(ref, areas):
    def case(settings, prosrc, a, f):
        r = ref.run(SETTINGS_NAMED[settings] if isinstance(settings, str) else settings, prosrc, ["text", "text"],
                    [a, f])
        if r is not None:
            areas.setdefault("fromchar", []).append(r)

    pairs = fromchar_pairs()
    for a, f in pairs:
        for s in ("reg", "iso_utc"):
            case(s, "to_timestamp", a, f)
            case(s, "to_date", a, f)
    for a, f in pairs[::7]:
        for s in ("german_moscow", "pg_dmy_lh", "iso_kath"):
            case(s, "to_timestamp", a, f)


# to_char pictures for the date/time types: the regression tests' and some edge cases
DCH_EXTRA = ["", "HH HH12 HH24 MI SS MS US SSSS SSSSS", "FF1 FF2 FF3 FF4 FF5 FF6 ff3", "AM am A.M. a.m. PM pm P.M. p.m.",
             "Y,YYY YYYY YYY YY Y IYYY IYY IY I", "MONTH Month month MON Mon mon MM", "DAY Day day DY Dy dy",
             "DDD DD D ID IDDD", "WW IW W J Q CC RM rm", "TZ tz OF TZH TZM", "AD ad A.D. a.d. BC bc B.C. b.c.",
             "FMDD FMMM FMYYYY FMHH24 FMMI FMOF", "DDth DDTH MMth HH24th SSth Jth Qth Wth CCth", "TMDay TMMonth TMDY tmmon",
             "\"text\" \\\" HH24", "FMMonth FMDay FMRM FMrm", "YYYY-MM-DD\"T\"HH24:MI:SS.US", "SP SPth thSP",
             "1234567890 !@#$%^&*()", "Y,YYYth", "YYYYTH IYYYth", "HH12th FMHH12", "FX DD Mon"]


def harvest_to_char_pictures(files):
    out = []
    pat = re.compile(r"to_char\s*\(\s*[^,()]+(?:\([^()]*\))?\s*,\s*" + LIT_RE + r"\s*\)", re.I)
    for name in files:
        path = os.path.join(REGRESS_SQL, name + ".sql")
        if not os.path.exists(path):
            continue
        text = strip_comments(open(path, encoding="utf-8").read())
        for m in pat.finditer(text):
            lit = m.group(1).replace("''", "'")
            if lit not in out:
                out.append(lit)
    return out


def harvest_to_number_pairs():
    out = []
    pat = re.compile(r"to_number\s*\(\s*" + LIT_RE + r"\s*,\s*" + LIT_RE + r"\s*\)", re.I)
    for name in ("numeric", "int8", "int4", "float8", "float4", "horology"):
        path = os.path.join(REGRESS_SQL, name + ".sql")
        if not os.path.exists(path):
            continue
        text = strip_comments(open(path, encoding="utf-8").read())
        for m in pat.finditer(text):
            pair = (m.group(1).replace("''", "'"), m.group(2).replace("''", "'"))
            if pair not in out:
                out.append(pair)
    return out


NUM_PICTURES_EXTRA = ["", "9999", "FM9999", "0000", "9,999.99", "FM9,999.99", "S9999", "9999S", "9999MI", "MI9999",
                      "PL9999", "SG9999", "9999PR", "9.99EEEE", "FM9.99EEEE", "RN", "FMRN", "rn", "9999th", "9999TH",
                      "FM9999th", "L9999", "G999", "999D99", "9V99", "99V9", "B9999", "0.00", "FM0.00", ".99", "9.",
                      "FM9.", "9.9.9", "9 9 9", "\"pre\" 999 \"post\"", "9999999999999999999", "999.999999999999",
                      "S9.99EEEE", "EEEE", "9EEEE9", "PR9", "S9S", "SPL9", "RNRN", "RN9", "MIS9", "FM9.99MI", "99.99PR",
                      "FM99.99PR", "000.000", "990.990", "9 G 9", "x9x", "9,9,9,9"]
NUM_VALUES_NUMERIC = ["0", "1", "-1", "0.5", "-0.5", "1234.5678", "-1234.5678", "12345678901234567890.123",
                      "0.0001", "-0.0001", "99.99", "999.995", "1e10", "-34338492.215397047", "4.31", "7799461.4119",
                      "NaN", "Infinity", "-Infinity", "3999", "4000", "21", "13", "112"]
NUM_VALUES_INT = ["0", "1", "-1", "123", "-123", "4567890123456789", "-4567890123456789", "2147483647",
                  "-2147483648", "3999", "21", "13", "112", "11"]
NUM_VALUES_FLOAT = ["0", "1", "-1", "0.5", "-0.5", "1234.5678", "-1234.5678", "1e10", "1e-10", "123456789012",
                    "NaN", "Infinity", "-Infinity", "-0", "3999.4", "21.5", "0.0005", "1.5e300"]
NUMFMT_FILES = ["numeric", "int8", "int4", "float8", "float4"]


def corpus_tochar(ref, areas):
    def case(area, settings, prosrc, argtypes, lits):
        r = ref.run(SETTINGS_NAMED[settings] if isinstance(settings, str) else settings, prosrc, argtypes, lits)
        if r is not None:
            areas.setdefault(area, []).append(r)

    # ---- extract (numeric results)
    for u in UNITS:
        for v in TSS:
            case("extract", "reg", "extract_timestamp", ["text", "timestamp"], [u, v])
        for s in ("reg", "iso_lh", "iso_kath"):
            for v in TSTZS:
                case("extract", s, "extract_timestamptz", ["text", "timestamptz"], [u, v])
        for v in INTERVALS:
            case("extract", "reg", "extract_interval", ["text", "interval"], [u, v])
        for v in TIMES:
            case("extract", "reg", "extract_time", ["text", "time"], [u, v])
        for v in TIMETZS:
            case("extract", "iso_utc", "extract_timetz", ["text", "timetz"], [u, v])
        for v in DATES:
            case("extract", "reg", "extract_date", ["text", "date"], [u, v])

    # ---- to_char of date/time values
    pictures = harvest_to_char_pictures(["timestamp", "timestamptz", "horology", "interval", "date"]) + DCH_EXTRA
    for f in pictures:
        for v in TSS:
            case("tochar", "reg", "timestamp_to_char", ["timestamp", "text"], [v, f])
        for s in ("reg", "iso_lh", "iso_kath", "iso_utc"):
            for v in TSTZS:
                case("tochar", s, "timestamptz_to_char", ["timestamptz", "text"], [v, f])
        for v in INTERVALS:
            case("tochar", "reg", "interval_to_char", ["interval", "text"], [v, f])

    # ---- to_char of numbers, to_number
    pictures = harvest_to_char_pictures(NUMFMT_FILES) + NUM_PICTURES_EXTRA
    for f in pictures:
        for v in NUM_VALUES_NUMERIC:
            case("numfmt", "reg", "numeric_to_char", ["numeric", "text"], [v, f])
        for v in NUM_VALUES_INT:
            if -2**31 <= int(v) < 2**31:
                case("numfmt", "reg", "int4_to_char", ["int4", "text"], [v, f])
            case("numfmt", "reg", "int8_to_char", ["int8", "text"], [v, f])
        for v in NUM_VALUES_FLOAT:
            case("numfmt", "reg", "float8_to_char", ["float8", "text"], [v, f])
            case("numfmt", "reg", "float4_to_char", ["float4", "text"], [v, f])
    pairs = harvest_to_number_pairs()
    for v, f in pairs:
        case("numfmt", "reg", "numeric_to_number", ["text", "text"], [v, f])
    for f in pictures:
        for v in ("123", "-123", "1,234.56", "  12.5-", "<12>", "+5", "1e5", "MMXXIV", "xiv", "", "12th", "$ 12"):
            case("numfmt", "reg", "numeric_to_number", ["text", "text"], [v, f])


# ---- the network types (E09.13): every inet / cidr / macaddr / macaddr8 literal of their regression tests
NET_EXTRA_INET = ["0.0.0.0/0", "255.255.255.255", "10.1.2.3/8", "::", "::1", "::ffff:1.2.3.4", "::1.2.3.4/120",
                  "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff", "1:2:3:4:5:6:7:8/64", "1::8", "1:0:0:2::3", "fe80::/10",
                  "1.2.3.4.", "1.2.3", "1.2.3.4/33", "::/129", ":1", "1:::2", "1.2.3.4/024", "0x0a01", "10/8",
                  "1:2:3:4:5:6:1.2.3.4", "::ffff:0:0/96", "1.2.3.256", " 1.2.3.4", "1.2.3.4 ", "", "a::b:c:d/60",
                  "1:2:3:4:5:6:7:8:9", "10.0.0.0/4294967304"]
NET_EXTRA_CIDR = ["10/8", "10.1/16", "10.1.2/24", "10.1.2.3/32", "224", "224.0", "240.1", "192.168.1", "128.1",
                  "0x0a01/16", "0x0a0", "10.0.0.1/24", "::/0", "1::/16", "1:2::/32", "fe80::1/10", "1.2.3.4/33",
                  "1.2.3", "192.168.1.2/30", "0/0", "0.0.0.0/0"]
NET_EXTRA_MAC = ["08:00:2b:01:02:03", "08-00-2b-01-02-03", "08002b:010203", "08002b-010203", "0800.2b01.0203",
                 "0800-2b01-0203", "08002b010203", "0800:2b01:0203", "not even close", "08:00:2b:01:02:ZZ",
                 "08:00:2b:01:02:", " 08:00:2b:01:02:03 ", "8:0:2b:1:2:3", "0x08:0x00:0x2b:1:2:3", "-1:0:0:0:0:0",
                 "100:0:0:0:0:0", "08:00:2b:01:02:03:04", "08:00:2b:01:02:03 x", "+8:0:0:0:0:0",
                 "ffffffffffffffffff:0:0:0:0:0"]
NET_EXTRA_MAC8 = ["08:00:2b:01:02:03:04:05", "08-00-2b-01-02-03-04-05", "08002b:0102030405", "08002b-0102030405",
                  "0800.2b01.0203.0405", "0800-2b01-0203-0405", "08002b01:02030405", "08002b0102030405",
                  "08:00:2b:01:02:03", "08002b010203", "08:00:2b:01:02:03:04:05:06", " 08:00:2b:01:02:03:04:05 ",
                  "08:00:2b:01:02:03:04:0", "08:00-2b:01:02:03:04:05", "zz:00:2b:01:02:03:04:05", "", "0"]


def harvest_net(files, typename):
    out = []
    pats = [re.compile(LIT_RE + r"\s*::\s*" + typename + r"\b", re.I),
            re.compile(r"(?<![\w.'])" + typename + r"\s*" + LIT_RE, re.I),
            re.compile(r"pg_input_(?:is_valid|error_info)\s*\(\s*" + LIT_RE + r"\s*,\s*'" + typename + "'", re.I)]
    for name in files:
        path = os.path.join(REGRESS_SQL, name + ".sql")
        if not os.path.exists(path):
            continue
        text = strip_comments(open(path, encoding="utf-8").read())
        for pat in pats:
            for m in pat.finditer(text):
                lit = m.group(1).replace("''", "'")
                if lit not in out:
                    out.append(lit)
        # INSERT ... VALUES lists of the tables of these types
        for m in re.finditer(r"INSERT INTO (\w+)\s*\([^)]*\)\s*VALUES\s*\(([^;]*)\)\s*;", text, re.I):
            for lm in re.finditer(LIT_RE, m.group(2)):
                lit = lm.group(1).replace("''", "'")
                if lit not in out:
                    out.append(lit)
        for m in re.finditer(r"INSERT INTO (\w+) VALUES\s*\(\s*\d+\s*,\s*" + LIT_RE, text, re.I):
            lit = m.group(2).replace("''", "'")
            if lit not in out:
                out.append(lit)
    return out


def memcmp_model(l, r, n):
    """glibc memcmp's result as network.loup's glibcMemcmp models it. glibc takes a vector path or (when a vector
    load could cross a page) a scalar one by the operands' addresses, so the reference's value is not a function of
    the bytes alone; corpus_network keeps the network_cmp cases this model reproduces."""
    if n == 0:
        return 0
    if 2 <= n <= 3:
        return ((l[0] << 23) | (l[1] << 15) | l[n - 1]) - ((r[0] << 23) | (r[1] << 15) | r[n - 1])
    for i in range(n):
        if l[i] != r[i]:
            if n in (4, 15):
                return 1 if l[i] > r[i] else -1
            return l[i] - r[i]
    return 0


def bitncmp_model(l, r, n):
    x = memcmp_model(l, r, n // 8)
    if x != 0 or n % 8 == 0:
        return x
    lb, rb = l[n // 8], r[n // 8]
    for _ in range(n % 8):
        if (lb & 128) != (rb & 128):
            return 1 if lb & 128 else -1
        lb, rb = lb << 1, rb << 1
    return 0


def network_cmp_model(a, b):
    """network_cmp_internal over (family, bits, address bytes) triples (inet_send's fields)."""
    (fa, ba, la), (fb, bb, lb) = a, b
    if fa != fb:
        return fa - fb
    order = bitncmp_model(la, lb, min(ba, bb))
    if order:
        return order
    if ba != bb:
        return ba - bb
    return bitncmp_model(la, lb, 32 if fa == 2 else 128)


def corpus_network(ref, areas):
    dropped = [0]
    net_bytes = {}

    def inet_fields(lit):
        if lit not in net_bytes:
            st, v = ref.conn.query("SELECT encode(inet_send({}::inet), 'hex')".format(sql_literal(lit)))
            b = bytes.fromhex(v)
            net_bytes[lit] = (b[0], b[1], list(b[4:]))
        return net_bytes[lit]

    def case(prosrc, argtypes, lits):
        r = ref.run(SETTINGS_NAMED["reg"], prosrc, argtypes, lits)
        if r is not None and prosrc == "network_cmp" and r[-1].startswith("ok|"):
            if int(r[-1][3:]) != network_cmp_model(inet_fields(lits[0]), inet_fields(lits[1])):
                dropped[0] += 1
                return
        if r is not None:
            areas.setdefault("network", []).append(r)

    def valid(typ, lits, fn):
        out = []
        for l in lits:
            st, v = ref.conn.query("SELECT pg_input_is_valid({}, '{}')".format(sql_literal(l), typ))
            if st == "ok" and v in ("t", "true"):
                out.append(l)
        return out

    raw_inet = harvest_net(["inet"], "inet") + NET_EXTRA_INET
    raw_cidr = harvest_net(["inet"], "cidr") + NET_EXTRA_CIDR
    raw_mac = harvest_net(["macaddr"], "macaddr") + NET_EXTRA_MAC
    raw_mac8 = harvest_net(["macaddr8"], "macaddr8") + NET_EXTRA_MAC8
    # the inputs themselves, valid or not
    for l in dict.fromkeys(raw_inet + raw_cidr):
        case("inet_in", ["cstring"], [l])
        case("cidr_in", ["cstring"], [l])
    for l in dict.fromkeys(raw_mac + raw_mac8):
        case("macaddr_in", ["cstring"], [l])
        case("macaddr8_in", ["cstring"], [l])
    inets = valid("inet", list(dict.fromkeys(raw_inet + raw_cidr)), None)
    cidrs = valid("cidr", list(dict.fromkeys(raw_cidr + raw_inet)), None)
    macs = valid("macaddr", list(dict.fromkeys(raw_mac)), None)
    mac8s = valid("macaddr8", list(dict.fromkeys(raw_mac8 + raw_mac)), None)
    for v in inets:
        for f in ("inet_out", "network_host", "network_show", "inet_abbrev", "network_masklen", "network_family",
                  "network_broadcast", "network_network", "network_netmask", "network_hostmask", "inet_to_cidr",
                  "inetnot", "hashinet"):
            case(f, ["inet"], [v])
        case("hashinetextended", ["inet", "int8"], [v, "1"])
        for n in ("-1", "0", "8", "24", "31", "32", "33", "64", "128", "129"):
            case("inet_set_masklen", ["inet", "int4"], [v, n])
        for n in ("0", "1", "-1", "255", "256", "4294967295", "-4294967296", "9223372036854775807",
                  "-9223372036854775808", "1000000"):
            case("inetpl", ["inet", "int8"], [v, n])
            case("inetmi_int8", ["inet", "int8"], [v, n])
    for v in cidrs:
        for f in ("cidr_out", "cidr_abbrev"):
            case(f, ["cidr"], [v])
        for n in ("-1", "0", "8", "16", "24", "32", "33", "64", "128", "129"):
            case("cidr_set_masklen", ["cidr", "int4"], [v, n])
    pairs = inets[::max(1, len(inets) // 30)]
    for a in pairs:
        for b in pairs:
            for f in ("network_cmp", "network_lt", "network_eq", "network_sub", "network_subeq", "network_sup",
                      "network_supeq", "network_overlap", "inet_same_family", "inet_merge", "inetand", "inetor",
                      "inetmi", "network_smaller", "network_larger"):
                case(f, ["inet", "inet"], [a, b])
    for v in macs:
        for f in ("macaddr_out", "macaddr_not", "macaddr_trunc", "hashmacaddr", "macaddrtomacaddr8"):
            case(f, ["macaddr"], [v])
        case("hashmacaddrextended", ["macaddr", "int8"], [v, "7"])
        for w in macs:
            for f in ("macaddr_cmp", "macaddr_lt", "macaddr_eq", "macaddr_and", "macaddr_or"):
                case(f, ["macaddr", "macaddr"], [v, w])
    for v in mac8s:
        for f in ("macaddr8_out", "macaddr8_not", "macaddr8_trunc", "macaddr8_set7bit", "hashmacaddr8",
                  "macaddr8tomacaddr"):
            case(f, ["macaddr8"], [v])
        case("hashmacaddr8extended", ["macaddr8", "int8"], [v, "7"])
        for w in mac8s:
            for f in ("macaddr8_cmp", "macaddr8_lt", "macaddr8_and", "macaddr8_or"):
                case(f, ["macaddr8", "macaddr8"], [v, w])
    if dropped[0]:
        print("network: {} network_cmp cases whose glibc memcmp value the model does not reproduce left out"
              .format(dropped[0]), file=sys.stderr)


def edge_inputs():
    """Hand-written input literals beyond the regression tests'."""
    out = []
    dates = ["2000-02-29", "1900-02-29", "2100-02-29", "2004-02-29", "2001-02-29", "0000-01-01", "0001-01-01 BC",
             "4714-11-24 BC", "4714-11-23 BC", "5874897-12-31", "5874898-01-01", "J2451187", "J0", "J-1",
             "1999-01-08", "01/02/03", "1/2/3", "99-01-08", "08-Jan-99", "Jan-08-99", "99-Jan-08", "19990108",
             "990108", "1999.008", "January 8, 99 BC", "1999-01-08 BC", "08.01.1999", "18/1999/01", "2000-13-01",
             "2000-00-10", "2000-01-32", "2000-12-31 AD", "epoch", "infinity", "-infinity", "+infinity", "invalid",
             "Feb 30 2000", " 2000-01-01 ", "2000-01-01x", "2000-01-01 garbage", "1999 Jan 08", "Jan 08 1999 BC",
             "2147483647-01-01", "100000-01-01", "-1-01-01", "2000-W01", "2000-001", "1997.041", "y2000m1d1",
             "2000-01-01 00:00", "Sat Jan 01 2000", "2000-01-01T", "12-31-1999", "31-12-1999", "1999-12-31"]
    for d in dates:
        out.append(("date", d))
    times = ["00:00", "24:00", "24:00:00.000001", "23:59:59.9999995", "23:59:59.999999", "12:00 am", "12:00 pm",
             "0:00 am", "13:00 pm", "allballs", "04:05:06.789", "040506", "T040506", "04:05 PST", "04:05:06-08:00",
             "2003-04-12 04:05:06", "25:00", "12:60", "12:00:61", "12:00:60", "1:2:3", "12.5", "-1:00",
             "04:05:06.789+5:45", "11:59:59.99 PM", "midnight", "noon", "15:36:39 America/New_York",
             "2003-03-07 15:36:39 America/New_York", "15:36:39 UTC", "15:36:39 +02", "15:36:39 zulu",
             "15:36:39 MSK", "1:00 +16", "1:00 -15:59:59", "1:00 -16", "1:00+1559", "T23:59:59.999999"]
    for t in times:
        out.append(("time", t))
        out.append(("time with time zone", t))
        out.append(("time(0)", t))
        out.append(("time(3) with time zone", t))
    tss = ["2000-01-01 00:00", "1999-12-31 23:59:59.9999995", "294276-12-31 23:59:59.999999", "294277-01-01",
           "294276-12-31 23:59:59.9999995", "4714-11-24 00:00:00 BC", "4714-11-23 23:59:59 BC",
           "2020-03-08 02:30 America/Los_Angeles", "2020-03-08 02:30", "2020-11-01 01:30 America/Los_Angeles",
           "2020-11-01 01:30 PST", "2020-11-01 01:30 PDT", "2020-10-04 02:15 Australia/Lord_Howe",
           "2020-04-05 01:45 Australia/Lord_Howe", "2011-03-27 02:30 Europe/Moscow", "2014-10-26 01:30 Europe/Moscow",
           "2014-10-26 01:30 MSK", "1990-06-01 12:00 MSK", "2001-02-16 20:38:40 America/New_York",
           "2001-02-16 20:38:40+05:45", "2001-02-16T20:38:40Z", "2001-02-16T20:38:40.123456789Z",
           "20010216T203840", "2001-02-16 20:38:40 -08:00:15", "2001-02-16 20:38:40 +15:59:59",
           "2001-02-16 20:38:40 +16", "Fri Feb 16 20:38:40 2001 PST", "Fri Feb 16 20:38:40.12 2001 AEDT",
           "2001-02-16 20:38:40 ACDT", "2001-02-16 20:38:40 LHDT", "2001-02-16 20:38:40 foo", "J2451187 04:05-08:00",
           "epoch", "infinity", "-infinity", "1997-02-10 17:32:01 -0800", "Feb 10 17:32:01 1997 -0800",
           "1997-02-10 17:32:01 BC -0800", "2000-01-01 25:00", "2000-01-01 24:00:00", "2000-01-01 24:00:00.000001",
           "2000-02-30 12:00", "2000-01-01 12:00 EST5EDT", "2000-01-01 12:00 UTC+3", "2000-01-01 12:00 xyz/abc",
           "12/01/2000 12:00", "01.12.2000 12:00", "2000-12-01 12:00:00.5 pm", "2000-12-01 13:00 pm",
           "2000 12 01 12:00", "Dec 1 2000 12:00", "1 Dec 2000 12:00", "2000-12-01 12:00 america/new_york",
           "2000-12-01 12:00 Europe/London BST", "2000-12-01 12:00 z", "2000-12-01 12:00 +0530",
           "2000-12-01 12:00:00+05:30:00", "2000-12-01 12:00:60", "2000-12-01 12:00:59.9999999", "2000-12-01T12",
           "2000-12-01 T12:00", "y2000m12d1h12mm0s0", "2000-12-01 12:00 ago", "2000-12-01 allballs",
           "2000-12-01 12:00 DST", "2000-12-01 12:00 PST DST", "2000-12-01 12:00 BC", "0000-12-01 12:00"]
    for t in tss:
        out.append(("timestamp", t))
        out.append(("timestamp with time zone", t))
        out.append(("timestamp(0)", t))
        out.append(("timestamp(3) with time zone", t))
    ivs = ["0", "1", "1.5", "-1.5", "1 day", "@ 1 day ago", "1 day ago", "-1 day ago", "1 year 2 months 3 days",
           "1-2", "-1-2", "1-2 3 4:05:06", "-1-2 -3 -4:05:06", "+1-2 +3 +4:05:06", "3 4:05:06", "-3 4:05:06",
           "4:05:06.7", "-4:05:06.7", "4:05", "05.5", "P1Y2M3DT4H5M6.7S", "P1Y2M3W", "PT-1H", "P-1Y-2M",
           "P0001-02-03T04:05:06", "P0001-02", "PT", "P", "P1.5Y", "P1.5M", "P1.5W", "P1.5D", "PT1.5H",
           "P2147483647Y", "P2147483648D", "PT2562047788H", "PT2562047789H", "178000000 years", "178956971 years",
           "-178956971 years", "2147483647 months", "2147483648 months", "2147483647 days", "2147483648 days",
           "2562047788 hours", "2562047789 hours", "9223372036854775807 microseconds",
           "-9223372036854775808 microseconds", "153722867280 minutes", "9223372036854 seconds",
           "1 millennium 2 centuries 3 decades", "1 week", "1.5 weeks", "1.5 months", "1.5 years", "0.1 day",
           "1 hour 30", "1 hour 2 hour", "1 day 1 days", "infinity", "-infinity", "+infinity", "infinity ago",
           "1 day infinity", "garbage", "1 fortnight", "1:2:3:4", "1 2", "1 2 3", "1 day 2", "10 mins ago",
           "@ 1 year 2 mons -3 days 4 hours 5 mins 6.7 secs ago", "1 year -1 mon", "- 1 day", "-1 day +1 hour",
           "1 day -1 hour", "6 years 3 months 2 days 1 hour 5 seconds", "  1 day  ", "1 ms", "1.5 ms", "1 us",
           "0.000001 sec", "0.0000005 sec", "0.0000015 sec", "1e3 days", "1 day 00:00:00.5", "100 25:00",
           "2 1:02:03.456", "1 year 2 months 3 weeks 4 days", "1 yr 2 mon", "1 y 2 m 3 d", "1:", ":1", "-:1",
           "1.5:00", "1 2:03", "1-2 3", "1-13", "0-0 0 0:0:0", "-0-0 -0 -0:0:0", "1 century", "1 cent"]
    for v in ivs:
        out.append(("interval", v))
        for f in (" year", " month", " day", " hour", " minute", " second", " year to month", " day to hour",
                  " day to minute", " day to second", " hour to minute", " hour to second", " minute to second",
                  "(2)", " second(3)", " day to second(0)"):
            if v in ("1", "1.5", "-1.5", "1-2", "3 4:05:06", "4:05:06.7", "1 2", "1 2 3", "1 day 2", "1.5 ms",
                     "2 1:02:03.456", "1 day 00:00:00.5", "-3 4:05:06", "1:", "1 2:03", "100 25:00"):
                out.append(("interval" + f, v))
    return out


# ---------------------------------------------------------------- emission

# Interpreted runner budget per area (cases); the rest goes to datetime_heavy_<area>.txt.
LIGHT_MAX = 1800


def split_light(rows, light_max):
    """A deterministic subset of at most LIGHT_MAX cases that keeps every (prosrc, outcome kind) and every
    distinct error message; the remainder."""
    if len(rows) <= light_max:
        return rows, []
    keep = set()
    seen = set()
    for i, r in enumerate(rows):
        exp = r[-1]
        key = (r[1], exp.split("|")[0], exp.split("|")[5] if exp.startswith("err|") else "")
        if key not in seen:
            seen.add(key)
            keep.add(i)
    budget = max(0, light_max - len(keep))
    rest = [i for i in range(len(rows)) if i not in keep]
    if budget and rest:
        step = len(rest) / budget
        k = 0.0
        while int(k) < len(rest) and len(keep) < light_max:
            keep.add(rest[int(k)])
            k += step
    light = [r for i, r in enumerate(rows) if i in keep]
    heavy = [r for i, r in enumerate(rows) if i not in keep]
    return light, heavy


def write_data(path, settings, rows):
    used = sorted({int(r[0]) for r in rows})
    with open(path, "w", encoding="utf-8") as f:
        f.write("# GENERATED by tests/harness/tools/diff_datetime.py from a PostgreSQL 19.0 reference server; "
                "regenerate, do not edit.\n")
        for i in used:
            ds, ist, tz = settings[i]
            f.write("#settings {}\t{}\t{}\t{}\n".format(i, esc(ds), esc(ist), esc(tz)))
        for r in rows:
            f.write("\t".join(r) + "\n")


RUNNER = """@mode(host.scripted)

# GENERATED by tests/harness/tools/diff_datetime.py: runs data/{data} (cases from a PostgreSQL 19.0 reference
# server) through the function manager. Regenerate; do not edit. The native runner (tools/datetime/check) runs
# these and the heavy data files. Data format: tests/harness/tools/diff_datetime.py.

from debug.assert import (expectEq);
from backend.utils.error.elog import (PgError);
from backend.utils.fmgr.datum import (Datum, datumText, datumInterval, datumTimeTz, cstringArrayDatum);
from backend.utils.fmgr.fmgrapi import (FunctionCallInfo, ReturnSetInfo, InitFunctionCallInfoData, FunctionCallInvoke,
    setArg, setArgRef, setArgNull, SFRM_ValuePerCall, ExprEndResult);
from backend.utils.fmgr.fmgr import (fmgr_info, fmgr_internal_function);
from backend.utils.adt.datetypes import (Interval, TimeTzADT);
from backend.utils.adt.datetime_settings import (DateTimeSettings);
from backend.utils.adt.numeric import (Numeric, numeric_in, numeric_out);
from backend.utils.fmgr.datum import (datumNumeric, datumBytes);
from backend.utils.adt.network import (inet_in, cidr_in, network_show);
from backend.utils.adt.mac import (macaddr_in, macaddr_out);
from backend.utils.adt.mac8 import (macaddr8_in, macaddr8_out);
from backend.commands.variable import (datetimeSettings);

# The test runs from a temporary copy, so find the data through LOUPPATH (<repo>/source, tools/env.sh).
func dataText(name: string): string {{
    let lp = runtime.env("LOUPPATH") ?? "";
    for (root in lp.split(":")) {{
        try {{
            return runtime.fs().readText(root + "/../tests/unit/adt/data/" + name);
        }} catch (Exception as e) {{
            continue;
        }}
    }}
    return "";
}}

func unesc(s: string): string {{
    if (s.indexOf("\\\\") < 0) {{ return s; }}
    var out: list[string] = [];
    var i = 0;
    let n = s.length();
    while (i < n) {{
        let c = s.substring(i, i + 1);
        if (c == "\\\\" and i + 1 < n) {{
            let d = s.substring(i + 1, i + 2);
            if (d == "t") {{ out.push("\\t"); }} else if (d == "n") {{ out.push("\\n"); }} else {{ out.push(d); }}
            i = i + 2;
        }} else {{
            out.push(c);
            i = i + 1;
        }}
    }}
    return out.join("");
}}

func ints(s: string): list[int] {{
    var out: list[int] = [];
    for (p in s.split(",")) {{ out.push(p.toInt()); }}
    return out;
}}

## Fill argument i from its encoding; returns false for NULL.
func setOne(edits fc: FunctionCallInfo, i: int, a: string): bool {{
    if (a == "N") {{
        setArgNull(edits: fc, i);
        return false;
    }}
    let colon = a.indexOf(":");
    let tag = a.substring(0, colon);
    let v = a.substring(colon + 1, a.length());
    if (tag == "w") {{
        setArg(edits: fc, i, v.toInt());
    }} else if (tag == "iv") {{
        let f = ints(v);
        setArgRef(edits: fc, i, Datum.Interval(Interval(time = f[0], day = f[1], month = f[2])));
    }} else if (tag == "tz") {{
        let f = ints(v);
        setArgRef(edits: fc, i, Datum.TimeTz(TimeTzADT(time = f[0], zone = f[1])));
    }} else if (tag == "inet" or tag == "cidr" or tag == "macaddr" or tag == "macaddr8") {{
        let r = if (tag == "inet") {{ inet_in(unesc(v)) }} else if (tag == "cidr") {{ cidr_in(unesc(v)) }}
            else if (tag == "macaddr") {{ macaddr_in(unesc(v)) }} else {{ macaddr8_in(unesc(v)) }};
        match r {{
            Ok(b) => {{ setArgRef(edits: fc, i, Datum.Bytes(b)); }}
            Err(e) => {{ throw PgError(e); }}
        }}
    }} else if (tag == "nm") {{
        match numeric_in(unesc(v), 0, -1) {{
            Ok(n) => {{ setArgRef(edits: fc, i, Datum.Numeric(n)); }}
            Err(e) => {{ throw PgError(e); }}
        }}
    }} else if (tag == "ta") {{
        var elems: list[string] = [];
        if (v != "") {{ elems = v.split(","); }}
        setArgRef(edits: fc, i, cstringArrayDatum(elems));
    }} else {{
        setArgRef(edits: fc, i, Datum.Text(unesc(v)));
    }}
    return true;
}}

func render(fc: FunctionCallInfo, w: int, kind: string): string {{
    if (fc.isnull) {{ return "null"; }}
    if (kind == "b") {{
        if (w != 0) {{ return "t"; }}
        return "f";
    }}
    if (kind == "iv") {{
        let v = datumInterval(fc.result);
        return v.time.to_string() + "," + v.day.to_string() + "," + v.month.to_string();
    }}
    if (kind == "tz") {{
        let v = datumTimeTz(fc.result);
        return v.time.to_string() + "," + v.zone.to_string();
    }}
    if (kind == "s") {{ return datumText(fc.result); }}
    if (kind == "n") {{ return numeric_out(datumNumeric(fc.result)); }}
    if (kind == "ns") {{ return network_show(datumBytes(fc.result)); }}
    if (kind == "m6") {{ return macaddr_out(datumBytes(fc.result)); }}
    if (kind == "m8") {{ return macaddr8_out(datumBytes(fc.result)); }}
    return w.to_string();
}}

## One case's outcome in the data file's encoding.
func runCase(settings: DateTimeSettings, prosrc: string, kind: string, args: list[string]): string {{
    try {{
        let f = fmgr_info(fmgr_internal_function(prosrc));
        let isSet = kind.startsWith("set:");
        var rsi = ReturnSetInfo(SFRM_ValuePerCall);
        var fc = InitFunctionCallInfoData(f, args.length(), 0, None, None);
        if (isSet) {{ fc = InitFunctionCallInfoData(f, args.length(), 0, None, Some(rsi)); }}
        safe {{ fc.setDateTimeSettings(Some(settings)); }}
        var anyNull = false;
        for (var i = 0; i < args.length(); i = i + 1) {{
            if (not setOne(edits: fc, i, args[i])) {{ anyNull = true; }}
        }}
        if (anyNull and f.fn_strict) {{ return "null"; }}
        if (isSet) {{
            let ek = kind.substring(4, kind.length());
            var vals: list[string] = [];
            var guard = 0;
            while (guard < 100000) {{
                let w = FunctionCallInvoke(edits: fc);
                if (rsi.isDone == ExprEndResult) {{ break; }}
                vals.push(render(fc, w, ek));
                guard = guard + 1;
            }}
            return "ok|" + vals.join(",");
        }}
        let w = FunctionCallInvoke(edits: fc);
        if (fc.isnull) {{ return "null"; }}
        return "ok|" + render(fc, w, kind);
    }} catch (PgError as ex) {{
        let e = ex.edata;
        return "err|" + e.sqlstate + "|" + e.file + "|" + e.line.to_string() + "|" + e.routine + "|" + e.message
            + "|" + e.detail + "|" + e.hint;
    }} catch (Exception as ex) {{
        return "exception|" + ex.message;
    }}
}}

## Run every case of data file `name`; returns the mismatches (at most `show` of them described).
func runFile(name: string, show: int): string {{
    let text = dataText(name);
    if (text == "") {{ return name + ": data file not found"; }}
    var settings: list[DateTimeSettings] = [];
    var settingsIdx: list[int] = [];
    var bad = 0;
    var n = 0;
    var report: list[string] = [];
    var lineno = 0;
    for (line in text.split("\\n")) {{
        lineno = lineno + 1;
        if (line == "") {{ continue; }}
        if (line.startsWith("#settings ")) {{
            let p = line.substring(10, line.length()).split("\\t");
            settingsIdx.push(p[0].toInt());
            settings.push(datetimeSettings(unesc(p[1]), unesc(p[2]), unesc(p[3])));
            continue;
        }}
        if (line.startsWith("#")) {{ continue; }}
        let p = line.split("\\t");
        var s = settings[0];
        let want = p[0].toInt();
        for (var k = 0; k < settingsIdx.length(); k = k + 1) {{
            if (settingsIdx[k] == want) {{ s = settings[k]; }}
        }}
        var args: list[string] = [];
        var j = 3;
        while (p[j] != "=") {{
            args.push(p[j]);
            j = j + 1;
        }}
        let expected = unesc(p[j + 1]);
        n = n + 1;
        let got = runCase(s, p[1], p[2], args);
        if (got != expected) {{
            bad = bad + 1;
            if (report.length() < show) {{
                report.push("[" + name + ":" + lineno.to_string() + " " + p[1] + "(" + args.join(", ") + ") want " + expected
                    + " got " + got + "]");
            }}
        }}
    }}
    if (bad == 0) {{ return ""; }}
    return bad.to_string() + " of " + n.to_string() + " cases differ in " + name + ": " + report.join(" ");
}}
"""


def emit_runner(outdir, area):
    data = "datetime_{}.txt".format(area)
    text = RUNNER.format(data=data)
    text += "\nfunc test_datetime_{}() {{\n    expectEq(runFile(\"{}\", 25), \"\", \"{}\");\n}}\n".format(area, data, area)
    path = os.path.join(outdir, "generated_datetime_{}_test.lpscr".format(area))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=55120)
    ap.add_argument("--user", default=getpass.getuser())
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--emit", metavar="DIR", help="write DIR/data/datetime_*.txt and DIR/generated_datetime_*_test.lpscr")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--light-max", type=int, default=LIGHT_MAX,
                    help="cases per area for the interpreted runners (default %(default)s); the rest are native-only")
    ap.add_argument("--areas", help="comma-separated areas to regenerate (e.g. fromchar); the other areas' files "
                    "are left as they are")
    ap.add_argument("--runners-only", action="store_true",
                    help="with --emit: rewrite the runners for the data files already in DIR/data (no server needed)")
    opts = ap.parse_args()
    if opts.runners_only:
        datadir = os.path.join(opts.emit, "data")
        for name in sorted(os.listdir(datadir)):
            m = re.fullmatch(r"datetime_(?!heavy_)(\w+)\.txt", name)
            if m:
                print("wrote " + emit_runner(opts.emit, m.group(1)), file=sys.stderr)
        return 0
    ref = Ref(Conn(opts.host, opts.port, opts.user, opts.database))
    areas = {}
    only = set(opts.areas.split(",")) if opts.areas else None
    if only is None or only - {"fromchar", "extract", "tochar", "numfmt", "network"}:
        corpus(ref, areas)
    if only is None or "fromchar" in only:
        corpus_fromchar(ref, areas)
    if only is None or only & {"extract", "tochar", "numfmt"}:
        corpus_tochar(ref, areas)
    if only is None or "network" in only:
        corpus_network(ref, areas)
    if only is not None:
        areas = {k: v for k, v in areas.items() if k in only}
    total = sum(len(v) for v in areas.values())
    print("{} cases in {} areas, {} settings".format(total, len(areas), len(ref.settings)), file=sys.stderr)
    if not opts.quiet:
        for area, rows in sorted(areas.items()):
            for r in rows:
                print(area + "\t" + "\t".join(r))
    if opts.emit:
        datadir = os.path.join(opts.emit, "data")
        os.makedirs(datadir, exist_ok=True)
        def mine(area):
            return only is None or area in only
        for old in os.listdir(datadir):
            m = re.fullmatch(r"datetime_(?:heavy_)?(\w+)\.txt", old)
            if m and mine(m.group(1)):
                os.remove(os.path.join(datadir, old))
        for old in os.listdir(opts.emit):
            m = re.fullmatch(r"generated_datetime_(\w+)_test\.lpscr", old)
            if m and mine(m.group(1)):
                os.remove(os.path.join(opts.emit, old))
        for area, rows in sorted(areas.items()):
            light, heavy = split_light(rows, opts.light_max)
            write_data(os.path.join(datadir, "datetime_{}.txt".format(area)), ref.settings, light)
            emit_runner(opts.emit, area)
            msg = "{}: {} interpreted".format(area, len(light))
            if heavy:
                write_data(os.path.join(datadir, "datetime_heavy_{}.txt".format(area)), ref.settings, heavy)
                msg += ", {} native-only".format(len(heavy))
            print(msg, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
