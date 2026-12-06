"""A Python port of PostgreSQL 19.0's src/backend/nodes/gen_node_support.pl.

`NodeModel(upstream_root).parse()` reads the node headers in upstream's canonical order and collects what the
Perl script collects (node types, fields, field types, pg_node_attr attributes, enum types, ...).
`c_outputs()` then renders the script's eleven outputs (nodetags.h, {copy,equal,out,read,queryjumble}funcs
.funcs.c/.switch.c) byte-for-byte; gen_node_support.py --verify compares them with the reference build.
The structure follows the Perl closely, so a diff against a future upstream script maps line by line.
"""

import os
import re


class NodeGenError(Exception):
    pass


# Loup class names. A node's Loup class is named like its C struct, except where the C name is a Loup built-in
# type name: a class may never shadow one (user decision 2026-12-06). Such a node's class is named by its role,
# in upstream's own pattern (ResultState, GroupResultPath, Value nodes). Tags (T_Result), node-dump labels
# (RESULT) and EXPLAIN keep upstream's names. List is hand-written (backend/nodes/nodes.loup).
CLASS_NAME = {
    'List': 'NodeList',       # a class named List is miscompiled natively (status/loup-asks/native-class-named-list.md)
    'Result': 'ResultPlan',   # the Result plan node; `Result` is Loup's result enum
                              # (status/loup-asks/imported-class-named-result.md)
    'String': 'StringValue',  # the String value node; a class named String leaks natively
                              # (status/loup-asks/native-class-named-string-leak.md)
}

# Names a Loup class must not take. The capitalised prelude names of Loup 1.36.1's compiler
# (loup-compiler/src/resolve/prelude_source.rs, plus the stdlib prelude's own types), the names that keywords
# or built-in generics own, and the names that miscompile or leak natively when used for a class.
LOUP_BUILTIN_TYPE_NAMES = frozenset("""
    Any Self Option Result Some None Ok Err From ProcResult
    BaseException Exception ArityError AssertionError AtomicWidthUnsupportedError CancellationError
    CollectionModifiedError DefaultArenaAlreadyInitializedError DestructureError FieldError FinalizerTimeoutError
    GeneratorExit IndexError IntegerDivisionError KeyError KeyboardInterrupt MatchError MethodError
    NumericOverflowError PoisonedLockError QueueClosedError ReleasedGuardError RenderError ResurrectionError
    RuntimeError SharedAllocatorUnavailableError SharedArenaCorruptedError SharedArenaOutOfMemoryError
    SharedArenaVersionMismatchError StackOverflowError SystemExit TimeoutError TypeError UnwrapError ValueError
    WorkerArenaNotAttachedError Thread ThreadHandle ThreadPool
    InterruptFrame InterruptGuard MaybeUninit Volatile Closeable Dynamic Releasable
    List Array Dict Tuple Map String
""".split())


def loup_class(cname):
    """The Loup class name of the node struct `cname`."""
    return CLASS_NAME.get(cname, cname)


def check_class_names(cnames):
    """Raise NodeGenError if any node struct in `cnames` would get a Loup built-in type name as its class."""
    bad = sorted(n for n in cnames if loup_class(n) in LOUP_BUILTIN_TYPE_NAMES)
    if bad:
        raise NodeGenError('node structs whose Loup class would shadow a Loup built-in type: %s; give each a '
                           'role-based name in node_model.CLASS_NAME' % ', '.join(bad))


ALL_INPUT_FILES = """
  nodes/nodes.h
  nodes/primnodes.h
  nodes/parsenodes.h
  nodes/pathnodes.h
  nodes/plannodes.h
  nodes/execnodes.h
  access/amapi.h
  access/cmptype.h
  access/sdir.h
  access/tableam.h
  access/tsmapi.h
  commands/event_trigger.h
  commands/trigger.h
  executor/tuptable.h
  foreign/fdwapi.h
  nodes/bitmapset.h
  nodes/extensible.h
  nodes/lockoptions.h
  nodes/miscnodes.h
  nodes/replnodes.h
  nodes/supportnodes.h
  nodes/value.h
  utils/rel.h
""".split()

NODETAG_ONLY_FILES = """
  nodes/execnodes.h
  access/amapi.h
  access/sdir.h
  access/tableam.h
  access/tsmapi.h
  commands/event_trigger.h
  commands/trigger.h
  executor/tuptable.h
  foreign/fdwapi.h
  nodes/lockoptions.h
  nodes/miscnodes.h
  nodes/replnodes.h
  nodes/supportnodes.h
""".split()

EXTRA_TAGS = """
  IntList OidList XidList
  AllocSetContext GenerationContext SlabContext BumpContext
  TIDBitmap
  WindowObjectData
""".split()

SCALAR_TYPES = """
  bool char double int int8 int16 int32 int64 long uint8 uint16 uint32 uint64
  AclMode AttrNumber Cardinality Cost Index Oid RelFileNumber Selectivity Size StrategyNumber SubTransactionId TimeLineID XLogRecPtr
""".split()

FIELD_ATTRS = """copy_as_scalar custom_query_jumble equal_as_scalar equal_ignore equal_ignore_if_zero
  query_jumble_ignore query_jumble_location query_jumble_squash read_write_ignore write_only_relids
  write_only_nondefault_pathtarget write_only_req_outer""".split()

HEADER_COMMENT = '''/*-------------------------------------------------------------------------
 *
 * %s
 *    Generated node infrastructure code
 *
 * Portions Copyright (c) 1996-2026, PostgreSQL Global Development Group
 * Portions Copyright (c) 1994, Regents of the University of California
 *
 * NOTES
 *  ******************************
 *  *** DO NOT EDIT THIS FILE! ***
 *  ******************************
 *
 *  It has been GENERATED by src/backend/nodes/gen_node_support.pl
 *
 *-------------------------------------------------------------------------
 */
'''

ATTR_LINE_RE = re.compile(r'^\s*pg_node_attr\(([\w(), ]*)\)$')
FIELD_RE = re.compile(r'^\s*(.+)\s*\b(\w+)(\[[\w\s+]+\])?\s*(?:pg_node_attr\(([\w(), ]*)\))?;')
FUNCPTR_RE = re.compile(r'^\s*([\w\s*]+)\s*\(\*(\w+)\)\s*\((.*)\)\s*(?:pg_node_attr\(([\w(), ]*)\))?;')


def strip_comments(raw):
    """Upstream strips /* ... */ comments, keeping their newlines so line numbers stay right."""
    out = []
    pos = 0
    while True:
        i = raw.find('/*', pos)
        if i < 0:
            break
        j = raw.find('*/', i + 2)
        if j < 0:
            break
        out.append(raw[pos:i])
        out.append('\n' * raw.count('\n', i, j + 2))
        pos = j + 2
    out.append(raw[pos:])
    return ''.join(out)


class NodeModel:
    def __init__(self, upstream):
        self.upstream = upstream
        self.node_types = ['Node']
        self.info = {}            # name -> {'fields': [...], 'types': {...}, 'attrs': {...}}
        self.no_copy = []
        self.no_equal = []
        self.no_query_jumble = []
        self.no_read = []
        self.no_read_write = []
        self.special_read_write = []
        self.nodetag_only = []
        self.scalar_types = list(SCALAR_TYPES)
        self.enum_types = []
        self.abstract_types = ['Node']
        self.custom_copy_equal = []
        self.custom_read_write = []
        self.custom_query_jumble = []
        self.manual_nodetag_number = {}
        self.supertype_of = {}    # node -> (supertype, supertype field name); used by the Loup emitter
        self.node_file = {}       # node -> header it was defined in
        self.alias_of = {}        # typedef'd node aliases
        self.node_types.append('List')
        self.info['List'] = {'fields': [], 'types': {}, 'attrs': {}}   # Perl autovivifies it empty
        self.no_copy.append('List')
        self.no_equal.append('List')
        self.no_query_jumble.append('List')
        self.special_read_write.append('List')
        self.scalar_types.append('QualCost')

    # ------------------------------------------------------------------------------------------------
    # reading the headers

    def parse(self):
        for infile in ALL_INPUT_FILES:
            path = os.path.join(self.upstream, 'src', 'include', infile)
            with open(path, 'r', encoding='utf-8') as f:
                raw = f.read()
            self._parse_file(infile, raw)
        return self

    def _parse_file(self, infile, raw):
        in_struct = None
        in_struct_lineno = 0
        subline = 0
        is_node_struct = False
        supertype = None
        supertype_field = None
        node_attrs = ''
        node_attrs_lineno = 0
        my_fields = []
        my_types = {}
        my_attrs = {}
        lineno = 0
        prevline = ''
        content = strip_comments(raw)
        lines = content.split('\n')
        while lines and lines[-1] == '':
            lines.pop()
        for line in lines:
            lineno += 1
            line = re.sub(r'\s*$', '', line)
            if line == '':
                continue
            if re.match(r'^#(define|ifdef|endif)', line):
                continue
            if in_struct and subline > 0:
                if line.endswith(';'):
                    line = prevline + line
                    prevline = ''
                elif prevline == '' and ATTR_LINE_RE.match(line):
                    pass
                else:
                    prevline += line + ' '
                    continue
            if in_struct:
                subline += 1
                if subline == 1:
                    is_node_struct = False
                    supertype = None
                    if line == '{':
                        continue
                    raise NodeGenError('%s:%d: expected opening brace' % (infile, lineno))
                m = ATTR_LINE_RE.match(line) if subline == 2 else None
                if m:
                    node_attrs = m.group(1)
                    node_attrs_lineno = lineno
                    subline -= 1
                    continue
                if subline == 2:
                    if re.match(r'^\s*NodeTag\s+type;', line):
                        is_node_struct = True
                        continue
                    m = re.search(r'\s*(\w+)\s+(\w+);', line)
                    if m and m.group(1) in self.node_types:
                        is_node_struct = True
                        supertype = m.group(1)
                        supertype_field = m.group(2)
                        continue
                if re.match(r'^\}\s*(?:' + re.escape(in_struct) + r'\s*)?;$', line):
                    if is_node_struct:
                        self._end_node_struct(infile, in_struct, node_attrs, node_attrs_lineno, supertype,
                                              supertype_field, my_fields, my_types, my_attrs)
                    in_struct = None
                    node_attrs = ''
                    my_fields = []
                    my_types = {}
                    my_attrs = {}
                    continue
                m = FIELD_RE.match(line)
                if m:
                    if is_node_struct:
                        ftype, name, array_size, attrs = m.group(1), m.group(2), m.group(3), m.group(4)
                        ftype = re.sub(r'^const\s*', '', ftype)
                        ftype = re.sub(r'\s*$', '', ftype)
                        ftype = re.sub(r'\s+\*$', '*', ftype)
                        ftype = re.sub(r'\s+\*\*$', '**', ftype)
                        if ftype == '':
                            raise NodeGenError('%s:%d: cannot parse data type in "%s"' % (infile, lineno, line))
                        alist = []
                        if attrs:
                            alist = re.split(r',\s*', attrs)
                            for a in alist:
                                if not (re.match(r'^array_size\(\w+\)$', a) or re.match(r'^copy_as\(\w+\)$', a)
                                        or re.match(r'^read_as\(\w+\)$', a) or a in FIELD_ATTRS):
                                    raise NodeGenError('%s:%d: unrecognized attribute "%s"' % (infile, lineno, a))
                        if array_size:
                            ftype = ftype + array_size
                        my_fields.append(name)
                        my_types[name] = ftype
                        my_attrs[name] = alist
                    continue
                m = FUNCPTR_RE.match(line)
                if m:
                    if is_node_struct:
                        name, attrs = m.group(2), m.group(4)
                        alist = []
                        if attrs:
                            alist = re.split(r',\s*', attrs)
                            for a in alist:
                                if not (re.match(r'^copy_as\(\w+\)$', a) or re.match(r'^read_as\(\w+\)$', a)
                                        or a in ('equal_ignore', 'read_write_ignore')):
                                    raise NodeGenError('%s:%d: unrecognized attribute "%s"' % (infile, lineno, a))
                        my_fields.append(name)
                        my_types[name] = 'function pointer'
                        my_attrs[name] = alist
                    continue
                raise NodeGenError('%s:%d: could not parse "%s"' % (infile, lineno, line))
            else:
                m = re.match(r'^(?:typedef )?struct (\w+)$', line)
                if m and m.group(1) != 'Node':
                    in_struct = m.group(1)
                    in_struct_lineno = lineno
                    subline = 0
                    continue
                m = re.match(r'^typedef (\w+) (\w+);$', line)
                if m and m.group(1) in self.node_types:
                    alias, n = m.group(1), m.group(2)
                    self.node_types.append(n)
                    src = self.info[alias]
                    self.info[n] = {'fields': list(src['fields']), 'types': dict(src['types']),
                                    'attrs': dict(src['attrs'])}
                    self.alias_of[n] = alias
                    self.node_file[n] = infile
                    continue
                m = re.match(r'^typedef enum (\w+)(\s*/\*.*)?$', line)
                if m:
                    self.enum_types.append(m.group(1))
        if in_struct:
            raise NodeGenError('%s:%d: could not find closing brace for struct "%s"'
                               % (infile, in_struct_lineno, in_struct))

    def _end_node_struct(self, infile, n, node_attrs, node_attrs_lineno, supertype, supertype_field,
                         my_fields, my_types, my_attrs):
        for attr in (re.split(r',\s*', node_attrs) if node_attrs != '' else []):
            if attr == 'abstract':
                self.abstract_types.append(n)
            elif attr == 'custom_copy_equal':
                self.custom_copy_equal.append(n)
            elif attr == 'custom_read_write':
                self.custom_read_write.append(n)
            elif attr == 'custom_query_jumble':
                self.custom_query_jumble.append(n)
            elif attr == 'no_copy':
                self.no_copy.append(n)
            elif attr == 'no_equal':
                self.no_equal.append(n)
            elif attr == 'no_copy_equal':
                self.no_copy.append(n)
                self.no_equal.append(n)
            elif attr == 'no_query_jumble':
                self.no_query_jumble.append(n)
            elif attr == 'no_read':
                self.no_read.append(n)
            elif attr == 'nodetag_only':
                self.nodetag_only.append(n)
            elif attr == 'special_read_write':
                self.special_read_write.append(n)
            elif re.match(r'^nodetag_number\((\d+)\)$', attr):
                self.manual_nodetag_number[n] = re.match(r'^nodetag_number\((\d+)\)$', attr).group(1)
            else:
                raise NodeGenError('%s:%d: unrecognized attribute "%s"' % (infile, node_attrs_lineno, attr))
        self.node_types.append(n)
        f = list(my_fields)
        ft = dict(my_types)
        fa = dict(my_attrs)
        if supertype:
            superfields = []
            sup = self.info[supertype]
            for sf in sup['fields']:
                fn = '%s.%s' % (supertype_field, sf)
                superfields.append(fn)
                ft[fn] = sup['types'][sf]
                if sup['attrs'].get(sf):
                    fa[fn] = [re.sub(r'array_size\((\w+)\)', r'array_size(%s.\1)' % supertype_field, a, count=1)
                              for a in sup['attrs'][sf]]
            f = superfields + f
            self.supertype_of[n] = (supertype, supertype_field)
        self.info[n] = {'fields': f, 'types': ft, 'attrs': fa}
        self.node_file[n] = infile
        if infile in NODETAG_ONLY_FILES:
            self.nodetag_only.append(n)
        if supertype:
            if supertype in self.no_copy:
                self.no_copy.append(n)
            if supertype in self.no_equal:
                self.no_equal.append(n)
            if supertype in self.no_read:
                self.no_read.append(n)
            if supertype in self.no_query_jumble:
                self.no_query_jumble.append(n)

    def attrs(self, n, f):
        # Perl autovivifies a missing attrs entry (a supertype field without attributes) as an empty list
        return self.info[n]['attrs'].get(f) or []

    # ------------------------------------------------------------------------------------------------
    # derived data shared by the C and the Loup emitters

    def node_tags(self):
        """[(name, tag number)] in nodetags.h order."""
        out = []
        tagno = 0
        for n in self.node_types + EXTRA_TAGS:
            if n in self.abstract_types:
                continue
            if n in self.manual_nodetag_number:
                out.append((n, int(self.manual_nodetag_number[n]), self.manual_nodetag_number[n]))
            else:
                tagno += 1
                out.append((n, tagno, str(tagno)))
        return out

    def is_node_type_ref(self, t):
        m = re.match(r'^(\w+)\*$', t) or re.match(r'^struct\s+(\w+)\*$', t)
        if m and m.group(1) in self.node_types:
            return m.group(1)
        return None

    # ------------------------------------------------------------------------------------------------
    # the C outputs

    def c_outputs(self):
        out = {}
        nt = [HEADER_COMMENT % 'nodetags.h']
        for n, _, numtxt in self.node_tags():
            nt.append('\tT_%s = %s,\n' % (n, numtxt))
        out['nodetags.h'] = ''.join(nt)
        node_includes = ''.join('#include "%s"\n' % f for f in sorted(ALL_INPUT_FILES))
        self._copy_equal(out, node_includes)
        self._out_read(out, node_includes)
        self._jumble(out, node_includes)
        return out

    def _copy_equal(self, out, node_includes):
        cff = [HEADER_COMMENT % 'copyfuncs.funcs.c', node_includes]
        eff = [HEADER_COMMENT % 'equalfuncs.funcs.c', node_includes]
        cfs = [HEADER_COMMENT % 'copyfuncs.switch.c']
        efs = [HEADER_COMMENT % 'equalfuncs.switch.c']
        for n in self.node_types:
            if n in self.abstract_types or n in self.nodetag_only:
                continue
            struct_no_copy = n in self.no_copy
            struct_no_equal = n in self.no_equal
            if struct_no_copy and struct_no_equal:
                continue
            if not struct_no_copy:
                cfs.append('\t\tcase T_%s:\n\t\t\tretval = _copy%s(from);\n\t\t\tbreak;\n' % (n, n))
            if not struct_no_equal:
                efs.append('\t\tcase T_%s:\n\t\t\tretval = _equal%s(a, b);\n\t\t\tbreak;\n' % (n, n))
            if n in self.custom_copy_equal:
                continue
            if not struct_no_copy:
                cff.append('\nstatic %s *\n_copy%s(const %s *from)\n{\n\t%s *newnode = makeNode(%s);\n\n'
                           % (n, n, n, n, n))
            if not struct_no_equal:
                eff.append('\nstatic bool\n_equal%s(const %s *a, const %s *b)\n{\n' % (n, n, n))
            previous = set()
            for f in self.info[n]['fields']:
                t = self.info[n]['types'][f]
                a = self.attrs(n, f)
                copy_ignore = struct_no_copy
                equal_ignore = struct_no_equal
                array_size_field = None
                copy_as_field = None
                copy_as_scalar = False
                equal_as_scalar = False
                for at in a:
                    m = re.match(r'^array_size\(([\w.]+)\)$', at)
                    if m:
                        array_size_field = m.group(1)
                        if array_size_field not in previous:
                            raise NodeGenError('array size field %s for field %s.%s must precede %s'
                                               % (array_size_field, n, f, f))
                        continue
                    m = re.match(r'^copy_as\(([\w.]+)\)$', at)
                    if m:
                        copy_as_field = m.group(1)
                    elif at == 'copy_as_scalar':
                        copy_as_scalar = True
                    elif at == 'equal_as_scalar':
                        equal_as_scalar = True
                    elif at == 'equal_ignore':
                        equal_ignore = True
                if copy_as_field is not None:
                    if not copy_ignore:
                        cff.append('\tnewnode->%s = %s;\n' % (f, copy_as_field))
                    copy_ignore = True
                elif copy_as_scalar:
                    if not copy_ignore:
                        cff.append('\tCOPY_SCALAR_FIELD(%s);\n' % f)
                    copy_ignore = True
                if equal_as_scalar:
                    if not equal_ignore:
                        eff.append('\tCOMPARE_SCALAR_FIELD(%s);\n' % f)
                    equal_ignore = True

                def both(cm, em):
                    if not copy_ignore:
                        cff.append(cm)
                    if not equal_ignore:
                        eff.append(em)

                m_arr = re.match(r'^(\w+)\*$', t)
                if t == 'char*':
                    both('\tCOPY_STRING_FIELD(%s);\n' % f, '\tCOMPARE_STRING_FIELD(%s);\n' % f)
                elif t in ('Bitmapset*', 'Relids'):
                    both('\tCOPY_BITMAPSET_FIELD(%s);\n' % f, '\tCOMPARE_BITMAPSET_FIELD(%s);\n' % f)
                elif t == 'ParseLoc':
                    both('\tCOPY_LOCATION_FIELD(%s);\n' % f, '\tCOMPARE_LOCATION_FIELD(%s);\n' % f)
                elif t in self.scalar_types or t in self.enum_types:
                    if not copy_ignore:
                        cff.append('\tCOPY_SCALAR_FIELD(%s);\n' % f)
                    if 'equal_ignore_if_zero' in a:
                        eff.append('\tif (a->%s != b->%s && a->%s != 0 && b->%s != 0)\n\t\treturn false;\n'
                                   % (f, f, f, f))
                    elif not (equal_ignore or t == 'CoercionForm'):
                        eff.append('\tCOMPARE_SCALAR_FIELD(%s);\n' % f)
                elif m_arr and m_arr.group(1) in self.scalar_types:
                    tt = m_arr.group(1)
                    if array_size_field is None:
                        raise NodeGenError('no array size defined for %s.%s of type %s' % (n, f, t))
                    if self.info[n]['types'][array_size_field] == 'List*':
                        both('\tCOPY_POINTER_FIELD(%s, list_length(from->%s) * sizeof(%s));\n'
                             % (f, array_size_field, tt),
                             '\tCOMPARE_POINTER_FIELD(%s, list_length(a->%s) * sizeof(%s));\n'
                             % (f, array_size_field, tt))
                    else:
                        both('\tCOPY_POINTER_FIELD(%s, from->%s * sizeof(%s));\n' % (f, array_size_field, tt),
                             '\tCOMPARE_POINTER_FIELD(%s, a->%s * sizeof(%s));\n' % (f, array_size_field, tt))
                elif t == 'function pointer':
                    both('\tCOPY_SCALAR_FIELD(%s);\n' % f, '\tCOMPARE_SCALAR_FIELD(%s);\n' % f)
                elif self.is_node_type_ref(t):
                    r = self.is_node_type_ref(t)
                    if (r in self.no_copy or r in self.nodetag_only) and r != 'List' and not copy_ignore:
                        raise NodeGenError('node type "%s" lacks copy support, which is required for struct '
                                           '"%s" field "%s"' % (r, n, f))
                    if (r in self.no_equal or r in self.nodetag_only) and r != 'List' and not equal_ignore:
                        raise NodeGenError('node type "%s" lacks equal support, which is required for struct '
                                           '"%s" field "%s"' % (r, n, f))
                    both('\tCOPY_NODE_FIELD(%s);\n' % f, '\tCOMPARE_NODE_FIELD(%s);\n' % f)
                elif re.match(r'^\w+\[\w+\]$', t):
                    both('\tCOPY_ARRAY_FIELD(%s);\n' % f, '\tCOMPARE_ARRAY_FIELD(%s);\n' % f)
                elif t in ('struct CustomPathMethods*', 'struct CustomScanMethods*'):
                    both('\tCOPY_SCALAR_FIELD(%s);\n' % f, '\tCOMPARE_SCALAR_FIELD(%s);\n' % f)
                else:
                    raise NodeGenError('could not handle type "%s" in struct "%s" field "%s"' % (t, n, f))
                previous.add(f)
            if not struct_no_copy:
                cff.append('\n\treturn newnode;\n}\n')
            if not struct_no_equal:
                eff.append('\n\treturn true;\n}\n')
        out['copyfuncs.funcs.c'] = ''.join(cff)
        out['equalfuncs.funcs.c'] = ''.join(eff)
        out['copyfuncs.switch.c'] = ''.join(cfs)
        out['equalfuncs.switch.c'] = ''.join(efs)

    def out_read_fields(self, n):
        """The per-field (kind, args...) list outfuncs/readfuncs process for node n, with the Perl's checks.
        Shared by the C emitter and the Loup emitter."""
        no_read = n in self.no_read
        res = []
        previous = set()
        for f in self.info[n]['fields']:
            t = self.info[n]['types'][f]
            a = self.attrs(n, f)
            array_size_field = None
            read_as_field = None
            rwi = False
            for at in a:
                m = re.match(r'^array_size\(([\w.]+)\)$', at)
                if m:
                    array_size_field = m.group(1)
                    if array_size_field not in previous and not no_read:
                        raise NodeGenError('array size field %s for field %s.%s must precede %s'
                                           % (array_size_field, n, f, f))
                    continue
                m = re.match(r'^read_as\(([\w.]+)\)$', at)
                if m:
                    read_as_field = m.group(1)
                elif at == 'read_write_ignore':
                    rwi = True
            if rwi:
                if no_read:
                    continue
                if read_as_field is not None:
                    res.append(('read_as_only', f, t, read_as_field))
                    continue
                raise NodeGenError('%s.%s must not be marked read_write_ignore' % (n, f))
            kind = None
            extra = None
            m_arr = re.match(r'^(\w+)(\*|\[\w+\])$', t)
            m_nodearr = re.match(r'^(\w+)\*\*$', t) or re.match(r'^struct\s+(\w+)\*\*$', t)
            if t == 'bool':
                kind = 'BOOL'
            elif t == 'ParseLoc':
                kind = 'LOCATION'
            elif t in ('int', 'int16', 'int32', 'AttrNumber', 'StrategyNumber'):
                kind = 'INT'
            elif t in ('uint32', 'BlockNumber', 'Index', 'SubTransactionId'):
                kind = 'UINT'
            elif t == 'int64':
                kind = 'INT64'
            elif t in ('uint64', 'AclMode'):
                kind = 'UINT64'
            elif t in ('Oid', 'RelFileNumber'):
                kind = 'OID'
            elif t == 'long':
                kind = 'LONG'
            elif t == 'char':
                kind = 'CHAR'
            elif t in ('double', 'Cardinality', 'Cost', 'Selectivity'):
                kind = 'FLOAT'
            elif t == 'QualCost':
                kind = 'QUALCOST'
            elif t == 'char*':
                kind = 'STRING'
            elif t in ('Bitmapset*', 'Relids'):
                kind = 'BITMAPSET'
            elif t in self.enum_types:
                kind = 'ENUM'
            elif m_arr and m_arr.group(1) in self.scalar_types:
                kind = 'ARRAY'
                if array_size_field is None:
                    raise NodeGenError('no array size defined for %s.%s of type %s' % (n, f, t))
                extra = (m_arr.group(1).upper(), array_size_field,
                         self.info[n]['types'][array_size_field] == 'List*')
            elif t == 'function pointer':
                if not no_read:
                    raise NodeGenError('cannot read function pointer in struct "%s" field "%s"' % (n, f))
                kind = None
            elif t == 'RelOptInfo*' and 'write_only_relids' in a:
                kind = 'W_RELIDS'
            elif t == 'PathTarget*' and 'write_only_nondefault_pathtarget' in a:
                kind = 'W_PATHTARGET'
            elif t == 'ParamPathInfo*' and 'write_only_req_outer' in a:
                kind = 'W_REQ_OUTER'
            elif self.is_node_type_ref(t):
                r = self.is_node_type_ref(t)
                if r in self.no_read_write or r in self.nodetag_only:
                    raise NodeGenError('node type "%s" lacks write support, which is required for struct "%s" '
                                       'field "%s"' % (r, n, f))
                if (r in self.no_read or r in self.nodetag_only) and not no_read:
                    raise NodeGenError('node type "%s" lacks read support, which is required for struct "%s" '
                                       'field "%s"' % (r, n, f))
                kind = 'NODE'
            elif m_nodearr and m_nodearr.group(1) in self.node_types:
                if array_size_field is None:
                    raise NodeGenError('no array size defined for %s.%s of type %s' % (n, f, t))
                kind = 'NODE_ARRAY'
                extra = ('NODE', array_size_field, self.info[n]['types'][array_size_field] == 'List*')
            elif t in ('struct CustomPathMethods*', 'struct CustomScanMethods*'):
                kind = 'METHODS'
            else:
                raise NodeGenError('could not handle type "%s" in struct "%s" field "%s"' % (t, n, f))
            res.append((kind, f, t, extra, read_as_field))
            previous.add(f)
        return res

    def out_read_nodes(self):
        for n in self.node_types:
            if n in self.abstract_types or n in self.nodetag_only or n in self.no_read_write \
                    or n in self.special_read_write:
                continue
            yield n

    def _out_read(self, out, node_includes):
        off = [HEADER_COMMENT % 'outfuncs.funcs.c', node_includes]
        rff = [HEADER_COMMENT % 'readfuncs.funcs.c', node_includes]
        ofs = [HEADER_COMMENT % 'outfuncs.switch.c']
        rfs = [HEADER_COMMENT % 'readfuncs.switch.c']
        for n in self.out_read_nodes():
            no_read = n in self.no_read
            N = n.upper()
            ofs.append('\t\t\tcase T_%s:\n\t\t\t\t_out%s(str, obj);\n\t\t\t\tbreak;\n' % (n, n))
            if not no_read:
                rfs.append('\tif (MATCH("%s", %d))\n\t\treturn (Node *) _read%s();\n' % (N, len(N), n))
            if n in self.custom_read_write:
                continue
            off.append('\nstatic void\n_out%s(StringInfo str, const %s *node)\n{\n\tWRITE_NODE_TYPE("%s");\n\n'
                       % (n, n, N))
            if not no_read:
                macro = 'READ_LOCALS' if self.info[n]['fields'] else 'READ_LOCALS_NO_FIELDS'
                rff.append('\nstatic %s *\n_read%s(void)\n{\n\t%s(%s);\n\n' % (n, n, macro, n))
            for item in self.out_read_fields(n):
                kind = item[0]
                f = item[1]
                if kind == 'read_as_only':
                    rff.append('\tlocal_node->%s = %s;\n' % (f, item[3]))
                    continue
                t, extra, read_as_field = item[2], item[3], item[4]
                if kind in ('BOOL', 'LOCATION', 'INT', 'UINT', 'INT64', 'UINT64', 'OID', 'LONG', 'CHAR', 'FLOAT',
                            'STRING', 'BITMAPSET', 'NODE'):
                    off.append('\tWRITE_%s_FIELD(%s);\n' % (kind, f))
                    if not no_read:
                        rff.append('\tREAD_%s_FIELD(%s);\n' % (kind, f))
                elif kind == 'QUALCOST':
                    off.append('\tWRITE_FLOAT_FIELD(%s.startup);\n' % f)
                    off.append('\tWRITE_FLOAT_FIELD(%s.per_tuple);\n' % f)
                    if not no_read:
                        rff.append('\tREAD_FLOAT_FIELD(%s.startup);\n' % f)
                        rff.append('\tREAD_FLOAT_FIELD(%s.per_tuple);\n' % f)
                elif kind == 'ENUM':
                    off.append('\tWRITE_ENUM_FIELD(%s, %s);\n' % (f, t))
                    if not no_read:
                        rff.append('\tREAD_ENUM_FIELD(%s, %s);\n' % (f, t))
                elif kind in ('ARRAY', 'NODE_ARRAY'):
                    tt, asf, is_list = extra
                    if is_list:
                        off.append('\tWRITE_%s_ARRAY(%s, list_length(node->%s));\n' % (tt, f, asf))
                        if not no_read:
                            rff.append('\tREAD_%s_ARRAY(%s, list_length(local_node->%s));\n' % (tt, f, asf))
                    else:
                        off.append('\tWRITE_%s_ARRAY(%s, node->%s);\n' % (tt, f, asf))
                        if not no_read:
                            rff.append('\tREAD_%s_ARRAY(%s, local_node->%s);\n' % (tt, f, asf))
                elif kind is None:
                    pass
                elif kind == 'W_RELIDS':
                    off.append('\tappendStringInfoString(str, " :parent_relids ");\n'
                               '\toutBitmapset(str, node->%s->relids);\n' % f)
                elif kind == 'W_PATHTARGET':
                    f2 = f.replace('pathtarget', 'parent', 1)
                    off.append('\tif (node->%s != node->%s->reltarget)\n\t\tWRITE_NODE_FIELD(%s);\n' % (f, f2, f))
                elif kind == 'W_REQ_OUTER':
                    off.append('\tappendStringInfoString(str, " :required_outer ");\n'
                               '\tif (node->%s)\n\t\toutBitmapset(str, node->%s->ppi_req_outer);\n'
                               '\telse\n\t\toutBitmapset(str, NULL);\n' % (f, f))
                elif kind == 'METHODS':
                    off.append('\n\t/* CustomName is a key to lookup CustomScanMethods */\n'
                               '\tappendStringInfoString(str, " :methods ");\n'
                               '\toutToken(str, node->methods->CustomName);\n')
                    if not no_read:
                        rff.append('\n\t{\n\t\t/* Lookup CustomScanMethods by CustomName */\n'
                                   '\t\tchar\t   *custom_name;\n'
                                   '\t\tconst CustomScanMethods *methods;\n'
                                   '\t\ttoken = pg_strtok(&length); /* skip methods: */\n'
                                   '\t\ttoken = pg_strtok(&length); /* CustomName */\n'
                                   '\t\tcustom_name = nullable_string(token, length);\n'
                                   '\t\tmethods = GetCustomScanMethods(custom_name, false);\n'
                                   '\t\tlocal_node->methods = methods;\n'
                                   '\t}\n')
                if read_as_field is not None and not no_read:
                    rff.append('\tlocal_node->%s = %s;\n' % (f, read_as_field))
            off.append('}\n')
            if not no_read:
                rff.append('\n\tREAD_DONE();\n}\n')
        out['outfuncs.funcs.c'] = ''.join(off)
        out['readfuncs.funcs.c'] = ''.join(rff)
        out['outfuncs.switch.c'] = ''.join(ofs)
        out['readfuncs.switch.c'] = ''.join(rfs)

    def _jumble(self, out, node_includes):
        jff = [HEADER_COMMENT % 'queryjumblefuncs.funcs.c', node_includes]
        jfs = [HEADER_COMMENT % 'queryjumblefuncs.switch.c']
        for n in self.node_types:
            if n in self.abstract_types or n in self.nodetag_only:
                continue
            nqj = n in self.no_query_jumble
            if not nqj:
                jfs.append('\t\t\tcase T_%s:\n\t\t\t\t_jumble%s(jstate, expr);\n\t\t\t\tbreak;\n' % (n, n))
            if n in self.custom_query_jumble:
                continue
            if not nqj:
                jff.append('\nstatic void\n_jumble%s(JumbleState *jstate, Node *node)\n{\n\t%s *expr = (%s *) node;\n\n'
                           % (n, n, n))
            for f in self.info[n]['fields']:
                t = self.info[n]['types'][f]
                a = self.attrs(n, f)
                ign = nqj
                custom = loc = squash = False
                for at in a:
                    if at == 'custom_query_jumble':
                        custom = True
                    if at == 'query_jumble_ignore':
                        ign = True
                    elif at == 'query_jumble_location':
                        loc = True
                    elif at == 'query_jumble_squash':
                        squash = True
                if ign:
                    continue
                if custom:
                    jff.append('\tJUMBLE_CUSTOM(%s, %s);\n' % (n, f))
                elif self.is_node_type_ref(t):
                    if squash:
                        jff.append('\tJUMBLE_ELEMENTS(%s, node);\n' % f)
                    else:
                        jff.append('\tJUMBLE_NODE(%s);\n' % f)
                elif t == 'ParseLoc':
                    if loc:
                        jff.append('\tJUMBLE_LOCATION(%s);\n' % f)
                elif t == 'char*':
                    jff.append('\tJUMBLE_STRING(%s);\n' % f)
                else:
                    jff.append('\tJUMBLE_FIELD(%s);\n' % f)
            if not self.info[n]['fields'] and not nqj:
                jff.append('\t(void) expr;\n')
            if not nqj:
                jff.append('}\n')
        out['queryjumblefuncs.funcs.c'] = ''.join(jff)
        out['queryjumblefuncs.switch.c'] = ''.join(jfs)
