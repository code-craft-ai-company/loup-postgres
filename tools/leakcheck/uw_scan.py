#!/usr/bin/env python3
"""uw_scan.py IR.ll: find raise edges (eh_uw_* blocks) that release a binding (loup_arc_release) BEFORE freeing
a lent count (list_free / value_release_rc / dict free) of a collection read from a field of that same binding:
loup#2648's use-after-free shape (the binding's finalizer value_drop-frees the field whatever its count).

Value identity is followed through the frame's allocas: `store %t, ptr %x.addr` where %t is `load %y.addr`
makes x a copy of y. A field read is `load (gep (inttoptr (load %x.addr)), off)`. Only bindings that hold a
call's result (a count the frame owns, so possibly the last one) are counted as released; UW_ALL=1 counts every
binding that is not a parameter. Heuristic: it does not know which callees can raise, so each finding is a site to
read (status/loup-asks/native-raise-edge-lent-field-freed.md). Get the IR with LOUP_DUMP_LLVM_IR=1 tools/build.sh
(the .ll is kept under .temp/loup/), or loup-llvm alone for a small program.
Print each finding's call with: tools/leakcheck/uw_scan.py IR.ll --site FUNC BLOCK."""
import os
import re
import sys
from collections import defaultdict

FRESH_ONLY = os.environ.get('UW_ALL') is None

re_def = re.compile(r'^define [^@]*@([^(]+)\(')
re_load_addr = re.compile(r'^\s*(%[\w.]+) = load i64, ptr (%[\w.]+\.addr)$')
re_store = re.compile(r'^\s*store i64 (%[\w.]+), ptr (%[\w.]+\.addr)$')
re_inttoptr = re.compile(r'^\s*(%[\w.]+) = inttoptr i64 (%[\w.]+) to ptr$')
re_gep = re.compile(r'^\s*(%[\w.]+) = getelementptr inbounds i8, ptr (%[\w.]+), i64 (\d+)$')
re_load_ptr = re.compile(r'^\s*(%[\w.]+) = load i64, ptr (%[\w.]+)$')
re_call = re.compile(r'call i64 @(loup_arc_release|__loup_runtime_list_free|__loup_runtime_value_release_rc|'
                     r'__loup_runtime_dict_free)\(i64 (%[\w.]+)')
re_label = re.compile(r'^([\w.]+):')
re_fresh = re.compile(r'^\s*(%[\w.]+) = call i64 @(?!__loup_runtime_list_retain|loup_arc_retain|__loup_runtime_str_share)')


def scan(lines, fname, out):
    # alias: alloca -> set of origin allocas (copies); temp -> description
    tmp_from_alloca = {}      # %t -> alloca it was loaded from
    tmp_ptr = {}              # %p (ptr) -> %t (int) it came from
    tmp_gep = {}              # %g -> (%p, off)
    tmp_field = {}            # %t -> (alloca of the object, off)
    alloca_copy = defaultdict(set)   # alloca -> allocas it was stored from (copy of)
    alloca_field = defaultdict(set)  # alloca -> (object alloca, off) stored into it
    param_allocas = set()            # allocas holding a parameter (a borrowed binding: never the last count)
    fresh_tmps = set()               # call results (a fresh count the frame owns)
    fresh_allocas = set()
    blocks = []
    cur = None
    for ln in lines:
        m = re_label.match(ln)
        if m:
            cur = [m.group(1), []]
            blocks.append(cur)
            continue
        if cur is not None:
            cur[1].append(ln)
        m = re_fresh.match(ln)
        if m:
            fresh_tmps.add(m.group(1))
        m = re_load_addr.match(ln)
        if m:
            tmp_from_alloca[m.group(1)] = m.group(2)
            continue
        m = re_store.match(ln)
        if m:
            t, a = m.group(1), m.group(2)
            if re.match(r'^%p\d+$', t):
                param_allocas.add(a)
            if t in fresh_tmps:
                fresh_allocas.add(a)
            if t in tmp_from_alloca:
                alloca_copy[a].add(tmp_from_alloca[t])
            if t in tmp_field:
                alloca_field[a].add(tmp_field[t])
            continue
        m = re_inttoptr.match(ln)
        if m:
            tmp_ptr[m.group(1)] = m.group(2)
            continue
        m = re_gep.match(ln)
        if m:
            tmp_gep[m.group(1)] = (m.group(2), int(m.group(3)))
            continue
        m = re_load_ptr.match(ln)
        if m and m.group(2) in tmp_gep:
            p, off = tmp_gep[m.group(2)]
            t = tmp_ptr.get(p)
            if t is not None and t in tmp_from_alloca:
                tmp_field[m.group(1)] = (tmp_from_alloca[t], off)

    def roots(a, seen=None):
        if seen is None:
            seen = set()
        if a in seen:
            return set()
        seen.add(a)
        r = {a}
        for b in alloca_copy.get(a, ()):
            r |= roots(b, seen)
        return r

    for name, body in blocks:
        if not name.startswith('eh_uw'):
            continue
        released = []   # allocas released by arc_release so far in this block
        for ln in body:
            m = re_call.search(ln)
            if not m:
                continue
            fn, t = m.group(1), m.group(2)
            a = tmp_from_alloca.get(t)
            if a is None:
                continue
            if fn == 'loup_arc_release':
                ra = roots(a)
                if not (ra & param_allocas) and (ra & fresh_allocas or not FRESH_ONLY):
                    released.append(a)
                continue
            for (obj, off) in alloca_field.get(a, ()):
                objroots = roots(obj)
                for r in released:
                    if roots(r) & objroots:
                        out.append(f'{fname} {name}: released {r} then {fn} of field +{off} of {obj}')


def site(path, func, block):
    """The lines before the branch to BLOCK in FUNC: the call whose raise edge it is."""
    lines = []
    inside = False
    with open(path) as f:
        for ln in f:
            if not inside and ln.startswith('define') and ('@' + func + '(') in ln:
                inside = True
            if inside:
                lines.append(ln.rstrip('\n'))
                if ln.startswith('}'):
                    break
    for i, ln in enumerate(lines):
        if ('label %' + block + ',') in ln:
            for l2 in lines[max(0, i - 40):i + 1]:
                if 'store i64 0, ptr' not in l2 and 'exc_active' not in l2:
                    print(l2)
            break


def main():
    if len(sys.argv) == 5 and sys.argv[2] == '--site':
        site(sys.argv[1], sys.argv[3], sys.argv[4])
        return
    out = []
    fname = None
    lines = []
    with open(sys.argv[1]) as f:
        for ln in f:
            ln = ln.rstrip('\n')
            if fname is None:
                m = re_def.match(ln)
                if m:
                    fname = m.group(1)
                    lines = []
                continue
            if ln == '}':
                scan(lines, fname, out)
                fname = None
                continue
            lines.append(ln)
    seen = set()
    for o in out:
        if o not in seen:
            seen.add(o)
            print(o)


main()
