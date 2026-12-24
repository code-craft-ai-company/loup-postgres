#!/usr/bin/env python3
"""
Random queries (joins, grouping, windows, set operations, subqueries, CTEs, INSERT / UPDATE / DELETE / MERGE) on the same
small tables of two servers, results compared. The generator only writes statements whose result does not depend on the
plan: aggregates over text have an ORDER BY, LIMIT stands behind an order over every column, no float sums.
With --plans the plans (EXPLAIN without costs) are compared too.

  python3 -I tests/harness/tools/fuzz_queries.py SEED COUNT --ref 'psql ...' --loup 'psql ...' [--plans]
"""
import argparse, random, re, subprocess, sys

SETUP = r"""
drop schema if exists fzq cascade; create schema fzq; set search_path = fzq;
create table t1 (id int primary key, a int, b int, t text, n numeric, d date, f bool);
create table t2 (id int primary key, a int, b int not null, t text, n numeric, d date, f bool);
create table t3 (id int, a int, b int, t varchar(10), n numeric(10,2), d date, f bool);
create table t4 (id int, a int, b int, t text, n numeric, d date, f bool) partition by range (a);
create table t4a partition of t4 for values from (minvalue) to (3);
create table t4b partition of t4 for values from (3) to (7);
create table t4c partition of t4 default;
create table t5 (id int, a int, b int, t text, n numeric, d date, f bool);
insert into t1 select i, nullif(i % 7, 3), i % 4, 'x' || i % 5, i / 4.0, date '2020-01-01' + i % 9, i % 3 = 0
  from generate_series(1, 60) i;
insert into t2 select i, nullif(i % 5, 0), i % 6, case when i % 8 <> 0 then 'x' || i % 9 end, nullif(i % 10, 4) * 1.5,
  date '2020-01-03' + i % 4, nullif(i % 4, 1) = 2 from generate_series(1, 40) i;
insert into t3 select nullif(i % 20, 7), i % 3, nullif(i % 11, 2), 'y' || i % 3, i % 13, null, i % 2 = 0
  from generate_series(1, 90) i;
insert into t4 select i, i % 10, i % 5, 'x' || i % 4, i * 0.1, date '2020-01-01' + i % 30, null from generate_series(1, 120) i;
insert into t4 values (200, null, 1, 'null', 0, null, true);
create index t1_a on t1 (a); create index t2_ab on t2 (a, b); create index t3_b on t3 (b desc) where a > 0;
create index t4_b on t4 (b); create index t1_t on t1 (lower(t));
create view v1 as select id, a + 1 as a, b, upper(t) as t, n, d, f from t1 where b < 3;
create view v2 as select max(id) as id, a, count(*)::int as b, min(t) as t, sum(n) as n, max(d) as d, bool_and(f) as f
  from t2 group by a;
analyze t1; analyze t2; analyze t3; analyze t4; analyze t5;
"""
COLS = [('id', 'int'), ('a', 'int'), ('b', 'int'), ('t', 'text'), ('n', 'numeric'), ('d', 'date'), ('f', 'bool')]
RELS = ['t1', 't1', 't2', 't2', 't3', 't4', 't5', 'v1', 'v2']
CONST = {'int': ['0', '1', '2', '3', '5', '(-1)', '10', '40'], 'text': ["'x1'", "'x2'", "'X3'", "'y1'", "''", "'zz'"],
         'numeric': ['0', '1.5', '2.50', '7', '(-3.25)'], 'date': ["date '2020-01-04'", "date '2020-01-10'"],
         'bool': ['true', 'false']}
TYPES = ['int', 'int', 'int', 'text', 'numeric', 'date', 'bool']


class Query:
    """One select: its text and output columns. `total`: its order is over every column."""
    def __init__(self, text, cols, total=False):
        self.text, self.cols, self.total = text, cols, total


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.n = 0

    def p(self, x): return self.r.random() < x

    def alias(self, k):
        self.n += 1
        return '%s%d' % (k, self.n)

    # ------------------------------------------------ expressions
    def const(self, t):
        if self.p(.07): return 'null::' + t
        c = self.r.choice(CONST[t])
        return c + '::text' if t == 'text' else c

    def expr(self, t, scope, depth=2, sub=True):
        r = self.r
        have = [c for c, ct in scope if ct == t]
        if depth <= 0 or self.p(.45):
            if have and self.p(.88): return r.choice(have)
            return self.const(t)
        e = lambda u: self.expr(u, scope, depth - 1, sub)
        k = r.random()
        if k < .08: return 'coalesce(%s, %s)' % (e(t), e(t))
        if k < .12: return 'nullif(%s, %s)' % (e(t), e(t))
        if k < .22: return 'case when %s then %s else %s end' % (self.cond(scope, depth - 1, sub), e(t), e(t))
        if k < .25 and t != 'bool': return '%s(%s, %s)' % (r.choice(['greatest', 'least']), e(t), e(t))
        if sub and k < .33 and scope: return self.scalar_subquery(t, scope, depth)
        if t == 'int':
            return r.choice([lambda: '(%s + %s)' % (e('int'), e('int')), lambda: '(%s - %s)' % (e('int'), e('int')),
                             lambda: 'length(%s)' % e('text'), lambda: 'abs(%s)' % e('int'),
                             lambda: '(%s %% 5)' % e('int'), lambda: '(%s - %s)' % (e('date'), e('date')),
                             lambda: 'extract(day from %s)::int' % e('date')])()
        if t == 'numeric':
            return r.choice([lambda: '(%s + %s)' % (e('numeric'), e('int')), lambda: '%s::numeric' % e('int'),
                             lambda: 'round(%s, 1)' % e('numeric'), lambda: '(%s * 2)' % e('numeric')])()
        if t == 'text':
            return r.choice([lambda: '(%s || %s)' % (e('text'), e('text')), lambda: 'upper(%s)' % e('text'),
                             lambda: 'lower(%s)' % e('text'), lambda: '%s::text' % e('int'),
                             lambda: 'substr(%s, 2)' % e('text'), lambda: "concat(%s, '-', %s)" % (e('int'), e('text'))])()
        if t == 'date': return '(%s + %s)' % (e('date'), r.choice(['1', '7', '-2']))
        return self.cond(scope, depth - 1, sub)

    def cond(self, scope, depth=2, sub=True):
        r = self.r
        k = r.random()
        if depth > 0 and k < .15:
            return '(%s %s %s)' % (self.cond(scope, depth - 1, sub), r.choice(['and', 'or']), self.cond(scope, depth - 1, sub))
        if depth > 0 and k < .2: return '(not %s)' % self.cond(scope, depth - 1, sub)
        t = r.choice(TYPES)
        a = self.expr(t, scope, min(depth, 1), False)
        if k < .3: return '(%s is %snull)' % (a, r.choice(['', 'not ']))
        if k < .37: return '(%s in (%s))' % (a, ', '.join(self.const(t) for _ in range(r.randint(1, 4))))
        if k < .41: return '(%s = any (array[%s]))' % (a, ', '.join(self.const(t) for _ in range(r.randint(1, 4))))
        if k < .46: return '(%s between %s and %s)' % (a, self.const(t), self.const(t))
        if k < .50: return "(%s like %s)" % (self.expr('text', scope, 0, False), r.choice(["'x%'", "'%1'", "'_2'", "'y1%'"]))
        if k < .54: return '((%s, %s) %s (%s, %s))' % (a, self.expr('int', scope, 0, False), r.choice(['=', '<', '>=']),
                                                     self.const(t), self.const('int'))
        if sub and depth > 0 and k < .72:
            kind = r.random()
            if kind < .5:
                q = self.simple(scope, None)
                return '(%sexists (%s))' % (r.choice(['', 'not ']), q.text)
            q = self.simple(scope if self.p(.4) else [], t)
            if kind < .8: return '(%s %sin (%s))' % (a, r.choice(['', '', 'not ']), q.text)
            return '(%s %s %s (%s))' % (a, r.choice(['=', '<', '<>', '>=']), r.choice(['any', 'all']), q.text)
        return '(%s %s %s)' % (a, r.choice(['=', '=', '=', '<', '>', '<=', '<>', 'is distinct from']),
                               self.expr(t, scope, min(depth, 1), False))

    def scalar_subquery(self, t, scope, depth):
        rel, s = self.table()
        inner = [c for c, ct in s if ct == t]
        if not inner: return self.const(t)
        agg = 'bool_or' if t == 'bool' else self.r.choice(['max', 'min'])
        q = 'select %s(%s) from %s' % (agg, self.r.choice(inner), rel)
        if self.p(.85): q += ' where ' + self.link(s, scope)
        return '(%s)' % q

    def link(self, s, scope):
        """A condition between a relation and what stands left of it (or outside)."""
        t = self.r.choice(['int', 'int', 'int', 'text', 'numeric', 'date'])
        a = [c for c, ct in s if ct == t]; b = [c for c, ct in scope if ct == t]
        if not a or not b: return self.cond(s + scope, 1, False)
        c = '%s %s %s' % (self.r.choice(a), '=' if self.p(.85) else self.r.choice(['<', '>=', '<>']), self.r.choice(b))
        if self.p(.25): c += ' and ' + self.cond(s + scope, 1, False)
        return c

    def simple(self, scope, t):
        """A small subquery that yields one column of type t (or anything for EXISTS)."""
        rel, s = self.table()
        out = '1' if t is None else self.expr(t, s, 1, False)
        q = 'select %s from %s' % (out, rel)
        if scope: q += ' where ' + self.link(s, scope)
        elif self.p(.6): q += ' where ' + self.cond(s, 1, False)
        return Query(q, [])

    # ------------------------------------------------ FROM
    def table(self, ctes=()):
        a = self.alias('r')
        if ctes and self.p(.5):
            name, cols = self.r.choice(ctes)
            return '%s %s' % (name, a), [('%s.%s' % (a, c), t) for c, t in cols]
        return '%s %s' % (self.r.choice(RELS), a), [('%s.%s' % (a, c), t) for c, t in COLS]

    def item(self, depth, ctes, scope):
        k = self.r.random()
        if depth > 0 and k < .18:
            a = self.alias('s')
            lateral = scope and self.p(.5)
            q = self.select(depth - 1, ctes, scope if lateral else [])
            return '%s(%s) %s' % ('lateral ' if lateral else '', q.text, a), [('%s.%s' % (a, c), t) for c, t in q.cols]
        if k < .22:
            a = self.alias('g')
            return 'generate_series(%s, %s) %s(x)' % (self.r.choice(['0', '1', '3']), self.r.choice(['2', '4', '6']), a), \
                [(a + '.x', 'int')]
        if k < .26:
            a = self.alias('v')
            rows = ['(%s, %s)' % (self.const('int'), self.const('text')) for _ in range(self.r.randint(1, 4))]
            return '(values %s) %s(x, y)' % (', '.join(rows), a), [(a + '.x', 'int'), (a + '.y', 'text')]
        return self.table(ctes)

    def from_(self, depth, ctes, outer):
        text, scope = self.item(depth, ctes, outer)
        for _ in range(self.r.choice([0, 0, 1, 1, 1, 2, 2, 3])):
            kind = self.r.choice(['join', 'join', 'left join', 'left join', 'right join', 'full join', 'cross'])
            lat = scope + outer if kind in ('join', 'left join') else []
            it, s = self.item(depth, ctes, lat)
            if kind == 'cross':
                if len(scope) > 14: continue
                text += ' cross join ' + it
            elif kind == 'full join':
                a = [c for c, t in s if t == 'int']; b = [c for c, t in scope if t == 'int']
                if not a or not b: continue
                text += ' full join %s on %s = %s' % (it, self.r.choice(a), self.r.choice(b))
            else:
                text += ' %s %s on %s' % (kind, it, self.link(s, scope))
            scope = scope + s
        return text, scope

    # ------------------------------------------------ SELECT
    def aggregate(self, scope):
        r = self.r
        flt = ' filter (where %s)' % self.cond(scope, 1, False) if self.p(.15) else ''
        k = r.random()
        if k < .2: return 'count(*)%s::int' % flt, 'int'
        if k < .3: return 'count(distinct %s)%s::int' % (self.expr(r.choice(TYPES), scope, 1, False), flt), 'int'
        if k < .45: return 'sum(%s)%s::int' % (self.expr('int', scope, 1, False), flt), 'int'
        if k < .55: return 'round(avg(%s)%s, 3)' % (self.expr('numeric', scope, 1, False), flt), 'numeric'
        if k < .62: return 'bool_or(%s)%s' % (self.cond(scope, 1, False), flt), 'bool'
        if k < .72:
            e = self.expr('text', scope, 1, False)
            return "string_agg(%s, ',' order by %s%s)%s" % (e, e, r.choice(['', ' desc', ' nulls first']), flt), 'text'
        if k < .76:
            return 'percentile_disc(0.5) within group (order by %s)%s' % (self.expr('int', scope, 1, False), flt), 'int'
        t = r.choice(['int', 'text', 'numeric', 'date'])
        return '%s(%s)%s' % (r.choice(['min', 'max']), self.expr(t, scope, 1, False), flt), t

    def window(self, scope):
        r = self.r
        part = 'partition by %s ' % self.expr(r.choice(TYPES), scope, 1, False) if self.p(.6) else ''
        key = self.expr('int', scope, 1, False)
        # (an order by a constant would be a column number only at the top level; here it is just a constant)
        frame = r.choice(['', '', ' range between 2 preceding and current row',
                          ' groups between 1 preceding and 1 following', ' range between current row and unbounded following',
                          ' groups between unbounded preceding and current row exclude group'])
        over = ' over (%sorder by %s%s%s)' % (part, key, '' if frame else r.choice(['', ' desc', ' nulls first']), frame)
        k = r.random()
        if k < .3: return r.choice(['rank()', 'dense_rank()']) + over + '::int', 'int'
        if k < .5: return 'count(*)' + over + '::int', 'int'
        if k < .7: return 'sum(%s)' % self.expr('int', scope, 1, False) + over + '::int', 'int'
        if k < .8: return '%s(%s)' % (r.choice(['first_value', 'last_value']), key) + over, 'int'
        return '%s(%s)' % (r.choice(['min', 'max']), self.expr('text', scope, 1, False)) + over, 'text'

    def select(self, depth, ctes=(), outer=()):
        r = self.r
        outer = list(outer)
        if depth > 0 and self.p(.1) and not outer: return self.setop(depth, ctes)
        frm, scope = self.from_(depth, ctes, outer)
        q = ''
        where = ''
        if self.p(.6): where = ' where ' + self.cond(scope + outer, 2)
        cols = []; exprs = []
        kind = r.random()
        n = r.randint(1, 4)
        tail = ''
        if kind < .3:
            keys = [(self.expr(t, scope, 1, False), t) for t in r.sample(['int', 'text', 'bool', 'date'], r.randint(1, 2))]
            # a key without a column would be a constant: GROUP BY 1 means the first column
            keys = [(e, t) for e, t in keys if re.search(r'\b[rsgv]\d+\.', e)]
            if keys:
                exprs = list(keys)
                g = ', '.join(e for e, _ in keys)
                g = r.choice([g] * 5 + ['rollup (%s)' % g, 'cube (%s)' % g, 'grouping sets ((%s), ())' % g])
                exprs += [self.aggregate(scope) for _ in range(r.randint(1, 3))]
                tail = ' group by ' + g
                if self.p(.25): tail += ' having count(*) %s %s' % (r.choice(['>', '<', '<>']), r.choice(['1', '3', '10']))
        elif kind < .42:
            exprs = [self.aggregate(scope) for _ in range(n)]
        elif kind < .58:
            exprs = [(self.expr(t, scope, 1), t) for t in r.choices(TYPES, k=n)] + [self.window(scope)]
        if not exprs: exprs = [(self.expr(t, scope + outer, 2), t) for t in r.choices(TYPES, k=n)]
        names = ['c%d' % (i + 1) for i in range(len(exprs))]
        distinct = 'distinct ' if kind >= .42 and self.p(.12) else ''
        q = 'select %s%s from %s%s%s' % (distinct, ', '.join('%s as %s' % (e, c) for (e, _), c in zip(exprs, names)), frm,
                                         where, tail)
        total = False
        if self.p(.3):
            q += ' order by ' + ', '.join('%d%s' % (i + 1, r.choice(['', '', ' desc', ' nulls first', ' desc nulls last']))
                                          for i in range(len(exprs)))
            total = True
            if self.p(.6): q += ' limit %d' % r.choice([0, 1, 5, 20])
            if self.p(.2): q += ' offset %d' % r.choice([1, 3])
        return Query(q, [(c, t) for c, (_, t) in zip(names, exprs)], total)

    def setop(self, depth, ctes):
        ts = self.r.choices(TYPES, k=self.r.randint(1, 3))
        names = ['c%d' % (i + 1) for i in range(len(ts))]
        parts = []
        for _ in range(self.r.choice([2, 2, 3])):
            f, s = self.from_(depth - 1, ctes, [])
            w = ' where ' + self.cond(s, 1) if self.p(.5) else ''
            parts.append('select %s from %s%s' % (', '.join('%s as %s' % (self.expr(t, s, 1), c) for t, c in zip(ts, names)), f, w))
        q = parts[0]
        for x in parts[1:]:
            q += ' %s %s' % (self.r.choice(['union', 'union all', 'union all', 'except', 'intersect', 'except all',
                                            'intersect all']), x)
        total = self.p(.4)
        if total: q += ' order by ' + ', '.join(str(i + 1) for i in range(len(ts))) + (' limit 7' if self.p(.5) else '')
        return Query(q, list(zip(names, ts)), total)

    def top(self):
        ctes = []; w = []
        rec = False
        if self.p(.2):
            for _ in range(self.r.choice([1, 1, 2])):
                name = self.alias('w')
                if self.p(.2):
                    rec = True
                    w.append('%s as (select 1 as x, 1 as y union %sselect x + 1, y + b from %s join t2 on t2.id = x where x < 9)'
                             % (name, self.r.choice(['', 'all ']), name))
                    ctes.append((name, [('x', 'int'), ('y', 'int')]))
                    continue
                q = self.select(1, ctes)
                w.append('%s as %s(%s)' % (name, self.r.choice(['', '', 'materialized ', 'not materialized ']), q.text))
                ctes.append((name, q.cols))
        q = self.select(self.r.choice([0, 1, 1, 2]), ctes)
        if w: q.text = 'with %s%s %s' % ('recursive ' if rec else '', ', '.join(w), q.text)
        return q

    # ------------------------------------------------ data changes
    def dml(self):
        r = self.r
        t = r.choice(['t1', 't2', 't3', 't4'])
        s = [('t.' + c, ct) for c, ct in COLS]
        sets = [c for c in r.sample(COLS[1:], r.randint(1, 3)) if not (t == 't2' and c[0] == 'b')] or [('n', 'numeric')]
        fit = lambda c, ct, e: 'left(%s, 10)' % e if t == 't3' and c == 't' else e
        ret = ' returning t.id, t.a, t.b, t.t, t.n, t.d, t.f'
        k = r.random()
        if k < .3:
            src = ' from t1 o where o.id = t.id and ' if self.p(.4) else ' where '
            sc = s + ([('o.' + c, ct) for c, ct in COLS] if 'from' in src else [])
            if self.p(.3): ret = ' returning old.id, old.a, new.a as na, new.t, new.n, new.b, new.d, new.f'
            q = 'update %s t set %s%s%s%s' % (t, ', '.join('%s = %s' % (c, fit(c, ct, self.expr(ct, sc, 2))) for c, ct in sets),
                                              src, self.cond(sc, 2), ret)
        elif k < .5:
            using = ' using t2 o where o.id = t.id and ' if self.p(.4) else ' where '
            sc = s + ([('o.' + c, ct) for c, ct in COLS] if 'using' in using else [])
            q = 'delete from %s t%s%s%s' % (t, using, self.cond(sc, 2), ret)
        elif k < .7:
            o = [('o.' + c, ct) for c, ct in COLS]
            vals = ', '.join(('coalesce(%s, 0)' if c == 'b' else '%s') % fit(c, ct, self.expr(ct, o, 1)) for c, ct in COLS[1:])
            conf = ''
            if t in ('t1', 't2'):
                conf = r.choice([' on conflict (id) do nothing', ' on conflict (id) do update set a = excluded.a + 1, t = t.t'
                                 " || 'u' where t.b < 3"])
            q = 'insert into %s as t select o.id + 30, %s from %s o where %s%s%s' % (
                t, vals, r.choice(['t1', 't2']), self.cond(o, 1, False), conf, ret)
        else:
            o = [('o.' + c, ct) for c, ct in COLS]
            both = s + o
            acts = []
            for _ in range(r.randint(1, 2)):
                acts.append('when matched and %s then %s' % (self.cond(both, 1, False), r.choice(['delete', 'do nothing',
                    'update set %s' % ', '.join('%s = %s' % (c, fit(c, ct, self.expr(ct, both, 1, False))) for c, ct in sets)])))
            if self.p(.7):
                acts.append('when not matched then insert values (o.id + 500, %s)' % ', '.join(
                    ('coalesce(%s, 0)' if c == 'b' else '%s') % fit(c, ct, self.expr(ct, o, 1, False)) for c, ct in COLS[1:]))
            if self.p(.3): acts.append('when not matched by source and %s then delete' % self.cond(s, 1, False))
            q = 'merge into %s t using (select * from %s where id < 50) o on t.id = o.id %s returning merge_action(), t.*' % (
                t, r.choice(['t1', 't2']), ' '.join(acts))
        return Query(q, [])


def psql(cmd, sql, timeout=900):
    r = subprocess.run(cmd, input=sql, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    return r.stdout


def same(q, x, y, exact):
    if x is None or y is None: return False
    if not exact: x, y = sorted(x), sorted(y)
    if x == y: return True
    # which of two equal numerics (1.0 and 1.00) stands for a group depends on the plan
    if not re.search(r'distinct|group by|union|intersect|except', q): return False
    z = lambda l: re.sub(r'(\.\d*?)0+(?!\d)', r'\1', l).replace('.|', '|')
    x, y = [z(l) for l in x], [z(l) for l in y]
    return x == y if exact else sorted(x) == sorted(y)


def split(out):
    d = {}; cur = None
    for l in out.splitlines():
        m = re.match(r'^#(\w+)$', l)
        if m: cur = m.group(1); d[cur] = []
        elif cur is not None: d[cur].append(l)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('seed', type=int); ap.add_argument('count', type=int)
    ap.add_argument('--ref', required=True); ap.add_argument('--loup')
    ap.add_argument('--batch', type=int, default=100); ap.add_argument('--plans', action='store_true')
    ap.add_argument('--restart', help='shell command that starts the server again after a crash')
    ap.add_argument('--skip', help='regular expression: answers of the server that are not reported (known gaps)')
    ap.add_argument('--errors', action='store_true', help='only run on the reference and show the statements that fail there')
    a = ap.parse_args()
    g = Gen(a.seed)
    print(''.join(l + '\n' for l in psql(a.ref + ' -q', SETUP).splitlines() if 'ERROR' in l), end='')
    if a.loup: psql(a.loup + ' -q', SETUP)
    head = "set search_path = fzq; set statement_timeout = '20s';\n\\pset null '~'\n\\pset pager off\n"
    total = bad = plans = failed = skipped = 0
    for start in range(0, a.count, a.batch):
        qs = [g.dml() if g.p(.2) else g.top() for _ in range(a.batch)]
        sql = [head]
        for i, q in enumerate(qs):
            if a.plans: sql.append('\\echo #p%d\nexplain (costs off) %s;\n' % (i, q.text))
            if q.cols: sql.append('\\echo #%d\n%s;\n' % (i, q.text))
            else:
                t = re.match(r'(?:update|delete from|insert into|merge into) (\w+)', q.text).group(1)
                sql.append('begin;\n\\echo #%d\n%s;\n\\echo #%da\nselect * from %s order by id, a, b, t, n, d, f;\nrollback;\n'
                           % (i, q.text, i, t))
        sql = ''.join(sql)
        want = split(psql(a.ref + ' -Atq', sql))
        got = split(psql(a.loup + ' -Atq', sql)) if a.loup else {}
        lost = False
        for i, q in enumerate(qs):
            total += 1
            w = want.get(str(i), [])
            if any('ERROR' in l for l in w):
                failed += 1
                if a.errors: print('=== %s;\n%s\n' % (q.text, '\n'.join(w[:4])))
            if not a.loup: continue
            for k, exact in ((str(i), q.total), (str(i) + 'a', True), ('p%d' % i, True)):
                x, y = want.get(k), got.get(k)
                if x is None and y is None: continue
                timeout = any('statement timeout' in l for l in (x or []) + (y or []))
                if same(q.text, x, y, exact): continue
                if a.skip and y and any(re.search(a.skip, l) for l in y): skipped += 1; continue
                if k[0] == 'p': plans += 1
                else: bad += 1
                print('=== %s%s;\n--- reference (%s)\n%s\n--- loup (%s)\n%s\n' % ('PLAN ' if k[0] == 'p' else
                    'TIMEOUT ' if timeout else '', q.text, len(x or []), '\n'.join((x or [])[:40]), len(y or []),
                    '\n'.join((y or ['none'])[:40])), flush=True)
                if y is None or any('server closed the connection' in l or 'connection to server' in l for l in y): lost = True
                break
            if lost:
                print('!!! connection lost', flush=True)
                if a.restart:
                    subprocess.run(a.restart, shell=True)
                    psql(a.loup + ' -q', SETUP)
                break
    print('%d statements, %d fail on the reference, %d results and %d plans differ, %d skipped' % (total, failed, bad, plans,
                                                                                                  skipped))


if __name__ == '__main__': main()
