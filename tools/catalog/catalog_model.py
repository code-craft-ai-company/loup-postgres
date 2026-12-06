"""Port of PostgreSQL 19.0 src/backend/catalog/Catalog.pm plus the data-model half of genbki.pl.

Stdlib only; run under `python3 -I`. The functions mirror upstream's Perl closely (same names, same order
of operations) so that the generated postgres.bki is byte-identical to upstream's; where Perl semantics
matter (split, greedy regexes, hash-literal evaluation) the comment says which Perl construct is emulated.
"""

import os
import re

A = re.ASCII


class GenbkiError(Exception):
    pass


def perl_split_ws(s):
    """Perl `split /\\s+/, $s`: a leading empty field is kept, trailing empty fields are dropped."""
    parts = re.split(r'\s+', s, flags=A)
    while parts and parts[-1] == '':
        parts.pop()
    return parts


def perl_split_comma(s):
    """Perl `split /,/, $s` (trailing empty fields dropped)."""
    parts = s.split(',')
    while parts and parts[-1] == '':
        parts.pop()
    return parts


# ---------------------------------------------------------------------------------------------------------
# Catalog::ParseHeader

RENAME_ATTTYPE = {
    'int16': 'int2',
    'int32': 'int4',
    'int64': 'int8',
    'Oid': 'oid',
    'NameData': 'name',
    'TransactionId': 'xid',
    'XLogRecPtr': 'pg_lsn',
}

RE_TOAST = re.compile(r'^DECLARE_TOAST\(\s*(?P<parent_table>\w+),\s*(?P<toast_oid>\d+),\s*'
                      r'(?P<toast_index_oid>\d+)\s*\)', A)
RE_TOAST_MACRO = re.compile(r'^DECLARE_TOAST_WITH_MACRO\(\s*(?P<parent_table>\w+),\s*(?P<toast_oid>\d+),\s*'
                            r'(?P<toast_index_oid>\d+),\s*(?P<toast_oid_macro>\w+),\s*'
                            r'(?P<toast_index_oid_macro>\w+)\s*\)', A)
RE_INDEX = re.compile(r'^DECLARE_(UNIQUE_)?INDEX(_PKEY)?\(\s*(?P<index_name>\w+),\s*(?P<index_oid>\d+),\s*'
                      r'(?P<index_oid_macro>\w+),\s*(?P<table_name>\w+),\s*(?P<index_decl>.+)\s*\)', A)
RE_SYSCACHE = re.compile(r'^MAKE_SYSCACHE\(\s*(?P<syscache_name>\w+),\s*(?P<index_name>\w+),\s*'
                         r'(?P<syscache_nbuckets>\w+)\s*\)', A)
RE_OTHER_OID = re.compile(r'^DECLARE_OID_DEFINING_MACRO\(\s*(?P<other_name>\w+),\s*(?P<other_oid>\d+)\s*\)', A)
RE_FK = re.compile(r'^DECLARE_(ARRAY_)?FOREIGN_KEY(_OPT)?\(\s*\((?P<fk_cols>[^)]+)\),\s*(?P<pk_table>\w+),\s*'
                   r'\((?P<pk_cols>[^)]+)\)\s*\)', A)
RE_CATALOG = re.compile(r'^CATALOG\(\s*(?P<catname>\w+),\s*(?P<relation_oid>\d+),\s*'
                        r'(?P<relation_oid_macro>\w+)\s*\)', A)
RE_ROWTYPE = re.compile(r'BKI_ROWTYPE_OID\(\s*(?P<rowtype_oid>\d+),\s*(?P<rowtype_oid_macro>\w+)\s*\)', A)
RE_BKI_DEFAULT = re.compile(r'BKI_DEFAULT\([\'"]?([^\'"]+)[\'"]?\)', A)
RE_BKI_ARRAY_DEFAULT = re.compile(r'BKI_ARRAY_DEFAULT\([\'"]?([^\'"]+)[\'"]?\)', A)
RE_BKI_LOOKUP = re.compile(r'BKI_LOOKUP(_OPT)?\((\w+)\)', A)
RE_COMMENT = re.compile(r'/\*(.|\n)*\*/', A)  # greedy, as upstream's s;/\*(.|\n)*\*/;;g


def _groups(m):
    return {k: v for k, v in m.groupdict().items() if v is not None}


def parse_header(input_file):
    """Catalog::ParseHeader."""
    catalog = {
        'columns': [],
        'toasting': [],
        'indexing': [],
        'other_oids': [],
        'foreign_keys': [],
        'client_code': [],
        'syscaches': [],
    }
    declaring_attributes = False
    is_varlen = False
    is_client_code = False

    with open(input_file, 'r', encoding='utf-8', newline='') as f:
        lines = f.read().split('\n')
    # Rebuild Perl's line-at-a-time reads (each line keeps its "\n", the last may lack one).
    raw = [l + '\n' for l in lines[:-1]]
    if lines[-1] != '':
        raw.append(lines[-1])
    pos = 0
    n = len(raw)
    while pos < n:
        line = raw[pos]
        pos += 1
        while True:  # `redo` target
            if line.startswith('#'):
                if re.match(r'^#ifdef\s+CATALOG_VARLEN', line, A):
                    is_varlen = True
                if re.match(r'^#ifdef\s+EXPOSE_TO_CLIENT_CODE', line, A):
                    is_client_code = True
                    line = None
                    break
                if not is_client_code:
                    line = None
                    break
            if not is_client_code:
                line = RE_COMMENT.sub('', line)
                if '/*' in line:
                    if pos >= n:
                        raise GenbkiError('%s: ends within C-style comment' % input_file)
                    line += raw[pos]
                    pos += 1
                    continue  # redo
                # chomp; s/^\s+//; s/;\s*$//; s/\s+/ /g;
                if line.endswith('\n'):
                    line = line[:-1]
                line = re.sub(r'^\s+', '', line, flags=A)
                line = re.sub(r';\s*$', '', line, flags=A)
                line = re.sub(r'\s+', ' ', line, flags=A)
            break
        if line is None:
            continue

        m = RE_TOAST.match(line)
        if m:
            catalog['toasting'].append(_groups(m))
            continue
        m = RE_TOAST_MACRO.match(line)
        if m:
            catalog['toasting'].append(_groups(m))
            continue
        m = RE_INDEX.match(line)
        if m:
            d = {'is_unique': 1 if m.group(1) else 0, 'is_pkey': 1 if m.group(2) else 0}
            d.update(_groups(m))
            catalog['indexing'].append(d)
            continue
        m = RE_SYSCACHE.match(line)
        if m:
            catalog['syscaches'].append(_groups(m))
            continue
        m = RE_OTHER_OID.match(line)
        if m:
            catalog['other_oids'].append(_groups(m))
            continue
        m = RE_FK.match(line)
        if m:
            d = {'is_array': 1 if m.group(1) else 0, 'is_opt': 1 if m.group(2) else 0}
            d.update(_groups(m))
            catalog['foreign_keys'].append(d)
            continue
        m = RE_CATALOG.match(line)
        if m:
            catalog.update(_groups(m))
            catalog['bootstrap'] = ' bootstrap' if 'BKI_BOOTSTRAP' in line else ''
            catalog['shared_relation'] = ' shared_relation' if 'BKI_SHARED_RELATION' in line else ''
            m2 = RE_ROWTYPE.search(line)
            if m2:
                catalog.update(_groups(m2))
                catalog['rowtype_oid_clause'] = ' rowtype_oid %s' % m2.group('rowtype_oid')
            else:
                catalog['rowtype_oid'] = ''
                catalog['rowtype_oid_clause'] = ''
                catalog['rowtype_oid_macro'] = ''
            catalog['schema_macro'] = 1 if 'BKI_SCHEMA_MACRO' in line else 0
            declaring_attributes = True
            continue
        if is_client_code:
            if line.startswith('#endif'):
                is_client_code = False
            else:
                catalog['client_code'].append(line)
            continue
        if declaring_attributes:
            if line.startswith('{') or line == '':
                continue
            if line.startswith('}'):
                declaring_attributes = False
                continue
            column = {}
            attopts = perl_split_ws(line)
            atttype = attopts.pop(0) if attopts else None
            attname = attopts.pop(0) if attopts else None
            if not attname or not atttype:
                raise GenbkiError('parse error (%s)' % input_file)
            atttype = RENAME_ATTTYPE.get(atttype, atttype)
            m = re.search(r'(\w+)\[\d*\]', attname, A)
            if m:
                attname = m.group(1)
                atttype = '_' + atttype
            column['type'] = atttype
            column['name'] = attname
            if is_varlen:
                column['is_varlen'] = 1
            for attopt in attopts:
                if attopt == 'BKI_FORCE_NULL':
                    column['forcenull'] = 1
                elif attopt == 'BKI_FORCE_NOT_NULL':
                    column['forcenotnull'] = 1
                elif RE_BKI_DEFAULT.search(attopt):
                    column['default'] = RE_BKI_DEFAULT.search(attopt).group(1)
                elif RE_BKI_ARRAY_DEFAULT.search(attopt):
                    column['array_default'] = RE_BKI_ARRAY_DEFAULT.search(attopt).group(1)
                elif RE_BKI_LOOKUP.search(attopt):
                    m = RE_BKI_LOOKUP.search(attopt)
                    column['lookup'] = m.group(2)
                    column['lookup_opt'] = 1 if m.group(1) else 0
                    catalog['foreign_keys'].append({
                        'is_array': 1 if atttype in ('oidvector', '_oid') else 0,
                        'is_opt': column['lookup_opt'],
                        'fk_cols': attname,
                        'pk_table': column['lookup'],
                        'pk_cols': 'oid',
                    })
                else:
                    raise GenbkiError('unknown or misformatted column option %s on column %s' % (attopt, attname))
                if column.get('forcenull') and column.get('forcenotnull'):
                    raise GenbkiError('%s is forced both null and not null' % attname)
            catalog['columns'].append(column)
    return catalog


# ---------------------------------------------------------------------------------------------------------
# Catalog::ParseData: the .dat files are Perl array-of-hash literals. Only this subset occurs (and is
# accepted): `{ key => 'value', ... },` where keys are barewords and values single-quoted strings whose
# only escapes are \' and \\ (Perl single-quote rules: any other backslash is literal), plus `#` comments.

_TOKEN = re.compile(r"""\s+|\#[^\n]*|(?P<lb>\{)|(?P<rb>\})|(?P<comma>,)|(?P<arrow>=>)|(?P<word>[A-Za-z_]\w*)|'(?P<str>(?:[^'\\]|\\.)*)'""",
                    re.S | A)


def _perl_sq_unescape(s):
    return re.sub(r"\\([\\'])", r'\1', s)


def parse_perl_hash(text, where):
    """Evaluate one `{ k => 'v', ... }` literal (optionally followed by `,`) like Perl's eval would."""
    pos = 0
    toks = []
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise GenbkiError('%s: error parsing hash near %r' % (where, text[pos:pos + 40]))
        pos = m.end()
        kind = m.lastgroup
        if kind is None:
            continue
        toks.append((kind, m.group(kind)))
    if not toks or toks[0][0] != 'lb':
        raise GenbkiError('%s: error parsing line' % where)
    row = {}
    i = 1
    while True:
        if toks[i][0] == 'rb':
            i += 1
            break
        if toks[i][0] != 'word' or toks[i + 1][0] != 'arrow' or toks[i + 2][0] != 'str':
            raise GenbkiError('%s: unsupported hash syntax at %r' % (where, toks[i:i + 3]))
        row[toks[i][1]] = _perl_sq_unescape(toks[i + 2][1])
        i += 3
        if toks[i][0] == 'comma':
            i += 1
    rest = toks[i:]
    if rest not in ([], [('comma', ',')]):
        raise GenbkiError('%s: trailing tokens %r' % (where, rest))
    return row


def parse_data(input_file, schema):
    """Catalog::ParseData (without $preserve_comments)."""
    m = re.search(r'(\w+)\.dat$', input_file, A)
    if not m:
        raise GenbkiError('Input file %s needs to be a .dat file.' % input_file)
    catname = m.group(1)
    data = []
    with open(input_file, 'r', encoding='utf-8', newline='') as f:
        lines = f.read().split('\n')
    raw = [l + '\n' for l in lines[:-1]]
    if lines[-1] != '':
        raw.append(lines[-1])
    pos = 0
    n = len(raw)
    while pos < n:
        line = raw[pos]
        pos += 1
        row = None
        if '{' in line:
            while line.count('{') != line.count('}'):
                if pos >= n:
                    raise GenbkiError('%s: file ends within Perl hash' % input_file)
                line += raw[pos]
                pos += 1
            row = parse_perl_hash(line, '%s line %d' % (input_file, pos))
            row['line_number'] = pos
            add_default_values(row, schema, catname)
        if row is not None and not row.get('autogenerated'):
            data.append(row)
    if catname == 'pg_type':
        generate_array_types(schema, data)
    return data


def add_default_values(row, schema, catname):
    """Catalog::AddDefaultValues."""
    missing = []
    if catname == 'pg_proc':
        if row.get('proargtypes') is not None:
            row['pronargs'] = len(perl_split_ws(row['proargtypes']))
    for column in schema:
        attname = column['name']
        if row.get(attname) is not None:
            continue
        if attname == 'oid':
            continue
        if column.get('default') is not None:
            row[attname] = column['default']
            continue
        missing.append(attname)
    if missing:
        raise GenbkiError('missing values for field(s) %s in %s.dat line %s'
                          % (', '.join(missing), catname, row.get('line_number')))


def generate_array_types(pgtype_schema, types):
    """Catalog::GenerateArrayTypes."""
    array_types = []
    for elem in types:
        if elem.get('array_type_oid') is None:
            continue
        arr = {
            'oid': elem['array_type_oid'],
            'autogenerated': 1,
            'line_number': elem['line_number'],
            'typname': '_' + elem['typname'],
            'typelem': elem['typname'],
            'typalign': 'd' if elem['typalign'] == 'd' else 'i',
        }
        for column in pgtype_schema:
            attname = column['name']
            if arr.get(attname) is not None:
                continue
            if column.get('array_default') is not None:
                arr[attname] = column['array_default']
            else:
                arr[attname] = elem.get(attname)
        elem['typarray'] = arr['typname']
        array_types.append(arr)
    types.extend(array_types)


def find_defined_symbol(path, symbol):
    """Catalog::FindDefinedSymbol."""
    rx = re.compile(r'^#define\s+' + re.escape(symbol) + r'\s+(\S+)', A)
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            m = rx.match(line)
            if m:
                return m.group(1)
    raise GenbkiError('%s: no definition found for %s' % (path, symbol))


def find_defined_symbol_from_data(data, symbol):
    for row in data:
        if row.get('oid_symbol') == symbol:
            return row['oid']
    raise GenbkiError('no definition found for %s' % symbol)


def catalog_headers(include_path):
    """CATALOG_HEADERS from src/include/catalog/Makefile, in its (significant) order."""
    with open(os.path.join(include_path, 'catalog', 'Makefile'), 'r', encoding='utf-8') as f:
        text = f.read()
    m = re.search(r'^CATALOG_HEADERS\s*:=((?:.*\\\n)*.*)$', text, re.M | A)
    if not m:
        raise GenbkiError('CATALOG_HEADERS not found in src/include/catalog/Makefile')
    return re.findall(r'pg_\w+\.h', m.group(1), A)


def form_pg_type_symbol(typename):
    if typename in ('pg_type', 'pg_proc', 'pg_attribute', 'pg_class'):
        return None
    m = re.match(r'(_)?(.+)', typename, re.S | A)
    arraystr = 'ARRAY' if m.group(1) else ''
    return m.group(2).upper() + arraystr + 'OID'


def bki_quote(value):
    """The value transformation of genbki.pl print_bki_insert."""
    if value == '\\0':
        value = ''
    value = value.replace("'", "''")
    if len(value) == 0 or re.search(r'[^-A-Za-z0-9_]', value, A):
        value = "'%s'" % value
    return value


# ---------------------------------------------------------------------------------------------------------
# genbki.pl: build the whole model (every catalog, its resolved rows) and the text outputs.

class Model:
    """Everything genbki.pl computes. After build(): `catnames` (bki order), `catalogs[name]` (parsed
    header), `rows[name]` (resolved rows: dict column -> genbki value string, in bki insert order; for
    pg_attribute the generated attribute rows), `outputs` (file name -> text of upstream's outputs)."""

    def __init__(self, src_root, major_version='19'):
        self.src_root = src_root
        self.include_path = os.path.join(src_root, 'src', 'include')
        self.major_version = major_version
        self.warnings = []
        self.num_errors = 0

    def build(self):
        inc = self.include_path
        headers = [os.path.join(inc, 'catalog', h) for h in catalog_headers(inc)]
        catnames = []
        catalogs = {}
        catalog_data = {}
        toast_decls = []
        index_decls = []
        syscaches = {}
        syscache_catalogs = {}
        oidcounts = {}
        system_constraints = []

        def count(oid):
            oidcounts[oid] = oidcounts.get(oid, 0) + 1

        for header in headers:
            datfile = header[:-2] + '.dat'
            catalog = parse_header(header)
            catname = catalog.get('catname')
            schema = catalog['columns']
            if catname is not None:
                catnames.append(catname)
                catalogs[catname] = catalog
            if not catalog['bootstrap']:
                if catalog.get('relation_oid'):
                    count(catalog['relation_oid'])
                if catalog.get('rowtype_oid'):
                    count(catalog['rowtype_oid'])
            if os.path.exists(datfile):
                data = parse_data(datfile, schema)
                catalog_data[catname] = data
                for row in data:
                    if row.get('descr') is not None:
                        descr = {'objoid': row.get('oid'), 'classoid': catalog['relation_oid'],
                                 'objsubid': 0, 'description': row['descr']}
                        if catalog['shared_relation']:
                            del descr['objsubid']
                            catalog_data.setdefault('pg_shdescription', []).append(descr)
                        else:
                            catalog_data.setdefault('pg_description', []).append(descr)
                    if row.get('oid') is not None:
                        count(row['oid'])
            indexes = {}
            for toast in catalog['toasting']:
                toast_decls.append('declare toast %s %s on %s\n'
                                   % (toast['toast_oid'], toast['toast_index_oid'], toast['parent_table']))
                count(toast['toast_oid'])
                count(toast['toast_index_oid'])
            for index in catalog['indexing']:
                indexes[index['index_name']] = index
                index_decls.append('declare %sindex %s %s on %s using %s\n'
                                   % ('unique ' if index['is_unique'] else '', index['index_name'],
                                      index['index_oid'], index['table_name'], index['index_decl']))
                count(index['index_oid'])
                if index['is_unique']:
                    system_constraints.append('ALTER TABLE %s ADD %s USING INDEX %s;'
                                              % (index['table_name'],
                                                 'PRIMARY KEY' if index['is_pkey'] else 'UNIQUE',
                                                 index['index_name']))
            for syscache in catalog['syscaches']:
                index = indexes[syscache['index_name']]
                tblname = index['table_name']
                key = index['index_decl']
                key = re.sub(r'^\w+\(', '', key, count=1, flags=A)
                key = re.sub(r'\)$', '', key, count=1, flags=A)
                key = re.sub(r'(\w+)\s+\w+', lambda mm: 'Anum_%s_%s' % (tblname, mm.group(1)), key, flags=A)
                syscaches[syscache['syscache_name']] = {
                    'table_oid_macro': catalogs[tblname]['relation_oid_macro'],
                    'index_oid_macro': index['index_oid_macro'],
                    'key': key,
                    'nbuckets': syscache['syscache_nbuckets'],
                    # extra (not in upstream's hash): for the Loup output
                    'catname': tblname,
                    'index_name': index['index_name'],
                    'index_oid': index['index_oid'],
                    'key_columns': re.findall(r'Anum_%s_(\w+)' % re.escape(tblname), key, A),
                }
                syscache_catalogs[catname] = 1

        dups = [oid for oid, c in oidcounts.items() if c > 1]
        if dups:
            raise GenbkiError('found %d duplicate OID(s) in catalog data: %s' % (len(dups), ' '.join(dups)))

        transam = os.path.join(inc, 'access', 'transam.h')
        self.FirstGenbkiObjectId = int(find_defined_symbol(transam, 'FirstGenbkiObjectId'))
        self.FirstUnpinnedObjectId = int(find_defined_symbol(transam, 'FirstUnpinnedObjectId'))
        self.next_oids = {}
        C_COLLATION_OID = find_defined_symbol_from_data(catalog_data['pg_collation'], 'C_COLLATION_OID')

        for row in catalog_data['pg_class']:
            row['relnatts'] = len(catalogs[row['relname']]['columns'])

        def simple(cat, keycol):
            return {r[keycol]: r.get('oid') for r in catalog_data.get(cat, [])}

        amoids = simple('pg_am', 'amname')
        authidoids = simple('pg_authid', 'rolname')
        classoids = simple('pg_class', 'relname')
        collationoids = simple('pg_collation', 'collname')
        langoids = simple('pg_language', 'lanname')
        namespaceoids = simple('pg_namespace', 'nspname')
        opcoids = {'%s/%s' % (r['opcmethod'], r['opcname']): r.get('oid') for r in catalog_data['pg_opclass']}
        operoids = {'%s(%s,%s)' % (r['oprname'], r['oprleft'], r['oprright']): r.get('oid')
                    for r in catalog_data['pg_operator']}
        opfoids = {'%s/%s' % (r['opfmethod'], r['opfname']): r.get('oid') for r in catalog_data['pg_opfamily']}
        procoids = {}
        for r in catalog_data['pg_proc']:
            prokey = r['proname']
            procoids[prokey] = 'MULTIPLE' if prokey in procoids else r.get('oid')
            prokey += '(' + ','.join(perl_split_ws(r['proargtypes'])) + ')'
            procoids[prokey] = 'MULTIPLE' if prokey in procoids else r.get('oid')
        tablespaceoids = simple('pg_tablespace', 'spcname')
        tsconfigoids = simple('pg_ts_config', 'cfgname')
        tsdictoids = simple('pg_ts_dict', 'dictname')
        tsparseroids = simple('pg_ts_parser', 'prsname')
        tstemplateoids = simple('pg_ts_template', 'tmplname')
        typeoids = {}
        types = {}
        for r in catalog_data['pg_type']:
            typeoids[r['typname']] = r.get('oid')
            types[r['typname']] = r
        encids = {}
        with open(os.path.join(inc, 'mb', 'pg_wchar.h'), 'r', encoding='utf-8') as f:
            encid = 0
            collect = False
            for line in f:
                if re.search(r'typedef\s+enum\s+pg_enc', line, A):
                    collect = True
                    continue
                if '_PG_LAST_ENCODING_' in line:
                    break
                m = re.match(r'^\s+(PG_\w+)', line, A)
                if collect and m:
                    encids[m.group(1)] = encid
                    encid += 1
        self.encids = encids
        lookup_kind = {
            'pg_am': amoids, 'pg_authid': authidoids, 'pg_class': classoids, 'pg_collation': collationoids,
            'pg_language': langoids, 'pg_namespace': namespaceoids, 'pg_opclass': opcoids,
            'pg_operator': operoids, 'pg_opfamily': opfoids, 'pg_proc': procoids,
            'pg_tablespace': tablespaceoids, 'pg_ts_config': tsconfigoids, 'pg_ts_dict': tsdictoids,
            'pg_ts_parser': tsparseroids, 'pg_ts_template': tstemplateoids, 'pg_type': typeoids,
            'encoding': encids,
        }

        bki = []
        bki.append('# PostgreSQL %s\n' % self.major_version)
        schemapg_entries = {}
        tables_needing_macros = []
        d_headers = {}
        resolved_rows = {}
        self.oid_symbols = {}  # catname -> [(symbol, oid)] in _d.h order (all #define ... OID-ish macros)

        def print_bki_insert(row, schema):
            vals = []
            for column in schema:
                v = row.get(column['name'])
                if v is None:
                    raise GenbkiError('undefined value for %s' % column['name'])
                vals.append(bki_quote(str(v)))
            bki.append('insert ( %s )\n' % ' '.join(vals))

        def lookup_oids(lookup, catname, attname, lookup_opt, bki_values, names):
            out = []
            for name in names:
                oid = lookup.get(name)
                if oid is not None and oid != 'MULTIPLE':
                    out.append(str(oid))
                else:
                    out.append(name)
                    if name in ('-', '0'):
                        if not lookup_opt:
                            self.warnings.append('invalid zero OID reference in %s.dat field %s line %s'
                                                 % (catname, attname, bki_values.get('line_number')))
                            self.num_errors += 1
                    else:
                        self.warnings.append('unresolved OID reference "%s" in %s.dat field %s line %s'
                                             % (name, catname, attname, bki_values.get('line_number')))
                        self.num_errors += 1
            return out

        def morph_row_for_pgattr(row, pgattr_schema, attr, priorfixedwidth):
            row['attname'] = attr['name']
            t = types[attr['type']]
            row['atttypid'] = t['oid']
            row['attlen'] = t['typlen']
            row['attbyval'] = t['typbyval']
            row['attalign'] = t['typalign']
            row['attstorage'] = t['typstorage']
            row['attndims'] = '1' if t['typcategory'] == 'A' else '0'
            row['attcollation'] = C_COLLATION_OID if t['typcollation'] != '0' else 0
            if attr.get('forcenotnull'):
                row['attnotnull'] = 't'
            elif attr.get('forcenull'):
                row['attnotnull'] = 'f'
            elif priorfixedwidth:
                row['attnotnull'] = 't' if (row['attlen'] == 'NAMEDATALEN' or int(row['attlen']) > 0) else 'f'
            else:
                row['attnotnull'] = 'f'
            add_default_values(row, pgattr_schema, 'pg_attribute')

        def morph_row_for_schemapg(row, pgattr_schema):
            for column in pgattr_schema:
                attname = column['name']
                atttype = column['type']
                if atttype == 'name':
                    row[attname] = '{"%s"}' % row[attname]
                elif atttype == 'char':
                    row[attname] = "'%s'" % row[attname]
                elif atttype == 'bool':
                    if row[attname] == 't':
                        row[attname] = 'true'
                    if row[attname] == 'f':
                        row[attname] = 'false'
                if column.get('is_varlen'):
                    row.pop(attname, None)

        def gen_pg_attribute(schema):
            attnames = [c['name'] for c in schema]
            out_rows = []
            for table_name in catnames:
                table = catalogs[table_name]
                if not table['schema_macro']:
                    continue
                schemapg_entries[table_name] = []
                tables_needing_macros.append(table_name)
                attnum = 0
                priorfixedwidth = True
                for attr in table['columns']:
                    attnum += 1
                    row = {'attnum': attnum, 'attrelid': table['relation_oid']}
                    morph_row_for_pgattr(row, schema, attr, priorfixedwidth)
                    priorfixedwidth = priorfixedwidth and (
                        row['attnotnull'] == 't'
                        and (row['attlen'] == 'NAMEDATALEN' or int(row['attlen']) > 0))
                    if table['bootstrap']:
                        print_bki_insert(row, schema)
                        out_rows.append({k: str(v) for k, v in row.items()})
                    morph_row_for_schemapg(row, schema)
                    schemapg_entries[table_name].append(
                        '{ %s }' % ', '.join(str(row[a]) for a in attnames if row.get(a) is not None))
                if table['bootstrap']:
                    attnum = 0
                    for attr in ({'name': 'ctid', 'type': 'tid'}, {'name': 'xmin', 'type': 'xid'},
                                 {'name': 'cmin', 'type': 'cid'}, {'name': 'xmax', 'type': 'xid'},
                                 {'name': 'cmax', 'type': 'cid'}, {'name': 'tableoid', 'type': 'oid'}):
                        attnum -= 1
                        row = {'attnum': attnum, 'attrelid': table['relation_oid']}
                        morph_row_for_pgattr(row, schema, attr, True)
                        print_bki_insert(row, schema)
                        out_rows.append({k: str(v) for k, v in row.items()})
            return out_rows

        for catname in catnames:
            catalog = catalogs[catname]
            d = []
            syms = []
            d.append(boilerplate('%s_d.h' % catname, 'Macro definitions for %s' % catname))
            d.append('#ifndef %s_D_H\n#define %s_D_H\n\n' % (catname.upper(), catname.upper()))
            d.append('/* Macros related to the structure of %s */\n\n' % catname)

            def define(name, value):
                d.append('#define %s %s\n' % (name, value))
                syms.append((name, str(value)))

            if catalog.get('relation_oid_macro'):
                define(catalog['relation_oid_macro'], catalog['relation_oid'])
            if catalog.get('rowtype_oid_macro'):
                define(catalog['rowtype_oid_macro'], catalog['rowtype_oid'])
            for toast in catalog['toasting']:
                if toast.get('toast_oid_macro'):
                    define(toast['toast_oid_macro'], toast['toast_oid'])
                if toast.get('toast_index_oid_macro'):
                    define(toast['toast_index_oid_macro'], toast['toast_index_oid'])
            for index in catalog['indexing']:
                if index.get('index_oid_macro'):
                    define(index['index_oid_macro'], index['index_oid'])
            for other in catalog['other_oids']:
                if other.get('other_name'):
                    define(other['other_name'], other['other_oid'])
            d.append('\n')

            bki.append('create %s %s%s%s%s' % (catname, catalog['relation_oid'], catalog['shared_relation'],
                                               catalog['bootstrap'], catalog['rowtype_oid_clause']))
            bki.append('\n (\n')
            schema = catalog['columns']
            attnames = set()
            first = True
            attnum = 0
            for column in schema:
                attnum += 1
                attnames.add(column['name'])
                if not first:
                    bki.append(' ,\n')
                first = False
                bki.append(' %s = %s' % (column['name'], column['type']))
                if column.get('forcenotnull'):
                    bki.append(' FORCE NOT NULL')
                elif column.get('forcenull'):
                    bki.append(' FORCE NULL')
                d.append('#define Anum_%s_%s %s\n' % (catname, column['name'], attnum))
            bki.append('\n )\n')
            d.append('\n#define Natts_%s %s\n\n' % (catname, attnum))
            d.append('/* Definitions copied from %s.h */\n\n' % catname)
            for line in catalog['client_code']:
                d.append(line)
            if not catalog['bootstrap']:
                bki.append('open %s\n' % catname)
            d.append('\n/* OID symbols for objects defined in %s.dat */\n\n' % catname)

            out_rows = []
            if catname == 'pg_attribute':
                out_rows.extend(gen_pg_attribute(schema))

            for row in catalog_data.get(catname, []):
                bki_values = dict(row)
                for key in bki_values:
                    if key in ('oid_symbol', 'array_type_oid', 'descr', 'autogenerated', 'line_number'):
                        continue
                    if key not in attnames:
                        raise GenbkiError('unrecognized field name "%s" in %s.dat line %s'
                                          % (key, catname, bki_values.get('line_number')))
                for column in schema:
                    attname = column['name']
                    atttype = column['type']
                    if attname == 'oid' and bki_values.get(attname) is None:
                        bki_values[attname] = self.assign_next_oid(catname)
                    if column.get('lookup'):
                        lookup = lookup_kind.get(column['lookup'])
                        if lookup is None:
                            raise GenbkiError('unrecognized BKI_LOOKUP type ' + column['lookup'])
                        lopt = column['lookup_opt']
                        if atttype == 'oidvector':
                            names = perl_split_ws(bki_values[attname])
                            bki_values[attname] = ' '.join(
                                lookup_oids(lookup, catname, attname, lopt, bki_values, names))
                        elif atttype == '_oid':
                            if bki_values[attname] != '_null_':
                                v = re.sub(r'[{}]', '', bki_values[attname])
                                names = perl_split_comma(v)
                                bki_values[attname] = '{%s}' % ','.join(
                                    lookup_oids(lookup, catname, attname, lopt, bki_values, names))
                        else:
                            bki_values[attname] = lookup_oids(lookup, catname, attname, lopt, bki_values,
                                                              [bki_values[attname]])[0]
                if catname == 'pg_type':
                    if bki_values.get('oid_symbol') is not None:
                        raise GenbkiError("custom OID symbols are not allowed for pg_type entries: '%s'"
                                          % bki_values['oid_symbol'])
                    symbol = form_pg_type_symbol(bki_values['typname'])
                    if symbol is not None:
                        bki_values['oid_symbol'] = symbol
                print_bki_insert(bki_values, schema)
                out = {c['name']: str(bki_values[c['name']]) for c in schema}
                out_rows.append(out)
                if bki_values.get('oid_symbol') is not None:
                    if catname == 'pg_proc':
                        raise GenbkiError("custom OID symbols are not allowed for pg_proc entries: '%s'"
                                          % bki_values['oid_symbol'])
                    define(bki_values['oid_symbol'], bki_values['oid'])
            resolved_rows[catname] = out_rows
            bki.append('close %s\n' % catname)
            d.append('\n#endif\t\t\t\t\t\t\t/* %s_D_H */\n' % catname.upper())
            d_headers['%s_d.h' % catname] = ''.join(d)
            self.oid_symbols[catname] = syms

        for decl in toast_decls:
            bki.append(decl)
        for decl in index_decls:
            bki.append(decl)
        bki.append('build indices\n')

        if self.num_errors:
            raise GenbkiError('\n'.join(self.warnings))

        outputs = {}
        outputs['postgres.bki'] = ''.join(bki)
        outputs['system_constraints.sql'] = ''.join(c + '\n\n' for c in system_constraints)

        s = [boilerplate('schemapg.h', 'Schema_pg_xxx macros for use by relcache.c'),
             '#ifndef SCHEMAPG_H\n#define SCHEMAPG_H\n']
        for table_name in tables_needing_macros:
            s.append('\n#define Schema_%s \\\n' % table_name)
            s.append(', \\\n'.join(schemapg_entries[table_name]))
            s.append('\n')
        s.append('\n#endif\t\t\t\t\t\t\t/* SCHEMAPG_H */\n')
        outputs['schemapg.h'] = ''.join(s)

        fk = [boilerplate('system_fk_info.h', 'Data about the foreign-key relationships in the system catalogs'),
              FK_PREAMBLE]
        self.foreign_keys = []
        for catname in catnames:
            catalog = catalogs[catname]
            for fkinfo in catalog['foreign_keys']:
                pk = fkinfo['pk_table']
                if pk == 'encoding':
                    continue
                fk.append('\t{ /* %s */ %s, /* %s */ %s, "{%s}", "{%s}", %s, %s},\n'
                          % (catname, catalog['relation_oid'], pk, catalogs[pk]['relation_oid'],
                             fkinfo['fk_cols'], fkinfo['pk_cols'], 'true' if fkinfo['is_array'] else 'false',
                             'true' if fkinfo['is_opt'] else 'false'))
                self.foreign_keys.append((catname, pk, fkinfo['fk_cols'], fkinfo['pk_cols'],
                                          bool(fkinfo['is_array']), bool(fkinfo['is_opt'])))
        fk.append('};\n\n#endif\t\t\t\t\t\t\t/* SYSTEM_FK_INFO_H */\n')
        outputs['system_fk_info.h'] = ''.join(fk)

        ids = [boilerplate('syscache_ids.h', 'SysCache identifiers'),
               '#ifndef SYSCACHE_IDS_H\n#define SYSCACHE_IDS_H\n\ntypedef enum SysCacheIdentifier\n{\n'
               '\tSYSCACHEID_INVALID = -1,\n']
        info = [boilerplate('syscache_info.h', 'SysCache definitions'), '\n']
        for catname in sorted(syscache_catalogs):
            info.append('#include "catalog/%s_d.h"\n' % catname)
        info.append('\n')
        info.append('static const struct cachedesc cacheinfo[] = {\n')
        last = None
        for name in sorted(syscaches):
            ids.append('\t%s = 0,\n' % name if last is None else '\t%s,\n' % name)
            last = name
            sc = syscaches[name]
            info.append('\t[%s] = {\n\t\t%s,\n\t\t%s,\n\t\tKEY(%s),\n\t\t%s\n\t},\n'
                        % (name, sc['table_oid_macro'], sc['index_oid_macro'], sc['key'], sc['nbuckets']))
        ids.append('} SysCacheIdentifier;\n')
        ids.append('#define SysCacheSize (%s + 1)\n\n' % last)
        ids.append('#endif\t\t\t\t\t\t\t/* SYSCACHE_IDS_H */\n')
        info.append('};\n')
        outputs['syscache_ids.h'] = ''.join(ids)
        outputs['syscache_info.h'] = ''.join(info)
        outputs.update(d_headers)

        self.catnames = catnames
        self.catalogs = catalogs
        self.catalog_data = catalog_data
        self.rows = resolved_rows
        self.syscaches = syscaches
        self.outputs = outputs
        self.types = types
        self.C_COLLATION_OID = C_COLLATION_OID
        return self

    def assign_next_oid(self, catname):
        if catname not in self.next_oids:
            self.next_oids[catname] = self.FirstGenbkiObjectId
        result = self.next_oids[catname]
        self.next_oids[catname] += 1
        if result >= self.FirstUnpinnedObjectId:
            raise GenbkiError('genbki OID counter for %s reached %s, overrunning FirstUnpinnedObjectId'
                              % (catname, result))
        return result


FK_PREAMBLE = """#ifndef SYSTEM_FK_INFO_H
#define SYSTEM_FK_INFO_H

typedef struct SysFKRelationship
{
\tOid\t\t\tfk_table;\t\t/* referencing catalog */
\tOid\t\t\tpk_table;\t\t/* referenced catalog */
\tconst char *fk_columns;\t\t/* referencing column name(s) */
\tconst char *pk_columns;\t\t/* referenced column name(s) */
\tbool\t\tis_array;\t\t/* if true, last fk_column is an array */
\tbool\t\tis_opt;\t\t\t/* if true, fk_column can be zero */
} SysFKRelationship;

static const SysFKRelationship sys_fk_relationships[] = {
"""


def boilerplate(fname, descr):
    return """/*-------------------------------------------------------------------------
 *
 * %s
 *    %s
 *
 * Portions Copyright (c) 1996-2026, PostgreSQL Global Development Group
 * Portions Copyright (c) 1994, Regents of the University of California
 *
 * NOTES
 *  ******************************
 *  *** DO NOT EDIT THIS FILE! ***
 *  ******************************
 *
 *  It has been GENERATED by src/backend/catalog/genbki.pl
 *
 *-------------------------------------------------------------------------
 */
""" % (fname, descr)
