"""Generate the expectations of tests/unit/ruleutils/viewdef_test.lpscr and generated_viewdef_system_test.lpscr
from a running PostgreSQL 19.0 reference server (pg_get_viewdef of views made from the same queries).

    python3 -I tools/ruleutils/gen_viewdef_tests.py PORT    # the reference listens on 127.0.0.1:PORT and has a
                                                            # database named deparse (createdb deparse)
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PSQL = os.path.join(ROOT, 'third_party/pg-ref/bin/psql')
SV = os.path.join(ROOT, 'third_party/postgresql-19.0/src/backend/catalog/system_views.sql')
OUT = os.path.join(ROOT, 'tests/unit/ruleutils/viewdef_test.lpscr')
PORT = sys.argv[1] if len(sys.argv) > 1 else '54891'

QUERIES = [
    ("simple", "select relname, relkind from pg_class where relnamespace = 11"),
    ("join_on", "select c.relname, n.nspname from pg_class c join pg_namespace n on n.oid = c.relnamespace "
                "where c.relkind = 'r' order by 1"),
    ("group_having", "select count(*) as n, relkind from pg_class group by relkind having count(*) > 1"),
    ("star", "select * from pg_namespace"),
    ("setops", "select oid from pg_class union select oid from pg_type except select 1::oid"),
    ("setops_nested", "select oid from pg_class union all (select oid from pg_type intersect select oid from pg_proc)"),
    ("cte", "with x as (select oid, relname from pg_class) select relname from x where oid > 100"),
    ("cte_recursive", "with recursive r(n) as (select 1 union all select n + 1 from r where n < 10) select n from r"),
    ("scalar_sublink", "select relname, (select count(*) from pg_attribute a where a.attrelid = c.oid) as natts "
                       "from pg_class c"),
    ("in_exists", "select relname from pg_class where oid in (select attrelid from pg_attribute) and "
                  "exists (select 1 from pg_type t where t.typrelid = pg_class.oid)"),
    ("using_join", "select * from (select oid as a, relname as b from pg_class) s(x, y) "
                   "join (select oid as x from pg_type) t using (x)"),
    ("left_join_using", "select relname, typname from pg_class c left join pg_type t on t.oid = c.reltype "
                        "full join pg_namespace n on n.oid = c.relnamespace"),
    ("window", "select relname, rank() over (partition by relkind order by relname), sum(relpages) over w "
               "from pg_class window w as (order by oid)"),
    ("distinct_on", "select distinct on (relkind) relkind, relname from pg_class order by relkind, relname desc "
                    "limit 5 offset 2"),
    ("distinct", "select distinct relkind from pg_class"),
    ("values", "values (1, 'a'), (2, 'b')"),
    ("values_alias", "select * from (values (1, 'a'), (2, 'b')) v(x, y)"),
    ("grouping_sets", "select relkind, relpersistence, count(*) from pg_class group by rollup(relkind), "
                      "cube(relpersistence)"),
    ("srf", "select x from generate_series(1, 10) x"),
    ("srf_ordinality", "select * from generate_series(1, 3) with ordinality as g(v, n)"),
    ("case_concat", "select case when relkind = 'r' then 'table' else 'other' end as k, relname::text || '_x' as n "
                    "from pg_class"),
    ("any_like", "select relname from pg_class c where c.relkind = any (array['r', 'v']) and c.relname like 'pg%'"),
    ("order_desc", "select oid::regclass, relacl is null from pg_class order by 1 desc nulls last"),
    ("wide", "select oid, relname, relnamespace, reltype, reloftype, relowner, relam, relfilenode, reltablespace "
             "from pg_class"),
    ("self_join", "select a.relname, b.relname as toasted from pg_class a, pg_class b where a.oid = b.reltoastrelid"),
    ("cross_join", "select 1 as one from pg_am cross join pg_language"),
    ("lateral", "select c.relname, x.attname from pg_class c, lateral (select attname from pg_attribute "
                "where attrelid = c.oid limit 1) x"),
    ("agg_order", "select string_agg(relname, ',' order by relname desc) from pg_class"),
    ("no_from", "select 1 as a, 'x'::text as b"),
    ("not_in", "select relname from pg_class where oid not in (select attrelid from pg_attribute where attnum > 3)"),
    ("row_compare", "select relname from pg_class where (oid, relname) > all (select oid, typname from pg_type)"),
    ("limit_all", "select relname from pg_class limit all"),
    ("fetch_ties", "select relname from pg_class order by relname fetch first 3 rows with ties"),
    ("orderby_conflict", "select relkind as relname from pg_class order by relname"),
    ("nested_join", "select c.relname, a.rolname from pg_class c join (pg_namespace n join pg_authid a on a.oid = n.nspowner) "
                    "on n.oid = c.relnamespace"),
    ("named_join", "select j.relname, j.nspname from (pg_class c join pg_namespace n on n.oid = c.relnamespace) as j"),
    ("array_sublink", "select array(select relname from pg_class order by 1) as names"),
]

# The system views (system_views.sql) whose query analyses over the bootstrap catalog alone (no other view).
EXCLUDED = set(sys.argv[1:]) or {
    "pg_user", "pg_stat_sys_tables", "pg_stat_xact_sys_tables", "pg_stat_user_tables", "pg_stat_xact_user_tables",
    "pg_statio_sys_tables", "pg_statio_user_tables", "pg_stat_sys_indexes", "pg_stat_user_indexes",
    "pg_statio_sys_indexes", "pg_statio_user_indexes", "pg_statio_sys_sequences", "pg_statio_user_sequences",
    "pg_stat_replication_slots", "pg_stat_progress_cluster"}
OUT_SYS = OUT.replace('viewdef_test.lpscr', 'generated_viewdef_system_test.lpscr')


def all_system_views():
    return re.findall(r'^CREATE VIEW (\w+)(?: WITH \([^)]*\))? AS$', open(SV).read(), re.M)


def psql(sql, db='deparse'):
    r = subprocess.run([PSQL, '-h', '127.0.0.1', '-p', PORT, '-d', db, '-X', '-A', '-t', '-v', 'ON_ERROR_STOP=1',
                        '-c', sql], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        sys.exit(1)
    out = r.stdout
    if out.endswith('\n'):
        out = out[:-1]
    return out


def viewdef(oidexpr, pretty):
    # one row, one column; psql -A -t prints it raw (newlines included)
    return psql("select pg_get_viewdef(%s, %s)" % (oidexpr, 'true' if pretty else 'false'))


def lit1(s, esc_nl):
    s = s.replace('\\', '\\\\').replace('"', '\\"')
    return '"' + s.replace('\n', '\\\\n' if esc_nl else '\\n') + '"'


def lit(s, esc_nl=False):
    chunks = [s[i:i + 84] for i in range(0, len(s), 84)] or ['']
    return ' +\n        '.join(lit1(c, esc_nl) for c in chunks)


def system_view_sql(name):
    text = open(SV).read()
    m = re.search(r'^CREATE VIEW %s(?: WITH \([^)]*\))? AS\n(.*?);\n' % name, text, re.S | re.M)
    body = m.group(1)
    body = re.sub(r'--[^\n]*', '', body)
    return ' '.join(body.split())


def main():
    cases = []
    for i, (name, q) in enumerate(QUERIES):
        v = "v_" + name
        psql("drop view if exists %s; create view %s as %s" % (v, v, q))
        cases.append((name, q, viewdef("'%s'::regclass" % v, False), viewdef("'%s'::regclass" % v, True)))
    write(OUT, cases)
    cases = []
    for name in all_system_views():
        if name in EXCLUDED:
            continue
        q = system_view_sql(name)
        cases.append((name, q, viewdef("'pg_catalog.%s'::regclass" % name, False),
                      viewdef("'pg_catalog.%s'::regclass" % name, True)))
    write(OUT_SYS, cases)


def write(path, cases):
    lines = []
    for name, q, plain, pretty in cases:
        # pg_get_viewdef ends with ";"; get_query_def_text does not
        assert plain.endswith(';') and pretty.endswith(';'), name
        lines.append("func test_%s() {" % name)
        lines.append("    let sql = %s;" % lit(q))
        lines.append("    expectEq(deparse(sql, false),\n        %s, \"plain\");" % lit(plain[:-1], True))
        lines.append("    expectEq(deparse(sql, true),\n        %s, \"pretty\");" % lit(pretty[:-1], True))
        lines.append("}")
        lines.append("")
    src = open(path).read()
    marker = "# ---------------------------------------------------------------- generated cases\n"
    head = src[:src.index(marker) + len(marker)] if marker in src else src + "\n" + marker
    open(path, 'w').write(head + "\n" + "\n".join(lines))
    print("wrote %d cases" % len(cases))


main()
