#!/usr/bin/env python3
"""
Generate the table of run-time parameters (GUCs): the port of upstream's gen_guc_tables.pl, which turns
src/backend/utils/misc/guc_parameters.dat into guc_tables.inc.c. Stdlib only; run with `python3 -I`.

Inputs (upstream PostgreSQL 19.0, third_party/postgresql-19.0):
  src/backend/utils/misc/guc_parameters.dat   every GUC: name, type, context, group, descriptions, flags,
                                              boot value, min, max, enum options array, #ifdef
  the `config_enum_entry NAME[]` arrays       guc_tables.c, xlog.c, xlogdesc.c, aio.c, dsm_impl.c, ...
                                              (option name, value symbol, hidden flag)
  guc_tables.c config_group_names[]           the category text of each group
  tools/guc/pg_settings_ref.txt               the reference build's pg_settings (name, vartype, unit,
                                              context, min_val, max_val, enumvals, boot_val, category),
                                              taken from an `initdb --no-locale -E UTF8` 19.0 cluster:
                                              it resolves the boot values, minima and maxima that the .dat
                                              gives as C macros or expressions (BLCKSZ, DEFAULT_*, 60 * 1000,
                                              ...), says which #ifdef'd GUCs and enum options this build has,
                                              and the generated table is checked against it.

Output: source/backend/utils/misc/guc_tables.loup (one row per GUC, in name order as guc.c's sorted
array; enum options encoded as "name\\tvalue\\thidden" lines, `value` the option's value symbol numbered by
first appearance within its array, so aliases share the value of the first entry with the same symbol).

    python3 -I tools/guc/gen_guc_tables.py           # rewrite the generated module
    python3 -I tools/guc/gen_guc_tables.py --check   # exit 1 if it is out of date

Regenerate the snapshot (private reference cluster, then pg_ctl stop):
    psql -X -At -F $'\\x1f' -R $'\\x1e\\n' -c "select name, vartype, coalesce(unit,''), context,
      coalesce(min_val,''), coalesce(max_val,''), coalesce(array_to_string(enumvals, ','),''),
      coalesce(boot_val,''), category from pg_settings order by name" > tools/guc/pg_settings_ref.txt
"""
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PG = os.path.join(ROOT, "third_party", "postgresql-19.0", "src")
DAT = os.path.join(PG, "backend", "utils", "misc", "guc_parameters.dat")
TABLES_C = os.path.join(PG, "backend", "utils", "misc", "guc_tables.c")
SNAPSHOT = os.path.join(HERE, "pg_settings_ref.txt")
OUT = os.path.join(ROOT, "source", "backend", "utils", "misc", "guc_tables.loup")

FLAG_BITS = {
    "GUC_LIST_INPUT": 0x000001, "GUC_LIST_QUOTE": 0x000002, "GUC_NO_SHOW_ALL": 0x000004,
    "GUC_NO_RESET": 0x000008, "GUC_NO_RESET_ALL": 0x000010, "GUC_EXPLAIN": 0x000020, "GUC_REPORT": 0x000040,
    "GUC_NOT_IN_SAMPLE": 0x000080, "GUC_DISALLOW_IN_FILE": 0x000100, "GUC_CUSTOM_PLACEHOLDER": 0x000200,
    "GUC_SUPERUSER_ONLY": 0x000400, "GUC_IS_NAME": 0x000800, "GUC_NOT_WHILE_SEC_REST": 0x001000,
    "GUC_DISALLOW_IN_AUTO_FILE": 0x002000, "GUC_RUNTIME_COMPUTED": 0x004000, "GUC_ALLOW_IN_PARALLEL": 0x008000,
    "GUC_UNIT_KB": 0x01000000, "GUC_UNIT_BLOCKS": 0x02000000, "GUC_UNIT_XBLOCKS": 0x03000000,
    "GUC_UNIT_MB": 0x04000000, "GUC_UNIT_BYTE": 0x05000000, "GUC_UNIT_MS": 0x10000000, "GUC_UNIT_S": 0x20000000,
    "GUC_UNIT_MIN": 0x30000000,
}
CONTEXTS = ["PGC_INTERNAL", "PGC_POSTMASTER", "PGC_SIGHUP", "PGC_SU_BACKEND", "PGC_BACKEND", "PGC_SUSET",
            "PGC_USERSET"]
CONTEXT_NAMES = {"PGC_INTERNAL": "internal", "PGC_POSTMASTER": "postmaster", "PGC_SIGHUP": "sighup",
                 "PGC_SU_BACKEND": "superuser-backend", "PGC_BACKEND": "backend", "PGC_SUSET": "superuser",
                 "PGC_USERSET": "user"}
TYPES = {"bool": 0, "int": 1, "real": 2, "string": 3, "enum": 4}
REF_TYPES = {"bool": "bool", "int": "integer", "real": "real", "string": "string", "enum": "enum"}
# Real-valued macros the snapshot's %g text would round.
REAL_MACROS = {"DBL_MAX": "1.7976931348623157e308", "-DBL_MAX": "-1.7976931348623157e308"}


def parse_dat(text):
    """The list of records ({key: value}) of a .dat file in Perl-hash syntax with single-quoted values."""
    recs, cur, i, n = [], None, 0, len(text)
    while i < n:
        c = text[i]
        if c == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "{":
            cur = {}
            i += 1
        elif c == "}":
            recs.append(cur)
            cur = None
            i += 1
        elif cur is not None and (c.isalpha() or c == "_"):
            m = re.match(r"([A-Za-z_]+)\s*=>\s*'", text[i:])
            if not m:
                raise SystemExit("gen_guc_tables: cannot parse near %r" % text[i:i + 40])
            key = m.group(1)
            i += m.end()
            val = []
            while text[i] != "'":
                if text[i] == "\\":
                    val.append(text[i + 1])
                    i += 2
                else:
                    val.append(text[i])
                    i += 1
            i += 1
            cur[key] = "".join(val)
        else:
            i += 1
    return recs


# macros that stand for an enumerator in a build without LZ4 and ZSTD (access/xlog.h)
ENUM_ALIASES = {"WAL_COMPRESSION_ON": "WAL_COMPRESSION_PGLZ"}


def parse_enum_arrays():
    """{array name: [(name, symbol, hidden, conditional)]} from every config_enum_entry array under src/backend."""
    arrays = {}
    pat = re.compile(r"config_enum_entry\s+(\w+)\[\]\s*=\s*\{(.*?)\n\s*\};", re.S)
    for dirpath, _, files in os.walk(os.path.join(PG, "backend")):
        for f in files:
            if not f.endswith(".c"):
                continue
            src = open(os.path.join(dirpath, f), encoding="utf-8", errors="replace").read()
            for m in pat.finditer(src):
                entries, depth = [], 0
                for line in m.group(2).split("\n"):
                    s = line.strip()
                    if s.startswith("#if"):
                        depth += 1
                        continue
                    if s.startswith("#endif"):
                        depth -= 1
                        continue
                    if s.startswith("#"):
                        continue
                    e = re.match(r'\{\s*"([^"]*)"\s*,\s*([^,]+?)\s*,\s*(true|false)\s*\}', s)
                    if e:
                        entries.append((e.group(1), ENUM_ALIASES.get(e.group(2), e.group(2)), e.group(3) == "true", depth > 0))
                arrays.setdefault(m.group(1), entries)
    return arrays


def parse_group_names():
    src = open(TABLES_C, encoding="utf-8").read()
    return dict(re.findall(r'\[(\w+)\]\s*=\s*gettext_noop\("([^"]*)"\)', src))


def read_snapshot():
    rows = {}
    for rec in open(SNAPSHOT, encoding="utf-8").read().split("\x1e\n"):
        rec = rec.rstrip("\n")
        if not rec:
            continue
        f = rec.split("\x1f")
        rows[f[0]] = {"vartype": f[1], "unit": f[2], "context": f[3], "min": f[4], "max": f[5],
                      "enumvals": f[6].split(",") if f[6] else [], "boot": f[7], "category": f[8]}
    return rows


def is_literal_number(s):
    return re.fullmatch(r"-?\d+(\.\d*)?([eE][-+]?\d+)?", s.strip()) is not None


def c_string(s):
    """The value of a C string literal ("..." with escapes) or NULL."""
    s = s.strip()
    if s == "NULL":
        return None
    if s.startswith('"') and s.endswith('"'):
        return bytes(s[1:-1], "utf-8").decode("unicode_escape")
    return None


def loup_str(s):
    out = ['"']
    for ch in s:
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 32:
            out.append("\\u%04x" % ord(ch))
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def loup_float(s):
    v = float(s)
    r = repr(v)
    if "e" not in r and "." not in r and "inf" not in r:
        r += ".0"
    return r


def build():
    recs = parse_dat(open(DAT, encoding="utf-8").read())
    arrays = parse_enum_arrays()
    groups = parse_group_names()
    ref = read_snapshot()
    problems = []
    rows = []
    for r in recs:
        name = r["name"]
        typ = r["type"]
        snap = ref.get(name)
        flags = 0
        for fl in r.get("flags", "").split("|"):
            fl = fl.strip()
            if fl:
                flags |= FLAG_BITS[fl]
        if "ifdef" in r and snap is None:
            continue
        if snap is None and not (flags & FLAG_BITS["GUC_NO_SHOW_ALL"]):
            problems.append("%s: not in the reference pg_settings" % name)
        boot = r["boot_val"]
        bmin = r.get("min", "")
        bmax = r.get("max", "")
        options = []
        if typ == "enum":
            m = re.fullmatch(r"(\w+)(?:\s*\+\s*(\d+))?", r["options"].strip())
            entries = arrays[m.group(1)][int(m.group(2) or 0):]
            visible = snap["enumvals"] if snap else None
            syms = {}
            for (oname, sym, hidden, cond) in entries:
                if cond and visible is not None and not hidden and oname not in visible:
                    continue
                if sym not in syms:
                    syms[sym] = len(syms)
                options.append((oname, syms[sym], hidden))
            if visible is not None and [o[0] for o in options if not o[2]] != visible:
                problems.append("%s: options %r != reference %r" % (name, [o[0] for o in options if not o[2]],
                                                                     visible))
            # boot value: the first option with the boot symbol
            if boot in syms:
                bootname = next(o[0] for o in options if o[1] == syms[boot])
            elif snap:
                bootname = snap["boot"]
            else:
                raise SystemExit("gen_guc_tables: %s: unresolved enum boot value %s" % (name, boot))
            if snap and bootname != snap["boot"]:
                problems.append("%s: boot %r != reference %r" % (name, bootname, snap["boot"]))
            boot = bootname
        elif typ == "bool":
            boot = {"true": "true", "false": "false"}.get(boot.strip(), None)
            if boot is None:
                boot = "true" if snap and snap["boot"] == "on" else "false"
            if snap and (boot == "true") != (snap["boot"] == "on"):
                problems.append("%s: boot %s != reference %s" % (name, boot, snap["boot"]))
        elif typ in ("int", "real"):
            def resolve(v, what):
                v = v.strip()
                if v in REAL_MACROS and typ == "real":
                    return REAL_MACROS[v]
                if re.fullmatch(r"0[0-7]+", v):
                    return str(int(v, 8))
                if is_literal_number(v):
                    return v
                if snap is None:
                    raise SystemExit("gen_guc_tables: %s: unresolved %s %s" % (name, what, v))
                return snap[what]
            boot = resolve(boot, "boot")
            bmin = resolve(bmin, "min")
            bmax = resolve(bmax, "max")
            if snap:
                for what, val in (("boot", boot), ("min", bmin), ("max", bmax)):
                    if typ == "int" and int(val) != int(snap[what]):
                        problems.append("%s: %s %s != reference %s" % (name, what, val, snap[what]))
                    if typ == "real" and ("%g" % float(val)) != ("%g" % float(snap[what])):
                        problems.append("%s: %s %s != reference %s" % (name, what, val, snap[what]))
        else:
            v = c_string(boot)
            if v is None and boot.strip() != "NULL":
                if snap is None:
                    raise SystemExit("gen_guc_tables: %s: unresolved string boot value %s" % (name, boot))
                v = snap["boot"]
            boot = v
            if snap and (boot or "") != snap["boot"]:
                problems.append("%s: boot %r != reference %r" % (name, boot, snap["boot"]))
        if snap:
            if snap["vartype"] != REF_TYPES[typ]:
                problems.append("%s: type %s != reference %s" % (name, typ, snap["vartype"]))
            if snap["context"] != CONTEXT_NAMES[r["context"]]:
                problems.append("%s: context %s != reference %s" % (name, r["context"], snap["context"]))
        category = groups[r["group"]]
        if snap and snap["category"] != category:
            problems.append("%s: category %r != reference %r" % (name, category, snap["category"]))
        rows.append({"name": name, "type": typ, "context": CONTEXTS.index(r["context"]), "category": category,
                     "short": c_unescape(r.get("short_desc", "")), "long": c_unescape(r.get("long_desc", "")), "flags": flags,
                     "boot": boot, "min": bmin, "max": bmax, "options": options})
    missing = set(ref) - set(r["name"] for r in rows)
    for m in sorted(missing):
        problems.append("%s: in the reference pg_settings but not generated" % m)
    rows.sort(key=lambda r: r["name"].lower())
    return rows, problems


def c_unescape(s):
    """The C string a .dat text becomes: gen_guc_tables.pl's dquote() emits it into a C literal as is, so the C
    compiler reads its backslash escapes (only \\\\ and \\" occur in the descriptions)."""
    out = []
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            out.append({"n": "\n", "t": "\t"}.get(nxt, nxt))
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


ENCNAMES_C = os.path.join(PG, "common", "encnames.c")


def parse_encodings():
    """[(alias, canonical name)] from encnames.c: pg_encname_tbl's aliases mapped through pg_enc2name_tbl."""
    src = open(ENCNAMES_C, encoding="utf-8").read()
    canon = dict(re.findall(r"\[(PG_\w+)\]\s*=\s*DEF_ENC2NAME\((\w+),", src))
    tbl = src[src.index("pg_encname_tbl[] ="):]
    tbl = tbl[:tbl.index("\n};")]
    return [(a, canon[e]) for a, e in re.findall(r'\{\s*"([^"]+)",\s*(PG_\w+)\s*\}', tbl)]


def render(rows):
    out = []
    out.append("@mode(host.dual)\n")
    out.append("# The run-time parameters (GUCs) of PostgreSQL 19.0: upstream's guc_tables.inc.c, which gen_guc_tables.pl\n"
               "# writes from src/backend/utils/misc/guc_parameters.dat, plus the enum option arrays (config_enum_entry).\n"
               "# GENERATED by tools/guc/gen_guc_tables.py; edit the generator, not this file.\n")
    out.append("## One GUC's definition (config_generic + its typed part). `vartype` is GUCT_*, `context` PGC_*\n"
               "## (guc.h order), `flags` the GUC_* bits. `boot` is the boot value as text (int and real in the base\n"
               "## unit; bool \"true\"/\"false\"; enum the option name; string the value, `bootNull` for NULL); `minVal` and\n"
               "## `maxVal` the bounds of an int or real. `options`: an enum's entries, one \"name\\tvalue\\thidden\" line each\n"
               "## (`value` numbers the option's C symbol, so aliases share it; `hidden` is 1 or 0).\n")
    out.append("pub struct GucDefRow {\n    pub let name: string;\n    pub let vartype: int;\n    pub let context: int;\n"
               "    pub let category: string;\n    pub let shortDesc: string;\n    pub let longDesc: string;\n"
               "    pub let flags: int;\n    pub let boot: string;\n    pub let bootNull: bool = false;\n"
               "    pub let minVal: float = 0.0;\n    pub let maxVal: float = 0.0;\n    pub let options: string = \"\";\n}\n")
    out.append("pub const GUCT_BOOL: int = 0;\npub const GUCT_INT: int = 1;\npub const GUCT_REAL: int = 2;\n"
               "pub const GUCT_STRING: int = 3;\npub const GUCT_ENUM: int = 4;\n")
    chunk = 100
    nchunks = (len(rows) + chunk - 1) // chunk
    out.append("## Every GUC, sorted by name (case-insensitively, as guc.c's guc_var_compare).\n"
               "pub func gucDefRows(): list[GucDefRow] {\n    var rows: list[GucDefRow] = [];\n")
    for k in range(nchunks):
        out.append("    for (r in gucDefRows%d()) { rows.push(r); }\n" % k)
    out.append("    return rows;\n}\n")
    for k in range(nchunks):
        out.append("\nfunc gucDefRows%d(): list[GucDefRow] {\n    return [\n" % k)
        for r in rows[k * chunk:(k + 1) * chunk]:
            parts = ["name = " + loup_str(r["name"]), "vartype = %d" % TYPES[r["type"]],
                     "context = %d" % r["context"], "category = " + loup_str(r["category"]),
                     "shortDesc = " + loup_str(r["short"]), "longDesc = " + loup_str(r["long"]),
                     "flags = %d" % r["flags"]]
            if r["type"] == "string" and r["boot"] is None:
                parts += ["boot = \"\"", "bootNull = true"]
            else:
                parts.append("boot = " + loup_str(str(r["boot"])))
            if r["type"] in ("int", "real"):
                parts += ["minVal = " + loup_float(r["min"]), "maxVal = " + loup_float(r["max"])]
            if r["type"] == "enum":
                enc = "\n".join("%s\t%d\t%d" % (o[0], o[1], 1 if o[2] else 0) for o in r["options"])
                parts.append("options = " + loup_str(enc))
            out.append("        GucDefRow(" + ", ".join(parts) + "),\n")
        out.append("    ];\n}\n")
    out.append("\n## The encoding names pg_char_to_encoding accepts (encnames.c pg_encname_tbl, already cleaned: lower case,\n"
               "## alphanumerics only), each with its encoding's canonical name (pg_enc2name_tbl), as \"alias\\tNAME\" lines.\n"
               "pub func encodingNames(): list[string] {\n    return [\n")
    for a, c in parse_encodings():
        out.append("        " + loup_str(a + "\t" + c) + ",\n")
    out.append("    ];\n}\n")
    return "".join(out)


def main():
    rows, problems = build()
    for p in problems:
        print("gen_guc_tables: " + p, file=sys.stderr)
    text = render(rows)
    if "--check" in sys.argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if cur != text:
            print("gen_guc_tables: %s is out of date" % os.path.relpath(OUT, ROOT))
            sys.exit(1)
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print("gen_guc_tables: wrote %d GUCs to %s (%d differences from the reference)" % (
        len(rows), os.path.relpath(OUT, ROOT), len(problems)))


if __name__ == "__main__":
    main()
