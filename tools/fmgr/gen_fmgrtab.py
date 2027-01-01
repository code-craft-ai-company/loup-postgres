#!/usr/bin/env python3
"""
Generate the function manager's table of built-in functions: the port of upstream's
src/backend/utils/Gen_fmgrtab.pl (fmgrtab.c, fmgroids.h). Stdlib only; run with `python3 -I`.

Inputs: upstream PostgreSQL 19.0's pg_proc.dat and pg_type.dat (read through tools/catalog's model), and the
signatures of the Loup ADT modules that implement pg_proc.prosrc names (source/backend/utils/adt/*.loup).

Outputs (all under source/backend/utils/):
  fmgr/fmgrtab_<family>.loup  one adapter per implemented prosrc, in the fmgr calling convention
                              (backend.utils.fmgr.fmgrapi): it reads the arguments out of the
                              FunctionCallInfo's lanes, calls the ADT function, and stores its result
  fmgr/fmgrtab.loup           fmgr_builtins: every internal-language, non-aggregate pg_proc entry (OID,
                              nargs, strict, retset, prosrc) with its adapter, or none yet; the OID index
  fmgr/fmgrtypes.loup         the bootstrap types' I/O and storage data (typinput, typoutput, typlen, typbyval,
                              typalign, typdelim, typarray, ...) and their default opclasses' functions
  fmgroids.loup               F_<PRONAME>[_<ARGTYPES>] constants, named and numbered as fmgroids.h

An ADT function is taken when its name is the prosrc of an internal pg_proc entry and its Loup signature
maps onto that entry's SQL argument and result types (the table in ARG / RET below). A `bytes` parameter named
`buf` for an SQL `internal` argument is a binary receive function's message (upstream's StringInfo), passed as
Datum.Bytes. A parameter named
`collid` receives the call's collation, one named `dts` (a DateTimeSettings) the session's date/time
settings, one named `sess` (an FmgrSession) the session's catalogs and search path, an int named `byteaOutput`
the bytea_output setting, an int named `maxStackDepth` the max_stack_depth setting in kB (the json family's
parsers); a trailing `list[Option[string]]` the VARIADIC "any" arguments as text. In BIND_BYTES_FAMILIES a
`bytes` argument is bound by matching the argument in place (no copy of a large jsonb value). A function declared `(edits fc: FunctionCallInfo): int` is already in the fmgr convention (the
set-returning functions are) and is used as is.

    python3 -I tools/fmgr/gen_fmgrtab.py              # rewrite the generated modules
    python3 -I tools/fmgr/gen_fmgrtab.py --check      # exit 1 if any generated module is out of date
    python3 -I tools/fmgr/gen_fmgrtab.py --report     # implemented / missing pg_proc entries by type
    python3 -I tools/fmgr/gen_fmgrtab.py --verify-fmgroids [fmgroids.h]
                                                      # compare F_* with the reference build's fmgroids.h

Adding a type family (e.g. numeric, E09.3): add its ADT modules to FAMILIES, and, if it has a new Loup value
type, a Datum variant in source/backend/utils/fmgr/datum.loup plus its rows in ARG / RET / COMPAT below.
"""
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "catalog"))
import catalog_model as cm  # noqa: E402

UTILS = os.path.join(ROOT, "source", "backend", "utils")
ADT = os.path.join(UTILS, "adt")
FMGR = os.path.join(UTILS, "fmgr")

# family -> the ADT modules whose functions its adapter module wraps (first module wins on a duplicate name)
FAMILIES = [
    ("int", ["bool", "int", "int8", "oid", "oid8", "xid", "pg_lsn", "backend.access.transam.xlogfuncs"]),
    ("float", ["float", "pseudorandomfuncs"]),
    ("text", ["varlena", "varlena_variadic", "varchar", "name", "char", "oracle_compat", "quote", "cryptohashfuncs", "version",
              "backend.utils.mb.mbutils_sql", "pseudotypes", "ascii"]),
    ("numeric", ["numeric", "cash", "formatting_num"]),
    ("datetime", ["date", "timestamp", "formatting", "datetime_zones"]),
    # arrays (E09.10); a module name with dots is a module path under source/ (upstream's file is elsewhere)
    ("array", ["arrayfuncs", "arrayfuncs_binary", "array_userfuncs", "array_agg_parallel", "backend.access.nbtree.nbtcompare", "backend.access.hash.hashfunc"]),
    ("reg", ["regproc", "partitionfuncs", "enum_funcs", "domains", "acl_funcs", "ruleutils_fmgr", "sequence_fmgr", "direct_calls",
             "backend.catalog.pg_publication", "backend.foreign.foreign", "backend.postmaster.autovacuum_scores",
             "backend.catalog.objectaddress", "backend.catalog.objectaddress_identity", "amutils", "misc_catalog", "mcxtfuncs", "pg_upgrade_support", "backend.libpq.be_fsstubs",
             "dbsize", "dbsize_database", "collation_version", "backend.catalog.catalog_funcs", "xid8funcs", "tablespace_funcs", "tid_fmgr", "genfile", "hbafuncs",
             "backend.utils.misc.pg_controldata", "backend.utils.misc.pg_config",
             "pgstatfuncs", "pgstatfuncs_activity", "visibility", "backend.replication.stat_funcs",
             "backend.utils.activity.wait_event_funcs", "backend.libpq.port_info",
             "backend.access.transam.commit_ts", "backend.access.transam.rmgr", "backend.backup.walsummary",
             "backend.commands.extension_fmgr", "backend.replication.slotfuncs",
             "backend.replication.logical.logicalfuncs", "backend.replication.logical.origin",
             "backend.access.transam.snapshot_funcs"]),
    ("bytea", ["typmodin", "bytea", "brin_summary", "encode", "varbit", "uuid", "tid"]),
    # regular expressions, SIMILAR TO and LIKE (E09.6)
    ("regex", ["regexp", "like"]),
    # aggregate support functions (transition, final, inverse, combine)
    ("agg", ["float_agg", "numeric_agg", "aggstate", "orderedsetaggs", "interval_agg"]),
    # json and jsonb (E09.15)
    ("json", ["json", "jsonb", "jsonb_op", "jsonfuncs", "jsonfuncs_populate"]),
    # jsonpath (E09.16)
    ("jsonpath", ["jsonpath", "jsonpath_exec"]),
    # range and multirange types
    ("range", ["rangetypes", "multirangetypes", "misc", "pseudotypes_dummy"]),
    # the geometric types (geo_ops.c, geo_selfuncs.c, the index-free part of geo_spgist.c)
    ("geo", ["geo_ops", "geo_selfuncs", "geo_spgist"]),
    # network types (E09.13)
    ("network", ["network", "mac", "mac8"]),
    # composite values (rowtypes.c) and the functions on configuration parameters (guc_funcs.c)
    ("record", ["rowtypes", "rowtypes_image", "backend.utils.misc.guc_fmgr", "backend.commands.prepare_fmgr", "backend.utils.mmgr.portalmem_fmgr", "lockfuncs", "multixactfuncs",
        "backend.storage.ipc.signalfuncs",
        "backend.access.transam.twophase_state",
        "backend.commands.asynccmds",
        "backend.commands.event_trigger_state"]),
    # full text search (tsvector.c, tsquery*.c, tsvector_op.c, tsrank.c, src/backend/tsearch)
    ("tsearch", ["tsvector", "tsquery", "tsvector_op", "tsquery_op", "tsrank", "tsquery_rewrite",
        "backend.tsearch.to_tsany", "backend.tsearch.wparser", "backend.tsearch.ts_stat"]),
    # the xml type (xml.c)
    ("xml", ["xml", "xml_xpath", "xmlmap"]),
    # extended statistics: pg_ndistinct, pg_dependencies, pg_mcv_list (pg_ndistinct.c, pg_dependencies.c, mcv.c);
    # statistics import (relation_stats.c, attribute_stats.c, extended_stats_funcs.c)
    ("statistics", ["pg_ndistinct", "pg_dependencies", "backend.statistics.mcv",
        "backend.statistics.stat_import_fmgr"]),
]

# families whose `bytes` arguments are bound with an inline `match` on the argument's Datum instead of
# datumBytes(): natively, a `bytes` value returned out of a match is copied (status/loup-asks/
# native-bytes-copied-on-store.md), and a jsonb can be large
BIND_BYTES_FAMILIES = {"json", "jsonpath"}

# family -> extra fmgrapi helpers its adapters call (parameter conventions below)
FAMILY_FMGRAPI_EXTRA = {
    "datetime": ["fcDateTimeSettings"],
    "text": ["fcSession"],
    "xml": ["fcSession"],
    "reg": ["fcSession"],
    "bytea": ["fcDateTimeSettings", "fcByteaOutput", "fcSession"],
    "json": ["fcMaxStackDepth", "fmgrInternalError"],
    "jsonpath": ["fmgrInternalError"],
    "tsearch": ["fcSession", "fcMaxStackDepth"],
}

# Loup parameter type -> expression reading SQL argument {i} out of `fc`
ARG = {
    "int": "fc.args[{i}]",
    "bool": "fc.args[{i}] != 0",
    "float": "bits_to_double(fc.args[{i}])",
    "float32": "bits_to_float(fc.args[{i}])",
    "string": "datumText(fc.argref[{i}])",
    "bytes": "datumBytes(fc.argref[{i}])",
    "Option[string]": "argOptText(fc, {i})",
    "Option[int]": "argOptWord(fc, {i})",
    "Option[Numeric]": "argOptNumeric(fc, {i})",
    "list[int]": "datumIntArray(fc.argref[{i}])",
    "list[string]": "datumTextArray(fc.argref[{i}])",
    "Numeric": "datumNumeric(fc.argref[{i}])",
    "Interval": "datumInterval(fc.argref[{i}])",
    "TimeTzADT": "datumTimeTz(fc.argref[{i}])",
}

# the vector types, whose arguments are checked (check_valid_oidvector), and their element types
VECTOR_ELEMS = {"oidvector": 26, "int2vector": 21}

# Loup result type -> statements returning value {v} from the adapter
RET = {
    "int": ["return {v};"],
    "bool": ["return BoolGetDatum({v});"],
    "float": ["return double_to_bits({v});"],
    "float32": ["return float_to_bits({v});"],
    "string": ["safe {{ fc.setResult(Datum.Text({v})); }}", "return 0;"],
    "bytes": ["safe {{ fc.setResult(Datum.Bytes({v})); }}", "return 0;"],
    # {elem} / {lb}: the element type and lower bound of the SQL result type (int2vector / oidvector: 0)
    "list[int]": ["safe {{ fc.setResult(intArrayDatum({v}, {elem}, {lb})); }}", "return 0;"],
    "list[string]": ["safe {{ fc.setResult(textArrayDatum({v}, {elem})); }}", "return 0;"],
    "Numeric": ["safe {{ fc.setResult(Datum.Numeric({v})); }}", "return 0;"],
    "Interval": ["safe {{ fc.setResult(Datum.Interval({v})); }}", "return 0;"],
    "TimeTzADT": ["safe {{ fc.setResult(Datum.TimeTz({v})); }}", "return 0;"],
}

# SQL types a string / int-array / text-array Loup value stands for
STRING_TYPES = {"text", "varchar", "bpchar", "name", "cstring", "unknown", "json", "xml", "refcursor", "pg_node_tree",
                # aclitem: its function-manager form (source/backend/utils/adt/aclitem_codec.loup)
                "aclitem",
                # the extended statistics kinds: their stored text (backend/statistics/extstats_data.loup)
                "pg_ndistinct", "pg_dependencies", "pg_mcv_list"}
# (a plain list stands for an array only where NULL elements and dimensions cannot occur)
# SQL types a `bytes` Loup value stands for: bytea; bit and varbit (upstream's VarBit without the varlena header:
# the int32 bit length, little-endian, then the bits); uuid (its 16 bytes); tid (its 6 bytes);
# jsonb (upstream's Jsonb without the varlena header: the root container); jsonpath (upstream's JsonPath without
# the varlena header: the uint32 header, then the flattened items); the geometric types (their structs, path and
# polygon without the varlena header: source/backend/utils/adt/geo_decls.loup); inet and cidr (upstream's
# inet_struct: family, bits, the 4 or 16 address bytes), macaddr (6 bytes) and macaddr8 (8 bytes); tsvector,
# tsquery and gtsvector (upstream's structs without the varlena header: source/backend/utils/adt/tsvector.loup,
# ts_type.loup)
BYTES_TYPES = {"bytea", "bit", "varbit", "uuid", "jsonb", "tid", "jsonpath",
               "point", "lseg", "path", "box", "polygon", "line", "circle", "inet", "cidr", "macaddr", "macaddr8",
               "tsvector", "tsquery", "gtsvector",
               # upstream's pg_snapshot struct without the varlena header (source/backend/utils/adt/xid8funcs.loup)
               "pg_snapshot", "txid_snapshot",
               # BRIN's stored summaries without the varlena header (source/backend/utils/adt/brin_summary.loup)
               "pg_brin_bloom_summary", "pg_brin_minmax_multi_summary"}
INTARRAY_TYPES = {"int2vector", "oidvector", "_int2", "_int4", "_int8", "_oid"}
TEXTARRAY_TYPES = {"_cstring", "_text", "_name"}
PSEUDO_ANY = {"any", "anyelement", "internal"}


def upstream_dir():
    """third_party/postgresql-19.0 of this checkout, or of the main checkout when this is a git worktree."""
    here = os.path.join(ROOT, "third_party", "postgresql-19.0")
    if os.path.isdir(here):
        return here
    common = subprocess.run(["git", "-C", ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            capture_output=True, text=True).stdout.strip()
    return os.path.join(os.path.dirname(common), "third_party", "postgresql-19.0")


def reference_fmgroids():
    rel = os.path.join("third_party", "pg-ref-build", "src", "backend", "utils", "fmgroids.h")
    here = os.path.join(ROOT, rel)
    if os.path.exists(here):
        return here
    return os.path.join(os.path.dirname(os.path.dirname(upstream_dir())), rel)


def load_catalog(name):
    inc = os.path.join(upstream_dir(), "src", "include", "catalog")
    schema = cm.parse_header(os.path.join(inc, name + ".h"))["columns"]
    return cm.parse_data(os.path.join(inc, name + ".dat"), schema)


# ---------------------------------------------------------------------------------------------- catalogs

class TypeInfo:
    def __init__(self, row, proc_oid_by_name):
        self.oid = int(row["oid"])
        self.name = row["typname"]
        byval = row["typbyval"]
        self.byval = byval == "t" or byval == "FLOAT8PASSBYVAL"
        typlen = row["typlen"]
        self.typlen = {"NAMEDATALEN": 64, "SIZEOF_POINTER": 8}.get(typlen)
        if self.typlen is None:
            self.typlen = int(typlen)
        self.typtype = row["typtype"]
        self.category = row["typcategory"]
        self.preferred = row.get("typispreferred", "f") == "t"
        self.elem_name = row.get("typelem") or "0"
        self.align = row.get("typalign") or "i"
        self.delim = row.get("typdelim") or ","
        self.array_name = row.get("typarray") or "0"
        self.array = 0
        # lookup_type_cache: the default btree opclass's comparison function and equality operator's
        # function, the default hash opclass's hash functions (0: none)
        self.cmpproc = 0
        self.eqproc = 0
        self.hashproc = 0
        self.hashextproc = 0
        self.input = proc_oid_by_name.get(row["typinput"], 0)
        self.output = proc_oid_by_name.get(row["typoutput"], 0)
        self.receive = proc_oid_by_name.get(row.get("typreceive", "-"), 0)
        self.send = proc_oid_by_name.get(row.get("typsend", "-"), 0)
        self.storage = row.get("typstorage") or "p"
        self.elem = 0


class Proc:
    def __init__(self, row):
        self.oid = int(row["oid"])
        self.name = row["proname"]
        self.lang = row.get("prolang", "internal")
        self.kind = row.get("prokind", "f")
        self.strict = row.get("proisstrict", "t") == "t"
        self.retset = row.get("proretset", "f") == "t"
        self.args = row.get("proargtypes", "")
        self.argtypes = cm.perl_split_ws(self.args) if self.args else []
        self.nargs = len(self.argtypes)
        self.rettype = row["prorettype"]
        self.variadic = row.get("provariadic", "0")
        self.prosrc = row.get("prosrc") or self.name


def catalogs():
    procs = [Proc(r) for r in load_catalog("pg_proc")]
    by_name = {}
    for p in procs:
        by_name.setdefault(p.name, []).append(p.oid)
    proc_oid_by_name = {name: oids[0] for name, oids in by_name.items() if len(oids) == 1}
    types = [TypeInfo(r, proc_oid_by_name) for r in load_catalog("pg_type")]
    by_typname = {t.name: t for t in types}
    for t in types:
        if t.elem_name != "0":
            t.elem = by_typname[t.elem_name].oid
        if t.array_name != "0":
            t.array = by_typname[t.array_name].oid
    type_cache(procs, types)
    return procs, types, by_typname


def proc_ref(ref, procs_by_name):
    """The OID of a regproc / regprocedure reference of the .dat files ('int4eq', 'hashint4(int4)')."""
    m = re.fullmatch(r"(\w+)\((.*)\)", ref)
    if m is None:
        return procs_by_name[ref][0].oid
    args = [a.strip() for a in m.group(2).split(",") if a.strip()]
    for p in procs_by_name[m.group(1)]:
        if p.argtypes == args:
            return p.oid
    raise KeyError(ref)


def type_cache(procs, types):
    """Fill each type's lookup_type_cache data (typcache.c): the default btree and hash opclasses for the type,
    or for the one type it is binary-coercible to (GetDefaultOpClass: varchar uses text's)."""
    procs_by_name = {}
    for p in procs:
        procs_by_name.setdefault(p.name, []).append(p)
    opclasses = load_catalog("pg_opclass")
    amprocs = load_catalog("pg_amproc")
    amops = load_catalog("pg_amop")
    oprcode = {}
    for o in load_catalog("pg_operator"):
        oprcode["{}({},{})".format(o["oprname"], o["oprleft"], o["oprright"])] = o["oprcode"]
    binary = {}
    for c in load_catalog("pg_cast"):
        if c["castmethod"] == "b":
            binary.setdefault(c["castsource"], []).append(c["casttarget"])

    preferred = {t.name for t in types if t.preferred}

    def default_opclass(method, t):
        def exact(name):
            for oc in opclasses:
                if oc["opcmethod"] == method and oc["opcintype"] == name and oc["opcdefault"] == "t":
                    return oc
            return None
        oc = exact(t.name)
        if oc is not None:
            return oc
        if t.elem_name != "0" and t.typlen == -1:
            # a true array type: the polymorphic anyarray opclass (array_ops)
            return exact("anyarray")
        if t.typtype == "r":
            return exact("anyrange")
        if t.typtype == "m":
            return exact("anymultirange")
        found = [x for x in (exact(n) for n in binary.get(t.name, [])) if x is not None]
        if len(found) > 1:
            # GetDefaultOpClass: of several binary-coercible candidates, the preferred type's
            found = [x for x in found if x["opcintype"] in preferred]
        return found[0] if len(found) == 1 else None

    def amproc(family, t, num):
        for r in amprocs:
            if (r["amprocfamily"] == family and r["amproclefttype"] == t and r["amprocrighttype"] == t
                    and r["amprocnum"] == str(num)):
                return proc_ref(r["amproc"], procs_by_name)
        return 0

    def eq_of(family, it, strategy):
        for r in amops:
            if (r["amopfamily"] == family and r["amoplefttype"] == it and r["amoprighttype"] == it
                    and r["amopstrategy"] == strategy):
                return proc_ref(oprcode[r["amopopr"]], procs_by_name)
        return 0

    for t in types:
        # pseudo-types have no opclasses, but for record (record_ops) and record[] (array_ops), which
        # lookup_type_cache finds as for any other type (SEARCH / CYCLE columns, UNION of records)
        if t.typtype == "p" and t.name not in ("record", "_record"):
            continue
        bt = default_opclass("btree", t)
        if bt is not None:
            t.cmpproc = amproc(bt["opcfamily"], bt["opcintype"], 1)
            t.eqproc = eq_of(bt["opcfamily"], bt["opcintype"], "3")
        h = default_opclass("hash", t)
        if h is not None:
            t.hashproc = amproc(h["opcfamily"], h["opcintype"], 1)
            t.hashextproc = amproc(h["opcfamily"], h["opcintype"], 2)
            if t.eqproc == 0:
                t.eqproc = eq_of(h["opcfamily"], h["opcintype"], "1")


# ---------------------------------------------------------------------------------------------- Loup side

SIG = re.compile(r"^pub (?:safe )?func (\w+)\(([^)]*)\): ([^{]+?)\s*\{", re.M)


def module_file(module):
    """The source file of an ADT module (`varlena`) or of a module path under source/ (`backend.access.hash.hashfunc`)."""
    if "." in module:
        return os.path.join(ROOT, "source", *module.split(".")) + ".loup"
    return os.path.join(ADT, module + ".loup")


def module_import(module):
    return module if "." in module else "backend.utils.adt." + module


def module_functions(module):
    """name -> (params [(name, type)], return type) of the module's `pub func`s."""
    text = open(module_file(module), encoding="utf-8").read()
    out = {}
    for m in SIG.finditer(text):
        name, params, ret = m.group(1), m.group(2), m.group(3).strip()
        ps = []
        for p in split_params(params):
            pname, ptype = p.split(":", 1)
            ps.append((pname.strip(), ptype.strip()))
        out.setdefault(name, (ps, ret))
    return out


def split_params(params):
    parts, depth, cur = [], 0, ""
    for ch in params:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if ch == "," and depth == 0:
            if cur.strip():
                parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def result_inner(ret):
    m = re.fullmatch(r"Result\[(.+), ErrorData\]", ret)
    return m.group(1) if m else None


def option_inner(t):
    m = re.fullmatch(r"Option\[(.+)\]", t)
    return m.group(1) if m else None


def compatible(loup_type, sqltype, types):
    """Can a Loup value of `loup_type` stand for an SQL value of type `sqltype` (a type name)?"""
    t = types.get(sqltype)
    if loup_type in ("int", "bool", "float", "float32") and sqltype in PSEUDO_ANY:
        return True
    if t is None:
        return False
    if loup_type == "Option[int]":
        loup_type = "int"
    if loup_type == "Option[Numeric]":
        loup_type = "Numeric"
    if loup_type == "int":
        return t.byval and sqltype not in ("bool", "float4", "float8")
    if loup_type == "bool":
        return sqltype == "bool"
    if loup_type == "float":
        return sqltype == "float8"
    if loup_type == "float32":
        return sqltype == "float4"
    if loup_type in ("string", "Option[string]"):
        return sqltype in STRING_TYPES
    if loup_type == "bytes":
        return sqltype in BYTES_TYPES
    if loup_type == "list[int]":
        return sqltype in INTARRAY_TYPES
    if loup_type == "list[string]":
        return sqltype in TEXTARRAY_TYPES
    if loup_type == "Numeric":
        return sqltype == "numeric"
    if loup_type == "Interval":
        return sqltype == "interval"
    if loup_type == "TimeTzADT":
        return sqltype == "timetz"
    return False


def plan(proc, fn, types, family=None):
    """The adapter body for `proc` implemented by Loup function `fn` = (name, params, ret), or a reason
    string why the signature does not fit."""
    name, params, ret = fn
    bound_bytes = []
    if len(params) == 1 and params[0] == ("edits fc", "FunctionCallInfo") and ret == "int":
        return ("native", None)
    if proc.retset:
        return "set-returning function not in the fmgr convention"
    args = []
    i = 0
    for k, (pname, ptype) in enumerate(params):
        if pname == "collid" and ptype == "int":
            args.append("fc.fncollation")
            continue
        if pname == "dts" and ptype == "DateTimeSettings":
            # the session's DateStyle, IntervalStyle, TimeZone, ... (date/time functions)
            args.append("fcDateTimeSettings(fc)")
            continue
        if pname == "sess" and ptype == "FmgrSession":
            # the session's catalogs and search path (the reg* types)
            args.append("fcSession(fc)")
            continue
        if pname == "byteaOutput" and ptype == "int":
            # the bytea_output setting (byteaout)
            args.append("fcByteaOutput(fc)")
            continue
        if pname == "maxStackDepth" and ptype == "int":
            # the max_stack_depth setting in kB (the json parsers' check_stack_depth)
            args.append("fcMaxStackDepth(fc)")
            continue
        if ptype == "list[Option[string]]" and k == len(params) - 1:
            if proc.variadic != "any":
                return "variadic list parameter but provariadic is %s" % proc.variadic
            args.append("variadicTexts(fc, {})".format(i))
            i = proc.nargs
            continue
        if ptype not in ARG:
            return "parameter type %s" % ptype
        if pname == "buf" and ptype == "bytes" and i < proc.nargs and proc.argtypes[i] == "internal":
            # a binary receive function (typreceive): the message bytes (upstream's StringInfo) as Datum.Bytes
            args.append(ARG[ptype].format(i=i))
            i += 1
            continue
        if i >= proc.nargs:
            return "more parameters than pg_proc arguments"
        if not compatible(ptype, proc.argtypes[i], types):
            return "parameter %d: %s for SQL %s" % (i + 1, ptype, proc.argtypes[i])
        if ptype == "bytes" and family in BIND_BYTES_FAMILIES:
            args.append("b{}".format(i))
            bound_bytes.append(i)
        else:
            sqltype = proc.argtypes[i] if i < len(proc.argtypes) else None
            if ptype == "list[int]" and sqltype in VECTOR_ELEMS:
                args.append("datumVector(fc.argref[{}], {})".format(i, VECTOR_ELEMS[sqltype]))
            elif ptype == "list[string]" and sqltype == "_cstring":
                args.append("datumTypmodArray(fc.argref[{}])".format(i))
            else:
                args.append(ARG[ptype].format(i=i))
        i += 1
    call = "{}({})".format(name, ", ".join(args))
    inner = result_inner(ret)
    value_type = inner if inner is not None else ret
    opt = option_inner(value_type)
    base = opt if opt is not None else value_type
    if base not in RET:
        return "result type %s" % ret
    if not compatible(base, proc.rettype, types) and not (base == "int" and proc.rettype == "void"):
        return "result: %s for SQL %s" % (base, proc.rettype)

    rt = types.get(proc.rettype)
    elem = rt.elem if rt is not None else 0
    lb = 0 if proc.rettype in ("int2vector", "oidvector") else 1

    def statements(v):
        # (bytes opened from a Result or an Option go through setBytes: wrapped in the match they would keep it)
        if base == "bytes" and v in ("r", "v"):
            return ["safe {{ fc.setBytes({}); }}".format(v), "return 0;"]
        return [s.format(v=v, elem=elem, lb=lb) for s in RET[base]]

    def emit_value(v, indent):
        if opt is not None:
            lines = ["match {} {{".format(v),
                     "    Some(r) => {"]
            lines += ["        " + s for s in statements("r")]
            lines += ["    }",
                      "    None => {",
                      "        safe { fc.setNull(); }",
                      "        return 0;",
                      "    }",
                      "}"]
        else:
            lines = statements(v)
        return [indent + l for l in lines]

    if inner is not None:
        body = ["match {} {{".format(call),
                "    Ok(v) => {"]
        body += emit_value("v", "        ")
        body += ["    }",
                 "    Err(e) => { return fmgrError(edits: fc, e); }",
                 "}"]
    else:
        body = emit_value(call, "")
    if bound_bytes:
        for k in reversed(bound_bytes):
            body = (["match fc.argref[{}] {{".format(k), "    Datum.Bytes(b{}) => {{".format(k)]
                    + ["        " + line for line in body] + ["    }", "    _ => {}", "}"])
        body.append('throw fmgrInternalError("argument is not a bytes datum", "fmgrtab_{}.loup", 0, "{}");'.format(
            family, proc.prosrc))
    return ("adapter", body)


# ---------------------------------------------------------------------------------------------- emission

GEN_NOTE = ("# GENERATED by tools/fmgr/gen_fmgrtab.py from pg_proc.dat, pg_type.dat and the ADT modules' signatures;\n"
            "# edit the generator or the modules, not this file.\n")


def emit_family(family, modules, adapters, natives):
    """fmgrtab_<family>.loup: the adapters and the family's (prosrc, function) list."""
    out = []
    w = out.append
    w("@mode(host.dual)")
    w("")
    w("# The fmgr adapters of the {} family's built-in functions ({}).".format(
        family, ", ".join(m + ".loup" for m in modules)))
    w(GEN_NOTE.rstrip("\n"))
    w("# Upstream counterpart: the PG_FUNCTION_ARGS wrappers of the functions in fmgrtab.c's fmgr_builtins[].")
    w("# Each adapter reads its arguments out of the FunctionCallInfo lanes, calls the ADT function and stores")
    w("# the result (backend.utils.fmgr.fmgrapi has the convention).")
    w("")
    w("from backend.utils.fmgr.datum import (Datum, BoolGetDatum, datumText, datumBytes, datumIntArray, "
      "datumVector, datumTextArray, datumTypmodArray, datumNumeric, intArrayDatum, textArrayDatum);")
    w("from backend.utils.fmgr.fmgrapi import (FunctionCallInfo, FmgrAdapter, fmgrError, argOptText, "
      "argOptWord, argOptNumeric, variadicTexts);")
    w("from common.ryu_common import (double_to_bits, bits_to_double, float_to_bits, bits_to_float);")
    if family in ("datetime", "bytea"):
        w("from backend.utils.fmgr.datum import (datumInterval, datumTimeTz);")
    if family in FAMILY_FMGRAPI_EXTRA:
        w("from backend.utils.fmgr.fmgrapi import ({});".format(", ".join(FAMILY_FMGRAPI_EXTRA[family])))
    imports = {}
    for prosrc, (module, body) in adapters.items():
        imports.setdefault(module, []).append(prosrc)
    for prosrc, module in natives.items():
        imports.setdefault(module, []).append(prosrc)
    for module in modules:
        if module in imports:
            w("from {} import ({});".format(module_import(module), ", ".join(sorted(set(imports[module])))))
    for prosrc in sorted(adapters):
        module, body = adapters[prosrc]
        w("")
        w("func fmgr_{}(edits fc: FunctionCallInfo): int {{".format(prosrc))
        for line in body:
            w("    " + line)
        w("}")
    w("")
    w("pub func fmgrAdapters_{}(): list[FmgrAdapter] {{".format(family))
    w("    return [")
    names = sorted([(p, "fmgr_" + p) for p in adapters] + [(p, p) for p in natives])
    for k, (prosrc, fname) in enumerate(names):
        sep = "," if k < len(names) - 1 else ""
        w('        FmgrAdapter(prosrc = "{}", addr = {}){}'.format(prosrc, fname, sep))
    w("    ];")
    w("}")
    return "\n".join(out) + "\n"


def emit_fmgrtab(procs, types, families_present):
    typoid = {t.name: t.oid for t in types}
    out = []
    w = out.append
    w("@mode(host.dual)")
    w("")
    w("# The function manager's table of built-in functions (upstream fmgrtab.c, written by Gen_fmgrtab.pl):")
    w("# every internal-language, non-aggregate pg_proc entry in OID order, with the adapter that implements it")
    w("# (fmgrtab_<family>.loup) or none yet; and the I/O data of the bootstrap types (pg_type.dat).")
    w(GEN_NOTE.rstrip("\n"))
    w("")
    w("from backend.utils.fmgr.fmgrapi import (FmgrAdapter);")
    for fam in families_present:
        w("from backend.utils.fmgr.fmgrtab_{0} import (fmgrAdapters_{0});".format(fam))
    w("")
    w("## One fmgr_builtins[] entry (FmgrBuiltin).")
    w("pub struct FmgrBuiltinRow {")
    w("    pub let foid: int;")
    w("    pub let nargs: int;")
    w("    pub let strict: bool;")
    w("    pub let retset: bool;")
    w("    pub let funcName: string;")
    w("    ## VARIADIC \"any\" (provariadic = any): the call site sets up its arguments' output functions.")
    w("    pub let variadicAny: bool = false;")
    w("    ## prorettype (what get_fn_expr_rettype answers for a call of a non-polymorphic function).")
    w("    pub let rettype: int = 0;")
    w("}")
    w("")
    rows = sorted((p for p in procs if p.lang == "internal" and p.kind != "a"), key=lambda p: p.oid)
    w("pub const fmgr_last_builtin_oid: int = {};".format(rows[-1].oid))
    w("")
    w("pub func fmgrBuiltinRows(): list[FmgrBuiltinRow] {")
    w("    return [")
    for k, p in enumerate(rows):
        sep = "," if k < len(rows) - 1 else ""
        va = ", variadicAny = true" if p.variadic == "any" else ""
        rt = typoid.get(p.rettype, 0)
        if rt:
            va += ", rettype = {}".format(rt)
        w('        FmgrBuiltinRow(foid = {}, nargs = {}, strict = {}, retset = {}, funcName = "{}"{}){}'.format(
            p.oid, p.nargs, "true" if p.strict else "false", "true" if p.retset else "false", p.prosrc, va, sep))
    w("    ];")
    w("}")
    w("")
    w("## The implemented built-ins' entry points, every family's.")
    w("pub func fmgrAdapters(): list[FmgrAdapter] {")
    w("    var out: list[FmgrAdapter] = [];")
    for fam in families_present:
        w("    for (a in fmgrAdapters_{}()) {{ out.push(a); }}".format(fam))
    w("    return out;")
    w("}")
    return "\n".join(out) + "\n"


def emit_fmgrtypes(types):
    """fmgrtypes.loup: the bootstrap types' rows. A module of its own, which imports nothing, so the modules the
    function table imports (the array functions) can read element types without an import cycle."""
    out = []
    w = out.append
    w("@mode(host.dual)")
    w("")
    w("# The I/O and storage data of the bootstrap types (pg_type.dat), and what lookup_type_cache finds for them in")
    w("# the bootstrap operator classes (pg_opclass/pg_amop/pg_amproc.dat). Indexed by backend.utils.cache.typcache.")
    w(GEN_NOTE.rstrip("\n"))
    w("")
    w("## The data of one bootstrap type: the pg_type columns get_type_io_data / get_typlenbyvalalign read, and the")
    w("## functions lookup_type_cache finds (0: none): `cmpproc` the default btree opclass's comparison function,")
    w("## `eqproc` the function of its equality operator (else of the default hash opclass's), `hashproc` /")
    w("## `hashextproc` the default hash opclass's hash functions.")
    w("pub struct FmgrTypeRow {")
    w("    pub let oid: int;")
    w("    pub let typname: string;")
    w("    pub let typlen: int;")
    w("    pub let typbyval: bool;")
    w("    pub let typtype: string;")
    w("    pub let typelem: int;")
    w("    pub let typinput: int;")
    w("    pub let typoutput: int;")
    w("    pub let typalign: string = \"i\";")
    w("    pub let typdelim: string = \",\";")
    w("    pub let typarray: int = 0;")
    w("    pub let cmpproc: int = 0;")
    w("    pub let eqproc: int = 0;")
    w("    pub let hashproc: int = 0;")
    w("    pub let hashextproc: int = 0;")
    w("    pub let typstorage: string = \"p\";")
    w("    pub let typreceive: int = 0;")
    w("    pub let typsend: int = 0;")
    w("    ## typbasetype: a domain's base type (0 for every bootstrap type: none is a domain)")
    w("    pub let typbasetype: int = 0;")
    w("    ## for a base type made by CREATE TYPE: the built-in type whose input function its input function is (its values")
    w("    ## are represented as that type's), 0 when there is none")
    w("    pub let typrepr: int = 0;")
    w("}")
    w("")
    w("pub func fmgrTypeRows(): list[FmgrTypeRow] {")
    w("    return [")
    ts = sorted(types, key=lambda t: t.oid)
    for k, t in enumerate(ts):
        sep = "," if k < len(ts) - 1 else ""
        w('        FmgrTypeRow(oid = {}, typname = "{}", typlen = {}, typbyval = {}, typtype = "{}", typelem = {}, '
          'typinput = {}, typoutput = {}, typalign = "{}", typdelim = "{}", typarray = {}, cmpproc = {}, '
          'eqproc = {}, hashproc = {}, hashextproc = {}, typstorage = "{}", typreceive = {}, typsend = {}){}'.format(
              t.oid, t.name, t.typlen, "true" if t.byval else "false", t.typtype, t.elem, t.input, t.output,
              t.align, t.delim, t.array, t.cmpproc, t.eqproc, t.hashproc, t.hashextproc, t.storage, t.receive,
              t.send, sep))
    w("    ];")
    w("}")
    w("")
    w("## One pg_range.dat row (the built-in range types), with what lookup_type_cache(TYPECACHE_RANGE_INFO) derives")
    w("## from it: `cmpproc` the subtype opclass's comparison function (BTORDER_PROC).")
    w("pub struct FmgrRangeRow {")
    for f in ("rngtypid", "rngsubtype", "rngmultitypid", "rngcollation", "cmpproc",
              "rngconstruct2", "rngconstruct3", "rngmltconstruct0", "rngmltconstruct1", "rngmltconstruct2",
              "rngcanonical", "rngsubdiff"):
        w("    pub let {}: int;".format(f))
    w("}")
    w("")
    w("pub func fmgrRangeRows(): list[FmgrRangeRow] {")
    w("    return [")
    rr = range_rows(types)
    for k, r in enumerate(rr):
        sep = "," if k < len(rr) - 1 else ""
        w("        FmgrRangeRow(" + ", ".join("{} = {}".format(a, b) for a, b in r) + ")" + sep)
    w("    ];")
    w("}")
    return "\n".join(out) + "\n"


def range_rows(types):
    """pg_range.dat with the OIDs resolved, and the subtype opclass's family and comparison function."""
    typoid = {t.name: t.oid for t in types}
    procs = load_catalog("pg_proc")
    procs_by_name = {}
    for r in procs:
        procs_by_name.setdefault(r["proname"], []).append(r)

    def proc(ref):
        if ref in ("-", "0", None):
            return 0
        m = re.fullmatch(r"(\w+)\((.*)\)", ref)
        if m is None:
            return int(procs_by_name[ref][0]["oid"])
        args = [a.strip() for a in m.group(2).split(",") if a.strip()]
        for r in procs_by_name[m.group(1)]:
            if cm.perl_split_ws(r.get("proargtypes", "")) == args:
                return int(r["oid"])
        raise KeyError(ref)
    opclasses = load_catalog("pg_opclass")
    amprocs = load_catalog("pg_amproc")
    out = []
    for r in load_catalog("pg_range"):
        method, name = r["rngsubopc"].split("/")
        oc = [o for o in opclasses if o["opcmethod"] == method and o["opcname"] == name][0]
        sub = r["rngsubtype"]
        cmp = [a for a in amprocs if a["amprocfamily"] == oc["opcfamily"] and a["amproclefttype"] == sub
               and a["amprocrighttype"] == sub and a["amprocnum"] == "1"][0]
        coll = r.get("rngcollation") or "0"
        out.append([("rngtypid", typoid[r["rngtypid"]]), ("rngsubtype", typoid[sub]),
                    ("rngmultitypid", typoid[r["rngmultitypid"]]), ("rngcollation", int(coll) if coll.isdigit() else 0),
                    ("cmpproc", proc(cmp["amproc"])),
                    ("rngconstruct2", proc(r["rngconstruct2"])), ("rngconstruct3", proc(r["rngconstruct3"])),
                    ("rngmltconstruct0", proc(r["rngmltconstruct0"])),
                    ("rngmltconstruct1", proc(r["rngmltconstruct1"])),
                    ("rngmltconstruct2", proc(r["rngmltconstruct2"])),
                    ("rngcanonical", proc(r.get("rngcanonical", "-"))), ("rngsubdiff", proc(r.get("rngsubdiff", "-")))])
    return out


def fmgroid_names(procs):
    counts = {}
    for p in procs:
        counts[p.name] = counts.get(p.name, 0) + 1
    out = []
    for p in sorted(procs, key=lambda p: p.oid):
        sqlname = p.name
        if counts[p.name] > 1:
            sqlname += "_" + p.args
        sqlname = re.sub(r"\s+", "_", sqlname)
        out.append(("F_" + sqlname.upper(), p.oid))
    return out


def emit_fmgroids(procs):
    out = ["@mode(host.dual)", "",
           "# The OIDs of the built-in functions (upstream utils/fmgroids.h, written by Gen_fmgrtab.pl): F_XXX is",
           "# named after proname; when that is not unique, proargtypes is appended with spaces replaced by",
           "# underscores (F_OIDEQ, but F_POW_FLOAT8_FLOAT8).",
           GEN_NOTE.rstrip("\n"), ""]
    for name, oid in fmgroid_names(procs):
        out.append("pub const {}: int = {};".format(name, oid))
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------------------------- main

def build():
    procs, types, by_typname = catalogs()
    internal = [p for p in procs if p.lang == "internal" and p.kind != "a"]
    prosrcs = {p.prosrc for p in internal}
    fam_adapters = {}
    fam_natives = {}
    implemented = {}   # proc oid -> family
    missing = {}       # proc oid -> reason
    defined = {}       # prosrc -> (family, module, fn)
    for family, modules in FAMILIES:
        for module in modules:
            for name, (params, ret) in module_functions(module).items():
                if name in prosrcs and name not in defined:
                    defined[name] = (family, module, (name, params, ret))
    for p in internal:
        if p.prosrc not in defined:
            missing[p.oid] = "no Loup function"
            continue
        family, module, fn = defined[p.prosrc]
        r = plan(p, fn, by_typname, family)
        if isinstance(r, str):
            missing[p.oid] = r
            continue
        kind, body = r
        if kind == "native":
            fam_natives.setdefault(family, {})[p.prosrc] = module
        else:
            prev = fam_adapters.setdefault(family, {}).get(p.prosrc)
            if prev is not None and prev[1] != body:
                missing[p.oid] = "prosrc shared with an entry of other argument types"
                continue
            fam_adapters[family][p.prosrc] = (module, body)
        implemented[p.oid] = family
    files = {}
    present = []
    for family, modules in FAMILIES:
        if family in fam_adapters or family in fam_natives:
            present.append(family)
            files[os.path.join(FMGR, "fmgrtab_{}.loup".format(family))] = emit_family(
                family, modules, fam_adapters.get(family, {}), fam_natives.get(family, {}))
    files[os.path.join(FMGR, "fmgrtab.loup")] = emit_fmgrtab(procs, types, present)
    files[os.path.join(FMGR, "fmgrtypes.loup")] = emit_fmgrtypes(types)
    files[os.path.join(UTILS, "fmgroids.loup")] = emit_fmgroids(procs)
    return files, procs, internal, implemented, missing, by_typname


def report(procs, internal, implemented, missing, by_typname):
    def family_of_type(p):
        names = set(p.argtypes + [p.rettype])
        for t in ("numeric", "float8", "float4", "int8", "int4", "int2", "oid", "bool", "text", "varchar",
                  "bpchar", "name", "char", "bytea", "cstring"):
            if t in names:
                return t
        return "other"
    by = {}
    for p in internal:
        k = family_of_type(p)
        d = by.setdefault(k, [0, 0])
        d[0 if p.oid in implemented else 1] += 1
    print("internal, non-aggregate pg_proc entries: {} ({} implemented, {} missing)".format(
        len(internal), len(implemented), len(missing)))
    print("by type (first of numeric, float8, float4, int8, int4, int2, oid, bool, text, varchar, bpchar, name,")
    print("char, bytea, cstring in the signature):")
    for k in sorted(by, key=lambda k: -by[k][0]):
        print("  {:10} {:5} implemented {:5} missing".format(k, by[k][0], by[k][1]))
    reasons = {}
    for oid, r in missing.items():
        if r != "no Loup function":
            reasons.setdefault(r, []).append(oid)
    if reasons:
        print("prosrc found but signature not mapped:")
        byoid = {p.oid: p for p in internal}
        for r, oids in sorted(reasons.items()):
            print("  {}: {}".format(r, ", ".join("{}({})".format(byoid[o].prosrc, o) for o in sorted(oids))))
    nofn = sorted({p.prosrc for p in internal if missing.get(p.oid) == "no Loup function"})
    print("prosrc names with no Loup function: {}".format(len(nofn)))
    if "--missing" in sys.argv[1:]:
        print("  " + " ".join(nofn))


def verify_fmgroids(procs, path):
    ref = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"#define (F_\w+) (\d+)$", line.strip())
        if m:
            ref[m.group(1)] = int(m.group(2))
    ours = dict(fmgroid_names(procs))
    bad = [(n, ours.get(n), ref.get(n)) for n in sorted(set(ref) | set(ours)) if ours.get(n) != ref.get(n)]
    print("fmgroids: {} ours, {} in {}, {} differ".format(len(ours), len(ref), path, len(bad)))
    for n, a, b in bad[:20]:
        print("  {}: ours {} reference {}".format(n, a, b))
    return 1 if bad else 0


def main():
    argv = sys.argv[1:]
    files, procs, internal, implemented, missing, by_typname = build()
    if "--verify-fmgroids" in argv:
        k = argv.index("--verify-fmgroids")
        path = argv[k + 1] if k + 1 < len(argv) and not argv[k + 1].startswith("--") else reference_fmgroids()
        return verify_fmgroids(procs, path)
    if "--report" in argv:
        report(procs, internal, implemented, missing, by_typname)
        return 0
    if "--check" in argv:
        stale = [p for p, text in files.items()
                 if not os.path.exists(p) or open(p, encoding="utf-8").read() != text]
        for p in stale:
            print("gen_fmgrtab.py: {} is out of date".format(os.path.relpath(p, ROOT)), file=sys.stderr)
        return 1 if stale else 0
    for p, text in files.items():
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        print("wrote {}".format(os.path.relpath(p, ROOT)))
    print("{} of {} internal pg_proc entries implemented".format(len(implemented), len(internal)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
