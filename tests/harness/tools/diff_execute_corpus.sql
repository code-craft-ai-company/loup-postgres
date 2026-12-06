-- Corpus of tests/harness/tools/diff_execute.py: table-free and catalog-only SELECTs, one per line.
-- Expressions read generate_series / VALUES columns so the planner cannot fold them into constants.
-- constants and Result
select 1+1 as x
select 'a'::text || 'b' as c, null::int as n
select 1, 2.5, 'three', true, null
select 1 where false
select 1 where 1 = 1
select 1/0
-- VALUES
values (1,'one'),(2,'two'),(3,null)
values (1), (2), (3) order by 1 desc
select column1 + 1, column2 from (values (1, 'a'), (2, 'b')) v
select * from (values (1, 2), (3, 4)) as t(a, b) where a > 1
select a, b, a * b from (values (2, 3), (4, null), (null, 5)) t(a, b)
values ('x' || 'y'), (repeat('ab', 3))
-- generate_series in FROM and in the target list
select * from generate_series(1,5) g
select * from generate_series(5,1,-2) g
select * from generate_series(1,0) g
select * from generate_series(1,10,0) g
select g from generate_series(1::int8, 3::int8) g
select generate_series(1,3), 'x'
select generate_series(1,3), generate_series(1,2)
select generate_series(1, x) from generate_series(1,3) x
select * from rows from (generate_series(1,3), generate_series(1,2)) as t(a, b)
select * from generate_series(4,6) with ordinality as t(v, n)
select * from generate_series(1, null::int) g
select x, x * 2 from generate_series(1,4) x
-- quals
select x from generate_series(1,10) x where x % 3 = 0
select x from generate_series(1,10) x where x > 3 and x < 7
select x from generate_series(1,10) x where x < 3 or x > 8
select x from generate_series(1,10) x where not (x > 2)
select x from generate_series(1,5) x where x between 2 and 4
select x from generate_series(1,5) x where x in (1, 3, 5)
select x from generate_series(1,5) x where x <> 3
-- integer arithmetic and overflow
select x + 1, x - 1, x * 2, x / 2, x % 2 from generate_series(1,5) x
select -x, @ x from generate_series(-2,2) x
select x * 2147483647 from generate_series(1,2) x
select x + 9223372036854775800 from generate_series(1::int8,10::int8) x
select 10 / x from generate_series(-1,1) x
select x::int2 from generate_series(32766, 32768) x
select x::int8 * 3000000000 from generate_series(1,3) x
select x::float8 / 3 from generate_series(1,3) x
select x::numeric / 3 from generate_series(1,3) x
select (x * 1.5)::int from generate_series(1,5) x
select x::float4 * 0.1 from generate_series(1,3) x
select sqrt(x::float8), power(x::float8, 2) from generate_series(1,4) x
select abs(x - 3), sign((x - 3)::numeric) from generate_series(1,5) x
select round(x / 7.0, 3), trunc(x / 7.0, 2) from generate_series(1,3) x
select x::numeric(10,2) * 1.005 from generate_series(1,3) x
select x / 0.0 from generate_series(1,1) x
select x::float8 / 0 from generate_series(1,1) x
-- strings
select upper('ab' || x), lower('CD' || x) from generate_series(1,3) x
select length(repeat('x', x)), octet_length(repeat('é', x)) from generate_series(1,3) x
select substr('abcdef', x, 2), substring('abcdef' from x for 3) from generate_series(1,4) x
select replace('a-b-c', '-', x::text) from generate_series(1,2) x
select position('c' in 'abcabc' || x) from generate_series(1,2) x
select lpad(x::text, 5, '*'), rpad(x::text, 4, '-') from generate_series(1,3) x
select concat('a', x, null, 'b'), concat_ws(',', x, 'y', null) from generate_series(1,2) x
select x::text || '-' || (x * 10)::text from generate_series(1,3) x
select 'abc' < 'abd' || x from generate_series(1,2) x
select left('hello', x), right('hello', x) from generate_series(1,3) x
select trim('  ' || x || '  '), ltrim('xx' || x, 'x') from generate_series(1,2) x
select reverse('abc' || x), initcap('hello world ' || x) from generate_series(1,2) x
select strpos('hello', 'l' || ''), md5('a' || x) from generate_series(1,2) x
select split_part('a,b,c', ',', x) from generate_series(1,4) x
select chr(64 + x), ascii(chr(64 + x)) from generate_series(1,3) x
select quote_literal('it''s' || x), quote_ident('a b' || x) from generate_series(1,2) x
select starts_with('abc' || x, 'ab'), 'abc' || x like 'ab%' from generate_series(1,2) x
select 'abc' || x ~ '^ab', 'ABC' || x ~* 'abc' from generate_series(1,2) x
select to_hex(x * 255), x::text::int + 1 from generate_series(1,3) x
select ('1' || x)::int, ('2.5' || x)::numeric from generate_series(1,3) x
select ('x' || x)::int from generate_series(1,2) x
select format('%s-%s', x, 'y') from generate_series(1,2) x
-- booleans and NULL tests
select x > 2, x > 2 and x < 4, x > 2 or null, not (x > 2) from generate_series(1,4) x
select x is null, x is not null from (values (1), (null)) v(x)
select b is true, b is not true, b is false, b is not false, b is unknown, b is not unknown from (values (true), (false), (null::bool)) v(b)
select a is distinct from b, a is not distinct from b from (values (1, 1), (1, 2), (null, 1), (null::int, null::int)) v(a, b)
select a = b, a <> b, a < b from (values (1, 1), (1, null), (null::int, null::int)) v(a, b)
select (x > 1) and (10 / (x - 1) > 1) from generate_series(1,3) x
select (x = 1) or (10 / (x - 1) > 1) from generate_series(1,3) x
-- CASE, COALESCE, NULLIF, GREATEST, LEAST
select case when x > 2 then 'big' else 'small' end from generate_series(1,4) x
select case x when 1 then 'one' when 2 then 'two' end from generate_series(1,3) x
select case when x = 2 then null else x end from generate_series(1,3) x
select case when x > 1 then 10 / (x - 1) else 0 end from generate_series(1,3) x
select coalesce(null, 2), nullif(1,1), greatest(1,5,3), least('a','b')
select coalesce(a, b, 0) from (values (1, 2), (null, 3), (null::int, null::int)) v(a, b)
select nullif(x, 2) from generate_series(1,3) x
select greatest(x, 2, null), least(x, 2) from generate_series(1,3) x
select greatest('b' || x, 'b2') from generate_series(1,3) x
select coalesce(nullif(x % 2, 0), 99) from generate_series(1,4) x
-- casts through I/O and relabeling
select x::text, x::varchar, x::bool from generate_series(0,1) x
select x::text::name, (x::text || 'z')::bpchar from generate_series(1,2) x
select ('2024-01-0' || x)::date from generate_series(1,3) x
select ('2024-01-0' || x)::date + 30 from generate_series(1,3) x
select ('2024-01-01'::date + x) - '2023-12-25'::date from generate_series(1,2) x
select ('12:0' || x)::time, ('2024-02-28 10:00'::timestamp + (x || ' days')::interval) from generate_series(1,2) x
select ('1 day'::interval) * x from generate_series(1,3) x
select extract(year from ('2024-0' || x || '-15')::date) from generate_series(1,3) x
select date_part('month', ('2024-0' || x || '-15')::date) from generate_series(1,3) x
select ('2024-01-31'::date + x)::text from generate_series(0,1) x
select x::float8::text, (x / 3.0)::float4 from generate_series(1,3) x
select (x::text || '.5')::float8 from generate_series(1,2) x
select (x * 100000000000)::text from generate_series(1,2) x
-- ORDER BY, LIMIT, OFFSET
select x from (values (3),(1),(2)) v(x) order by x desc limit 2
select x from generate_series(1,10) x order by x desc
select x from generate_series(1,10) x order by x % 3, x desc
select x from generate_series(1,10) x order by x limit 3 offset 2
select x from generate_series(1,10) x offset 8
select x from generate_series(1,10) x limit 0
select x from generate_series(1,5) x limit -1
select x from generate_series(1,5) x offset -1
select x from generate_series(1,5) x limit null
select a, b from (values (1, 'b'), (2, 'a'), (3, 'b'), (4, 'a')) v(a, b) order by b, a desc
select a from (values (2), (null), (1)) v(a) order by a
select a from (values (2), (null), (1)) v(a) order by a desc
select a from (values (2), (null), (1)) v(a) order by a nulls first
select a from (values (2), (null), (1)) v(a) order by a desc nulls last
select s from (values ('b'), ('a'), ('B'), ('A'), ('ab')) v(s) order by s
select x % 4 as k, x from generate_series(1,20) x order by k limit 7
select x::float8 / 7 from generate_series(1,6) x order by 1 desc
select x from generate_series(1,50) x order by x % 7, x / 10 limit 10
select x, x % 2 from generate_series(1,8) x order by x % 2
select x from generate_series(1,100) x order by x % 10 limit 15
select x from generate_series(1,1000) x order by (x * 37) % 101 limit 5
-- aggregates
select count(*), max(x), min(x), sum(x::int8) from generate_series(1,100) x
select count(*) from generate_series(1,0) x
select count(x), max(x) from (values (1), (null), (3)) v(x)
select max(x) from generate_series(1,0) x
select sum(x::float8), max(x::float8) from generate_series(1,10) x
select max(s), min(s) from (values ('b'), ('a'), ('c')) v(s)
select bool_and(x > 0), bool_or(x > 5), every(x < 10) from generate_series(1,5) x
select count(*) filter (where x % 2 = 0) from generate_series(1,10) x
select count(distinct x % 3) from generate_series(1,10) x
select sum(x) from generate_series(1,10) x
select avg(x) from generate_series(1,10) x
select max(x) + min(x) from generate_series(1,10) x
select count(*) from generate_series(1,10) x having count(*) > 5
select count(*) from generate_series(1,10) x having count(*) > 50
select x % 3 as k, count(*), max(x) from generate_series(1,10) x group by x % 3 order by 1
select x % 3 as k, count(*) from generate_series(1,10) x group by 1 having count(*) > 3 order by 1
select b, count(*), min(a) from (values (1, 'b'), (2, 'a'), (3, 'b'), (4, null)) v(a, b) group by b order by b
select k, max(s) from (values (1, 'x'), (1, 'y'), (2, 'z')) v(k, s) group by k order by k desc
select sum(x::float4) from generate_series(1,3) x
select max(x::numeric), min(x::numeric) from generate_series(1,3) x
select max(('2024-01-0' || x)::date) from generate_series(1,3) x
select sum(('1 hour'::interval) * x) from generate_series(1,3) x
-- subqueries
select (select max(x) from generate_series(1,10) x)
select x, (select count(*) from generate_series(1, x) y) from generate_series(1,3) x
select x from generate_series(1,5) x where exists (select 1 from generate_series(1,3) y where y = x)
select x from generate_series(1,5) x where x in (select y * 2 from generate_series(1,3) y)
select x from generate_series(1,5) x where x > (select avg(y) from generate_series(1,5) y)
select (select y from generate_series(1,2) y)
select (select y from generate_series(1,0) y)
select x, exists (select 1 where x > 2) from generate_series(1,4) x
select x from generate_series(1,6) x where x not in (select y from generate_series(2,4) y)
select * from (select x, x * 2 as y from generate_series(1,3) x) s where y > 2
select * from (select x from generate_series(1,10) x order by x desc limit 3) s order by x
-- UNION ALL
select 1 union all select 2
select x from generate_series(1,2) x union all select x * 10 from generate_series(1,2) x
select * from (select x from generate_series(1,3) x union all select 100) s order by 1 desc
-- catalogs (sequential scans of the bootstrap catalogs)
select typname, typlen from pg_type where oid < 30 order by oid
select oid, typname, typlen, typbyval, typtype from pg_type where oid in (16, 20, 21, 23, 25, 700, 701)
select count(*) from pg_am
select amname, amtype from pg_am order by amname
select nspname from pg_namespace order by oid
select count(*) from pg_type where typtype = 'b'
select typname from pg_type where typname like 'int%' order by 1
select proname, pronargs from pg_proc where oid in (177, 178, 179) order by oid
select count(*) from pg_proc where proretset
select proname from pg_proc where proname like 'generate_series%' order by oid limit 3
select relname, relkind from pg_class where relname like 'pg_ty%' order by relname
select relname from pg_class where oid = 1259
select count(*) from pg_class where relkind = 'r'
select oprname, oprleft, oprright from pg_operator where oid = 96
select count(*), min(oid), max(oid) from pg_operator
select opfname from pg_opfamily where oid < 400 order by oid limit 5
select aggfnoid::oid, aggkind from pg_aggregate order by 1 limit 5
select collname from pg_collation order by oid
select datname from pg_database
select rolname, rolsuper from pg_authid order by oid limit 3
select lanname from pg_language order by oid
select castsource, casttarget, castcontext from pg_cast order by oid limit 5
select attname, atttypid from pg_attribute where attrelid = 1247 and attnum > 0 order by attnum limit 6
select typname, typinput, typoutput from pg_type where oid = 23
select proname, prorettype, proargtypes from pg_proc where oid = 177
select typname from pg_type t where exists (select 1 from pg_proc p where p.prorettype = t.oid and p.proname = 'int4pl')
select (select count(*) from pg_proc), (select count(*) from pg_type)
select typcategory, count(*) from pg_type group by typcategory order by 1
select spcname from pg_tablespace order by 1
select conname from pg_conversion order by oid limit 3
select cfgname from pg_ts_config
select length(typname), typname from pg_type where oid < 22 order by 1, 2
select upper(typname) from pg_type where oid between 16 and 19
select oid, typname from pg_type where typtype = 'p' order by typname
select amopfamily, amopstrategy from pg_amop where amopopr = 96 order by 1
select relname, relnatts from pg_class where relnamespace = 11 and relkind = 'r' order by relnatts desc, relname limit 10
select nspname, (select count(*) from pg_class c where c.relnamespace = n.oid) from pg_namespace n order by 1
select typname from pg_type where typelem = 23 order by 1
select proname, provolatile from pg_proc where proname = 'now' or proname = 'upper' order by 1
select max(oid), min(proname) from pg_proc
select count(*) from pg_attribute where attrelid = 1259
select distinct typtype from pg_type order by 1
select x from generate_series(1,12) x order by x::text desc
select relkind, count(*) from pg_class group by relkind order by 2 desc, 1
select opcname, opcintype from pg_opclass where opcmethod = 403 order by opcintype, opcname limit 8
select x, x::text as t from generate_series(1,100) x order by x % 3, x desc limit 12
select d from (values ('2024-03-01'::date), ('2023-01-01'), (null), ('2024-01-15')) v(d) order by d
select t from generate_series(1,45) x, lateral (values (('2024-01-01'::timestamp + (x % 4 || ' days')::interval))) v(t) order by t desc limit 6
-- ======================================================================== joins (E07.6)
-- nested loops: SET enable_hashjoin / enable_mergejoin = off
SET enable_hashjoin = off
SET enable_mergejoin = off
select a.x, b.y from generate_series(1,4) a(x), generate_series(1,3) b(y)
select a.x, b.y from generate_series(1,6) a(x) join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,6) a(x) left join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,6) a(x) left join generate_series(2,8,2) b(y) on a.x = b.y where b.y is null
select a.x, b.y from generate_series(1,6) a(x) full join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,6) a(x) right join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,5) a(x) join generate_series(1,5) b(y) on a.x < b.y
select a.x, b.y from generate_series(1,5) a(x) left join generate_series(1,5) b(y) on a.x < b.y and b.y < 4
select a.x, b.y from generate_series(1,5) a(x) left join generate_series(1,5) b(y) on a.x + b.y = 6 where a.x <> 3
select x from generate_series(1,8) a(x) where exists (select 1 from generate_series(1,3) b(y) where b.y * 2 = a.x)
select x from generate_series(1,8) a(x) where not exists (select 1 from generate_series(1,3) b(y) where b.y * 2 = a.x)
select x from generate_series(1,8) a(x) where x in (select y * 3 from generate_series(1,5) b(y))
select a.x, s.v from generate_series(1,4) a(x) cross join lateral generate_series(1, a.x) s(v)
select a.x, s.v from generate_series(1,4) a(x) left join lateral (select v from generate_series(a.x, 3) v) s on true
select a.x, s.c from generate_series(1,5) a(x), lateral (select count(*) c from generate_series(1, a.x) g where g % 2 = 0) s
select a.x, s.m from generate_series(1,5) a(x), lateral (select max(g) m from generate_series(1, a.x) g where g < 3) s
select a.x, b.s from (values (1), (2), (null), (3)) a(x) left join (values (1, 'one'), (3, 'three'), (null, 'null')) b(k, s) on a.x = b.k
select a.x, b.s from (values (1), (2), (null), (3)) a(x) full join (values (1, 'one'), (3, 'three'), (null, 'null'), (4, 'four')) b(k, s) on a.x = b.k
select * from (values ('a', 1), ('b', 2)) a(k, v) join (values ('a', 10), ('a', 11), ('c', 12)) b(k, w) using (k)
select * from (values ('a', 1), ('b', 2)) a(k, v) natural full join (values ('a', 1), ('c', 3)) b(k, v)
select count(*) from generate_series(1,40) a(x), generate_series(1,40) b(y) where a.x % 7 = b.y % 5
select a.x, b.y, c.z from generate_series(1,3) a(x) join generate_series(1,3) b(y) on a.x = b.y join generate_series(1,3) c(z) on b.y = c.z
select a.x, (select count(*) from generate_series(1, a.x) g) from generate_series(1,4) a(x)
select a.x, b.y from generate_series(1,3) a(x) join generate_series(1,3) b(y) on a.x = b.y and a.x / 0 = 1
select a.x from generate_series(1,3) a(x) where a.x not in (select y from (values (1), (null)) b(y))
select a.x from generate_series(1,4) a(x) where a.x not in (select y from generate_series(2,3) b(y))
select typname, count(*) from pg_type t join pg_attribute a on a.atttypid = t.oid where a.attrelid = 1259 group by typname order by 1
select c.relname, a.attname from pg_class c join pg_attribute a on a.attrelid = c.oid where c.oid = 1255 and a.attnum between 1 and 4 order by a.attnum
select c.relname, n.nspname from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.oid in (1247, 1249, 1255, 1259) order by 1
select t.typname, p.proname from pg_type t join pg_proc p on p.oid = t.typinput where t.oid < 30 order by t.oid
select t.typname, e.typname from pg_type t left join pg_type e on e.oid = t.typelem where t.oid < 30 order by t.oid
-- hash joins: SET enable_hashjoin = on, enable_nestloop = off
SET enable_hashjoin = on
SET enable_nestloop = off
select a.x, b.y from generate_series(1,6) a(x) join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,10) a(x) join generate_series(1,10) b(y) on a.x % 3 = b.y % 3
select a.x, b.y from generate_series(1,6) a(x) left join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,6) a(x) right join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,6) a(x) full join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,20) a(x) full join generate_series(10,30) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,8) a(x) join generate_series(1,8) b(y) on a.x = b.y and a.x + b.y > 6
select a.x, b.y from generate_series(1,8) a(x) left join generate_series(1,8) b(y) on a.x = b.y and b.y % 2 = 0
select a.x, b.y from generate_series(1,8) a(x) full join generate_series(1,8) b(y) on a.x = b.y and b.y % 2 = 0
select a.x, b.y from generate_series(1,8) a(x) left join generate_series(1,8) b(y) on a.x = b.y where b.y is null or b.y > 5
select x from generate_series(1,10) a(x) where exists (select 1 from generate_series(1,5) b(y) where b.y * 2 = a.x)
select x from generate_series(1,10) a(x) where not exists (select 1 from generate_series(1,5) b(y) where b.y * 2 = a.x)
select x from generate_series(1,10) a(x) where x in (select y % 4 from generate_series(1,50) b(y))
select a.x, b.s from (values (1), (2), (null), (3), (3)) a(x) left join (values (1, 'one'), (3, 'three'), (null, 'null'), (3, 'trois')) b(k, s) on a.x = b.k
select a.x, b.s from (values (1), (2), (null), (3)) a(x) full join (values (1, 'one'), (3, 'three'), (null, 'null'), (4, 'four')) b(k, s) on a.x = b.k
select a.x, b.s from (values (1), (2), (null), (3)) a(x) right join (values (1, 'one'), (3, 'three'), (null, 'null'), (4, 'four')) b(k, s) on a.x = b.k
select * from (values ('a', 1), ('b', 2), (null, 3)) a(k, v) join (values ('a', 10), ('a', 11), ('c', 12), (null, 13)) b(k, w) using (k)
select * from (values ('apple', 1), ('pear', 2), ('fig', 3)) a(k, v) full join (values ('fig', 10), ('kiwi', 11), ('apple', 12)) b(k, w) on a.k = b.k
select a.x, b.y from generate_series(1,6) a(x) join generate_series(1,6) b(y) on a.x::int8 = b.y::int8 * 2
select a.x, b.y from generate_series(1,6) a(x) join generate_series(1,6) b(y) on a.x::numeric = b.y::numeric / 2
select a.x, b.y from generate_series(1,6) a(x) join generate_series(1,6) b(y) on a.x::float8 = b.y::float8 - 1
select a.x, b.y from generate_series(1,6) a(x) join generate_series(1,6) b(y) on a.x::text = (b.y * 2)::text
select a.k1, a.k2, b.v from (values (1, 'a'), (1, 'b'), (2, 'a')) a(k1, k2) join (values (1, 'a', 'x'), (1, 'b', 'y'), (2, 'b', 'z'), (1, 'a', 'w')) b(k1, k2, v) on a.k1 = b.k1 and a.k2 = b.k2
select count(*), sum(a.x::int8), min(b.y), max(b.y) from generate_series(1,3000) a(x) join generate_series(1,3000) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,2000) a(x) join generate_series(1,2000) b(y) on a.x % 500 = b.y where a.x < 10 or b.y > 1990
select a.x, b.y, c.z from generate_series(1,5) a(x) join generate_series(1,5) b(y) on a.x = b.y join generate_series(1,10) c(z) on c.z = a.x * 2
select a.x, b.y from generate_series(1,6) a(x) join (select y from generate_series(1,20) y where y % 3 = 0) b on a.x = b.y
select a.x, b.y from generate_series(1,3) a(x) join generate_series(1,3) b(y) on a.x = b.y and 1 / (b.y - 2) > 0
select a.x, b.y from generate_series(1,5) a(x) join generate_series(1,5000) b(y) on a.x * 1000 = b.y
select a.x, b.y from generate_series(1,40) a(x) right join (select y from generate_series(1,3000) y where y % 97 = 0) b on a.x * 97 = b.y
select a.x, b.y from (select x from generate_series(1,5000) x where x % 1000 = 1) a full join generate_series(1,30) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,0) a(x) join generate_series(1, 1/0) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,3) a(x) join generate_series(1,0) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,3) a(x) left join generate_series(1,0) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,0) a(x) right join generate_series(1,3) b(y) on a.x = b.y
select t.typname, p.proname from pg_type t join pg_proc p on p.oid = t.typinput where t.oid < 30 order by t.oid
select count(*) from pg_attribute a join pg_class c on c.oid = a.attrelid where c.relkind = 'r' and c.oid < 10000
select c.relname, count(*) from pg_class c join pg_attribute a on a.attrelid = c.oid where c.oid < 1300 group by c.relname order by 1
select o.oprname, l.typname, r.typname from pg_operator o join pg_type l on l.oid = o.oprleft join pg_type r on r.oid = o.oprright where o.oid < 100 order by o.oid
-- multi-batch hash joins: small work_mem
SET work_mem = '64kB'
select count(*), min(a.x), max(b.y) from generate_series(1,20000) a(x) join generate_series(1,20000) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,20000) a(x) join generate_series(1,20000) b(y) on a.x = b.y where a.x % 1000 = 7
select a.x, b.y from generate_series(1,20000) a(x) join generate_series(1,20000) b(y) on a.x = b.y * 3 where b.y % 700 = 1
select a.x, b.y from generate_series(1,6000) a(x) left join generate_series(1,8000,2) b(y) on a.x = b.y where a.x % 997 = 0
select a.x, b.y from generate_series(1,3000) a(x) full join generate_series(1500,9000) b(y) on a.x = b.y where (a.x is null and b.y % 1111 = 0) or (b.y is null and a.x % 333 = 0)
select a.x, b.y from generate_series(1,3000) a(x) right join generate_series(1500,9000) b(y) on a.x = b.y where a.x is null and b.y % 777 = 0
select count(*) from generate_series(1,20000) a(x) where exists (select 1 from generate_series(1,20000) b(y) where b.y = a.x * 2)
select count(*) from generate_series(1,20000) a(x) where not exists (select 1 from generate_series(1,20000) b(y) where b.y = a.x * 2)
select a.x, b.s from generate_series(1,9000) a(x) join (select y, repeat('x', y % 40) s from generate_series(1,9000) y) b on a.x = b.y where a.x % 1500 = 0
select a.x, b.y from (select x from generate_series(1,20000) x where x % 5 = 0) a join generate_series(1,20000) b(y) on a.x = b.y where b.y > 19950
SET work_mem = '4MB'
-- merge joins: SET enable_hashjoin = off, enable_mergejoin = on
SET enable_hashjoin = off
SET enable_mergejoin = on
select a.x, b.y from generate_series(1,6) a(x) join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,10) a(x) join generate_series(1,10) b(y) on a.x % 3 = b.y % 3
select a.x, b.y from generate_series(1,6) a(x) left join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,6) a(x) right join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,6) a(x) full join generate_series(2,8,2) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,8) a(x) full join generate_series(1,8) b(y) on a.x = b.y and b.y % 2 = 0
select a.x, b.y from generate_series(1,8) a(x) left join generate_series(1,8) b(y) on a.x = b.y and a.x + b.y > 6
select a.x, b.s from (values (1), (2), (null), (3), (3)) a(x) left join (values (1, 'one'), (3, 'three'), (null, 'null'), (3, 'trois')) b(k, s) on a.x = b.k
select a.x, b.s from (values (1), (2), (null), (3)) a(x) full join (values (1, 'one'), (3, 'three'), (null, 'null'), (4, 'four')) b(k, s) on a.x = b.k
select * from (values ('apple', 1), ('pear', 2), ('fig', 3)) a(k, v) full join (values ('fig', 10), ('kiwi', 11), ('apple', 12)) b(k, w) on a.k = b.k
select a.k1, a.k2, b.v from (values (1, 'a'), (1, 'b'), (2, 'a')) a(k1, k2) join (values (1, 'a', 'x'), (1, 'b', 'y'), (2, 'b', 'z'), (1, 'a', 'w')) b(k1, k2, v) on a.k1 = b.k1 and a.k2 = b.k2
select x from generate_series(1,10) a(x) where exists (select 1 from generate_series(1,5) b(y) where b.y * 2 = a.x)
select x from generate_series(1,10) a(x) where not exists (select 1 from generate_series(1,5) b(y) where b.y * 2 = a.x)
select a.x, b.y from generate_series(1,12) a(x) join generate_series(1,12) b(y) on a.x / 3 = b.y / 4
select a.x, b.y from generate_series(1,12) a(x) full join generate_series(1,12) b(y) on a.x / 3 = b.y / 4 and a.x > b.y
select a.x, b.y from generate_series(1,5) a(x) join generate_series(1,5) b(y) on a.x = b.y order by a.x desc
select count(*), max(a.x) from generate_series(1,3000) a(x) join generate_series(1,3000) b(y) on a.x = b.y
select a.x, b.y from generate_series(1,6) a(x) join generate_series(1,6) b(y) on a.x::text = b.y::text
select c.relname, a.attname from pg_class c join pg_attribute a on a.attrelid = c.oid where c.oid = 1255 and a.attnum between 1 and 4 order by a.attnum
SET enable_nestloop = on
SET enable_hashjoin = on
-- ======================================================================== Unique / Group / DISTINCT (E07.8)
SET enable_hashagg = off
select distinct x % 3 from generate_series(1,10) x
select distinct x % 3, x % 2 from generate_series(1,12) x order by 1, 2
select distinct on (x % 3) x % 3, x from generate_series(1,10) x order by x % 3, x desc
select distinct v from (values (1), (null), (2), (null), (1)) t(v)
select distinct v from (values ('b'), ('a'), (null), ('b'), ('c')) t(v) order by v
select x % 4 g from generate_series(1,10) x group by x % 4
select x % 4 g, count(*) from generate_series(1,10) x group by x % 4 having count(*) > 2
select x % 4, x % 2 from generate_series(1,10) x group by 1, 2 order by 1, 2
select v from (values (3), (1), (null), (3)) t(v) group by v
select x from generate_series(1,5) x where x in (select y % 3 from generate_series(1,10) y)
select count(distinct x % 5), count(x) from generate_series(1,30) x
select sum(distinct x % 5), max(x) from generate_series(1,30) x
select x % 3, count(distinct x % 5) from generate_series(1,30) x group by x % 3
select array_agg(x order by x desc) from generate_series(1,6) x
select x % 2, array_agg(x order by x desc) from generate_series(1,6) x group by x % 2
select array_agg(distinct x % 4) from generate_series(1,9) x
select array_agg(distinct v order by v) from (values (3), (null), (1), (3)) t(v)
select count(*) filter (where x % 2 = 0), count(*) filter (where x > 7), count(*) from generate_series(1,10) x
select x % 3, max(x) filter (where x < 7), min(x) filter (where x > 2) from generate_series(1,10) x group by x % 3 order by 1
-- hashed aggregation
SET enable_hashagg = on
SET enable_sort = off
select x % 4 g, count(*) from generate_series(1,20) x group by x % 4
select x % 7, count(*), max(x) from generate_series(1,100) x group by x % 7
select x % 3, x % 2, count(*) from generate_series(1,30) x group by x % 3, x % 2
select v, count(*) from (values (1), (null), (2), (null), (1)) t(v) group by v
select v, count(*) from (values ('apple'), ('pear'), (null), ('apple'), ('fig'), ('pear'), ('kiwi')) t(v) group by v
select x::text, count(*) from generate_series(1,15) x group by x::text
select (x % 5)::int8, count(*) from generate_series(1,40) x group by 1
select (x % 6)::numeric / 2, count(*) from generate_series(1,40) x group by 1
select (x % 6)::float8 / 4, count(*) from generate_series(1,40) x group by 1
select x % 1000, count(*) from generate_series(1,5000) x group by 1 having count(*) > 5
select count(*) from (select x % 1000 from generate_series(1,5000) x group by 1) s
select distinct x % 5 from generate_series(1,50) x
select distinct x % 5, x % 3 from generate_series(1,50) x
select distinct v from (values ('b'), ('a'), (null), ('b'), ('c')) t(v)
select x % 4, count(*) filter (where x > 5) from generate_series(1,20) x group by 1
select x % 3 g, max(x) from generate_series(1,20) x group by 1 having max(x) > 18
select x % 3, (select count(*) from generate_series(1, x % 3 + 1)) from generate_series(1,9) x group by x % 3
select g, count(*) from (select x % 3 g from generate_series(1,9) x union all select null) s group by g
select x % 5 g, count(*) from generate_series(1,100) x where x % 7 <> 0 group by 1
select x from generate_series(1,8) x where x in (select y % 4 from generate_series(1,20) y)
select 1 from generate_series(1,3) x group by ()
select x % 1000, count(*) from generate_series(1,20000) x group by 1 having count(*) > 20
-- grouping sets
SET enable_sort = on
select x % 2 a, x % 3 b, count(*) from generate_series(1,12) x group by grouping sets ((x % 2), (x % 3))
select x % 2 a, x % 3 b, count(*) from generate_series(1,12) x group by rollup (x % 2, x % 3)
select x % 2 a, x % 3 b, count(*) from generate_series(1,12) x group by cube (x % 2, x % 3)
select x % 2 a, x % 3 b, count(*), grouping(x % 2), grouping(x % 3) from generate_series(1,12) x group by cube (x % 2, x % 3) order by 1, 2
select x % 2 a, x % 3 b, sum(x) from generate_series(1,12) x group by grouping sets ((x % 2, x % 3), (), (x % 3)) order by 1, 2
select x % 2 a, count(*) from generate_series(1,6) x group by grouping sets ((), ())
select x % 2 a, x % 3 b, x % 5 c, count(*) from generate_series(1,30) x group by rollup (x % 2, x % 3, x % 5)
select v, w, count(*) from (values (1, 'a'), (1, 'b'), (null, 'a'), (2, null)) t(v, w) group by cube (v, w)
SET enable_sort = off
select x % 2 a, x % 3 b, count(*) from generate_series(1,12) x group by grouping sets ((x % 2), (x % 3))
select x % 2 a, x % 3 b, count(*) from generate_series(1,12) x group by cube (x % 2, x % 3)
select x % 2 a, x % 3 b, count(*) from generate_series(1,12) x group by rollup (x % 2, x % 3)
select x % 2 a, x % 3 b, max(x) from generate_series(1,12) x group by grouping sets ((x % 2), (x % 3), ())
SET enable_sort = on
SET enable_hashagg = off
select x % 2 a, x % 3 b, count(*) from generate_series(1,12) x group by grouping sets ((x % 2), (x % 3))
select x % 2 a, x % 3 b, count(*) from generate_series(1,12) x group by cube (x % 2, x % 3)
SET enable_hashagg = on
-- ordered-set aggregates
select percentile_disc(0.5) within group (order by x) from generate_series(1,10) x
select percentile_cont(0.25) within group (order by x) from generate_series(1,10) x
select mode() within group (order by x % 3) from generate_series(1,10) x
select rank(3) within group (order by x) from generate_series(1,10) x
select x % 2, percentile_disc(0.5) within group (order by x) from generate_series(1,10) x group by 1 order by 1
-- ======================================================================== set operations
select x from generate_series(1,5) x union select x from generate_series(3,8) x
select x from generate_series(1,5) x union all select x from generate_series(3,8) x
select x from generate_series(1,5) x intersect select x from generate_series(3,8) x
select x from generate_series(1,5) x except select x from generate_series(3,8) x
select x % 3 from generate_series(1,10) x intersect all select x % 2 from generate_series(1,10) x
select x % 3 from generate_series(1,10) x except all select x % 2 from generate_series(1,10) x
select v from (values (1), (null), (2)) a(v) intersect select v from (values (null), (2)) b(v)
select v from (values (1), (null), (2), (null)) a(v) except select v from (values (2)) b(v)
select v from (values ('a'), ('b'), (null)) a(v) union select v from (values ('c'), (null), ('a')) b(v)
select x, x % 2 from generate_series(1,6) x union select x, x % 3 from generate_series(4,9) x
SET enable_hashagg = off
select x from generate_series(1,5) x union select x from generate_series(3,8) x
select x from generate_series(1,5) x intersect select x from generate_series(3,8) x
select x from generate_series(1,5) x except select x from generate_series(3,8) x
select x % 3 from generate_series(1,10) x intersect all select x % 2 from generate_series(1,10) x
select x % 3 from generate_series(1,10) x except all select x % 2 from generate_series(1,10) x
select v from (values (1), (null), (2)) a(v) intersect select v from (values (null), (2)) b(v)
select v from (values ('a'), ('b'), (null)) a(v) union select v from (values ('c'), (null), ('a')) b(v)
SET enable_hashagg = on
-- ======================================================================== merge append / incremental sort
select * from (select x from generate_series(1,5) x union all select x from generate_series(3,7) x) s order by x
select * from (select x from generate_series(1,9,2) x union all select x from generate_series(2,10,2) x) s order by x desc limit 5
select * from (select x, 'a' t from generate_series(1,4) x union all select x, 'b' from generate_series(2,5) x) s order by x, t
select x % 3, x from generate_series(1,12) x order by x % 3, x desc
select * from (select x, x % 3 m from generate_series(1,20) x order by m) s order by m, x
select * from (select x, x % 3 m from generate_series(1,20) x order by m) s order by m, x desc limit 7
-- ======================================================================== recursive / CTEs
with recursive t(n) as (select 1 union all select n + 1 from t where n < 10) select * from t
with recursive t(n) as (select 1 union select n % 4 + 1 from t) select * from t
with recursive t(n, f) as (select 1, 1::int8 union all select n + 1, f * (n + 1) from t where n < 15) select * from t
with recursive t(a, b) as (values (0, 1) union all select b, a + b from t where b < 100) select a from t
with recursive t(n) as (select 1 union all select n * 2 from t where n < 1000) select count(*), max(n) from t
with recursive t(n, p) as (select 1, '1'::text union all select n + 1, p || ',' || (n + 1) from t where n < 6) select p from t
with recursive t(n) as (select 1 union all select n + 1 from t where n < 5), u as (select n * 10 m from t) select * from u
with recursive t(n) as (select 1 union all select n + 1 from t) select * from t limit 7
with t as materialized (select x from generate_series(1,5) x) select a.x, b.x from t a, t b where a.x = b.x + 1
with t as materialized (select x from generate_series(1,5) x) select * from t where x > 2 union all select * from t where x < 2
with t as (select x, random() r from generate_series(1,3) x) select count(*) from t a, t b where a.r = b.r
with t as materialized (select x from generate_series(1,4) x) select (select max(x) from t), x from t
-- ======================================================================== window functions
select x, row_number() over () from generate_series(1,5) x
select x, row_number() over (order by x desc) from generate_series(1,5) x
select x % 3 g, x, row_number() over (partition by x % 3 order by x) from generate_series(1,9) x
select x, rank() over (order by x / 3), dense_rank() over (order by x / 3) from generate_series(1,9) x
select x, percent_rank() over (order by x / 3), cume_dist() over (order by x / 3) from generate_series(1,9) x
select x, ntile(3) over (order by x) from generate_series(1,8) x
select x, lag(x) over (order by x), lead(x) over (order by x) from generate_series(1,5) x
select x, lag(x, 2, -1) over (order by x), lead(x, 2, -1) over (order by x) from generate_series(1,5) x
select x, first_value(x) over w, last_value(x) over w, nth_value(x, 2) over w from generate_series(1,5) x window w as (order by x)
select x, first_value(x) over w, last_value(x) over w, nth_value(x, 2) over w from generate_series(1,5) x window w as (order by x rows between unbounded preceding and unbounded following)
select x, sum(x) over (order by x) from generate_series(1,6) x
select x, sum(x) over (order by x rows between 1 preceding and 1 following) from generate_series(1,6) x
select x, sum(x) over (order by x / 2) from generate_series(1,6) x
select x, count(*) over (order by x range between 2 preceding and 1 following) from generate_series(1,8) x
select x, count(*) over (order by x / 2 groups between 1 preceding and current row) from generate_series(1,8) x
select x, sum(x) over (order by x rows between unbounded preceding and current row exclude current row) from generate_series(1,6) x
select x, sum(x) over (order by x / 2 rows between unbounded preceding and unbounded following exclude group) from generate_series(1,6) x
select x, sum(x) over (order by x / 2 rows between unbounded preceding and unbounded following exclude ties) from generate_series(1,6) x
select x % 2, x, sum(x) over (partition by x % 2), avg(x) over (partition by x % 2) from generate_series(1,6) x
select x, max(x) over (order by x rows between 2 preceding and current row), min(x) over (order by x rows between current row and 2 following) from generate_series(1,7) x
select v, row_number() over (order by v), rank() over (order by v nulls first) from (values (2), (null), (1), (2)) t(v)
select x, count(x) over (order by x rows 2 preceding) from (values (1), (null), (3), (4)) t(x)
select x, array_agg(x) over (order by x rows between 1 preceding and 1 following) from generate_series(1,5) x
select x, sum(x) over w, count(*) over w from generate_series(1,6) x window w as (partition by x % 2 order by x)
select * from (select x, row_number() over (order by x) rn from generate_series(1,10) x) s where rn <= 3
select * from (select x % 3 g, x, rank() over (partition by x % 3 order by x) r from generate_series(1,12) x) s where r < 3
select * from (select x, count(*) over (order by x) c from generate_series(1,10) x) s where c <= 4
select x, sum(x) over (order by x range between unbounded preceding and current row) from (values (1), (1), (2), (3), (3)) t(x)
select x, sum(x) over (order by x range between 1 preceding and 1 following) from (values (1), (2), (2), (4), (7)) t(x)
select x, sum(x) over (order by x desc range between 1 preceding and 1 following) from (values (1), (2), (2), (4), (7)) t(x)
select x, ntile(0) over (order by x) from generate_series(1,3) x
select x, nth_value(x, 0) over (order by x) from generate_series(1,3) x
select x, lag(x, -1) over (order by x) from generate_series(1,3) x
select x, sum(x) over (order by x rows between -1 preceding and current row) from generate_series(1,3) x
SET enable_hashagg = off
-- ======================================================================== WindowAgg (E07.9)
select x, row_number() over (order by x desc) from generate_series(1,6) x
select x % 3 g, x, row_number() over (partition by x % 3 order by x) from generate_series(1,10) x
select x % 3 g, x, rank() over (partition by x % 3 order by x / 4) from generate_series(1,12) x
select x / 3 v, rank() over (order by x / 3), dense_rank() over (order by x / 3) from generate_series(0,10) x
select x / 3 v, percent_rank() over (order by x / 3), cume_dist() over (order by x / 3) from generate_series(0,10) x
select percent_rank() over (), cume_dist() over () from generate_series(1,1) x
select x, ntile(3) over (order by x) from generate_series(1,10) x
select x, ntile(4) over (order by x) from generate_series(1,3) x
select x, ntile(null) over (order by x) from generate_series(1,3) x
select x, ntile(0) over (order by x) from generate_series(1,3) x
select x, ntile(x) over (order by x) from generate_series(1,7) x
select x, lag(x) over (order by x), lead(x) over (order by x) from generate_series(1,5) x
select x, lag(x, 2) over (order by x), lead(x, 2) over (order by x) from generate_series(1,5) x
select x, lag(x, 2, -1) over (order by x), lead(x, 2, -1) over (order by x) from generate_series(1,5) x
select x, lag(x, -1) over (order by x), lead(x, -2, 0) over (order by x) from generate_series(1,5) x
select x, lag(x, null) over (order by x) from generate_series(1,3) x
select x, lag(x, x % 3) over (order by x) from generate_series(1,8) x
select x, lag(x::text, 1, 'none') over (order by x) from generate_series(1,4) x
select v, lag(v) ignore nulls over (order by o), lead(v) ignore nulls over (order by o) from (values (1, 10), (2, null), (3, 30), (4, null), (5, 50)) t(o, v)
select v, lag(v, 2) ignore nulls over (order by o), lead(v, 2) ignore nulls over (order by o) from (values (1, 10), (2, null), (3, 30), (4, null), (5, 50), (6, 60)) t(o, v)
select v, lag(v) respect nulls over (order by o) from (values (1, 10), (2, null), (3, 30)) t(o, v)
select row_number() ignore nulls over () from generate_series(1,2) x
select rank() respect nulls over () from generate_series(1,2) x
select x, first_value(x) over w, last_value(x) over w, nth_value(x, 2) over w from generate_series(1,6) x window w as (order by x)
select x, first_value(x) over w, last_value(x) over w, nth_value(x, 2) over w from generate_series(1,6) x window w as (order by x rows between 1 preceding and 1 following)
select x, first_value(x) over w, last_value(x) over w, nth_value(x, 3) over w from generate_series(1,6) x window w as (order by x rows between unbounded preceding and unbounded following)
select x, nth_value(x, 0) over (order by x) from generate_series(1,3) x
select x, nth_value(x, null) over (order by x) from generate_series(1,3) x
select x / 2 k, first_value(x) over w, last_value(x) over w from generate_series(1,8) x window w as (order by x / 2 range between current row and current row)
select x / 2 k, first_value(x) over w, last_value(x) over w from generate_series(1,8) x window w as (order by x / 2 groups between 1 preceding and 1 following)
select x, first_value(x) over w, last_value(x) over w from generate_series(1,8) x window w as (order by x rows between 2 preceding and 1 preceding)
select x, first_value(x) over w, last_value(x) over w from generate_series(1,8) x window w as (order by x rows between 1 following and 3 following)
select x, first_value(x) over w, last_value(x) over w from generate_series(1,6) x window w as (order by x rows between unbounded preceding and current row exclude current row)
select x / 2 k, x, first_value(x) over w, last_value(x) over w from generate_series(1,8) x window w as (order by x / 2 rows between 2 preceding and 2 following exclude group)
select x / 2 k, x, first_value(x) over w, last_value(x) over w from generate_series(1,8) x window w as (order by x / 2 rows between 2 preceding and 2 following exclude ties)
select x / 2 k, x, nth_value(x, 2) over w from generate_series(1,8) x window w as (order by x / 2 rows between 2 preceding and 2 following exclude ties)
select v, first_value(v) ignore nulls over w, last_value(v) ignore nulls over w, nth_value(v, 2) ignore nulls over w from (values (1, null), (2, 20), (3, null), (4, 40), (5, 50)) t(o, v) window w as (order by o rows between unbounded preceding and unbounded following)
select v, first_value(v) ignore nulls over w, last_value(v) ignore nulls over w from (values (1, null), (2, 20), (3, null), (4, 40), (5, null)) t(o, v) window w as (order by o rows between 1 preceding and 1 following)
select x, count(*) over (order by x) from generate_series(1,6) x
select x / 2 k, count(*) over (order by x / 2) from generate_series(1,8) x
select x, count(*) over (), max(x) over (), min(x) over () from generate_series(1,5) x
select x, count(x) over w, max(x) over w, min(x) over w from generate_series(1,8) x window w as (order by x rows between 2 preceding and current row)
select x, count(x) over w, max(x) over w from generate_series(1,8) x window w as (order by x rows between current row and 2 following)
select x, count(x) over w, max(x) over w from generate_series(1,8) x window w as (order by x rows between 3 preceding and 1 preceding)
select x, count(x) over w, max(x) over w from generate_series(1,8) x window w as (order by x rows between unbounded preceding and unbounded following exclude current row)
select x / 3 k, count(x) over w, max(x) over w from generate_series(1,9) x window w as (order by x / 3 range between unbounded preceding and current row exclude group)
select x / 3 k, count(x) over w, max(x) over w from generate_series(1,9) x window w as (order by x / 3 range between unbounded preceding and current row exclude ties)
select x / 3 k, count(x) over w, min(x) over w from generate_series(1,12) x window w as (order by x / 3 groups between 1 preceding and current row)
select x / 3 k, count(x) over w, min(x) over w from generate_series(1,12) x window w as (order by x / 3 groups between current row and 1 following)
select x / 3 k, count(x) over w from generate_series(1,12) x window w as (order by x / 3 groups between 2 preceding and 1 preceding)
select x, count(x) over w, max(x) over w from generate_series(1,10) x window w as (order by x range between 2 preceding and 2 following)
select x, count(x) over w, max(x) over w from generate_series(1,10) x window w as (order by x desc range between 2 preceding and 1 following)
select x, count(x) over w from generate_series(1,10) x window w as (order by x range between 3 following and 5 following)
select v, count(v) over w, max(v) over w from (values (1), (2), (null), (4), (null), (7)) t(v) window w as (order by v range between 1 preceding and 1 following)
select v, count(*) over w from (values (1), (2), (null), (4), (null), (7)) t(v) window w as (order by v nulls first range between 1 preceding and current row)
select v, count(*) over w from (values (1.5), (2.0), (null), (4.25), (7.0)) t(v) window w as (order by v range between 1.5 preceding and 1 following)
select v, count(*) over w from (values (1.5::float8), (2.0), (3.5), (4.25), (7.0)) t(v) window w as (order by v range between 1.5 preceding and 0.5 following)
select d, count(*) over w from (values ('2024-01-01'::date), ('2024-01-03'), ('2024-01-04'), ('2024-01-10')) t(d) window w as (order by d range between '2 days'::interval preceding and current row)
select x, count(*) over (order by x rows between -1 preceding and current row) from generate_series(1,3) x
select x, count(*) over (order by x rows between current row and null following) from generate_series(1,3) x
select x, count(*) over (order by x groups between -1 preceding and current row) from generate_series(1,3) x
select x, count(*) over (order by x range between -1 preceding and current row) from generate_series(1,3) x
select x, count(x) filter (where x % 2 = 0) over (order by x) from generate_series(1,8) x
select x, string_agg(x::text, ',') over (order by x rows between 1 preceding and 1 following) from generate_series(1,6) x
select x % 2 g, array_agg(x) over (partition by x % 2 order by x) from generate_series(1,8) x
select x, sum(x::float8) over (order by x) from generate_series(1,6) x
select x, avg(x::float8) over (order by x rows between 1 preceding and 1 following) from generate_series(1,6) x
select x, bool_and(x < 4) over (order by x), bool_or(x > 4) over (order by x) from generate_series(1,6) x
select x, max(x::text) over (order by x desc) from generate_series(1,5) x
select g, x, count(*) over (partition by g), row_number() over (partition by g order by x desc) from (select x % 3 g, x from generate_series(1,10) x) s
select x, row_number() over (order by x), count(*) over (order by x rows between 1 preceding and 1 following), rank() over (order by x / 2) from generate_series(1,6) x order by x
select * from (select x, row_number() over (order by x) rn from generate_series(1,10) x) s where rn <= 3
select * from (select x, rank() over (order by x / 3) r from generate_series(1,10) x) s where r < 4
select * from (select x % 2 g, x, row_number() over (partition by x % 2 order by x) rn from generate_series(1,10) x) s where rn <= 2
select * from (select x, count(*) over (order by x) c from generate_series(1,10) x) s where c <= 4
select * from (select x, row_number() over (order by x) rn, lag(x) over (order by x) l from generate_series(1,6) x) s where rn < 3 and l is null
select x, row_number() over (order by x) from generate_series(1,10) x order by 2 desc limit 3
select sum(rn) from (select row_number() over (order by x) rn from generate_series(1,100) x) s
select x, row_number() over () from (select x from generate_series(1,3) x where x > 5) s
select x, count(*) over (partition by x % 2 order by x rows between unbounded preceding and unbounded following) from generate_series(1,7) x
select (select count(*) over () from generate_series(1, t.x) limit 1) from generate_series(1,3) t(x)
select x, (select max(y) over (order by y rows between t.x preceding and current row) from generate_series(1,5) y order by y desc limit 1) from generate_series(0,3) t(x)
select x, first_value(x) over (partition by x % 3 order by x desc), last_value(x) over (partition by x % 3) from generate_series(1,9) x
select v, rank() over (order by v nulls first), dense_rank() over (order by v desc) from (values (1), (null), (2), (null), (1)) t(v)
select v, lead(v, 1, 'z') over (order by v) from (values ('a'), ('b'), ('c')) t(v)
select x, x::numeric / 3 n, first_value(x::numeric / 3) over (order by x) from generate_series(1,4) x
select x / 4 k, count(*) over w, row_number() over w from generate_series(1,10) x window w as (order by x / 4 groups between unbounded preceding and current row exclude group)
select x, nth_value(x, 2) over (order by x rows between unbounded preceding and unbounded following exclude current row) from generate_series(1,4) x
select x, last_value(x) over (order by x rows between unbounded preceding and unbounded following exclude current row) from generate_series(1,4) x
select x, last_value(x) over (order by x / 2 rows between unbounded preceding and unbounded following exclude group) from generate_series(1,5) x
select x, ntile(2) over (partition by x % 2 order by x) from generate_series(1,9) x
select x, lag(x, 1) over (partition by x % 2 order by x), lead(x, 1) over (partition by x % 2 order by x) from generate_series(1,8) x
select count(*) over (), x from generate_series(1,3) x where false
select x, row_number() over (rows between current row and 2 following) from generate_series(1,3) x
-- ======================================================================== IncrementalSort, MergeAppend, SetOp, recursive CTEs, CteScan, SubPlans (E07.8)
select * from (select x, x % 3 m from generate_series(1,200) x order by m) s order by m, x
select * from (select x, x % 3 m from generate_series(1,200) x order by m) s order by m, x desc limit 50
select * from (select x, x % 50 m, x % 7 k from generate_series(1,500) x order by m) s order by m, k
select * from (select x, x % 50 m, x % 7 k from generate_series(1,500) x order by m) s order by m, k limit 40
select * from (select x, x / 100 m, x % 7 k from generate_series(1,500) x order by m) s order by m, k
select * from (select x, x / 100 m, x % 7 k from generate_series(1,500) x order by m) s order by m, k limit 120
select * from (select x, x / 100 m, x % 7 k from generate_series(1,500) x order by m) s order by m, k limit 5
select * from (select x, x / 10 m, (x * 37) % 11 k from generate_series(1,300) x order by m) s order by m, k desc
select * from (select x, case when x % 5 = 0 then null else x % 4 end m, x % 6 k from generate_series(1,100) x order by m) s order by m, k
select * from (select x, x % 2 m, null::int k from generate_series(1,80) x order by m) s order by m, k
select * from (select x, (x % 4)::text m, x % 9 k from generate_series(1,90) x order by m) s order by m, k nulls first
select * from (select x from generate_series(1,5) x order by x) a union all (select x from generate_series(3,8) x order by x) order by 1
select * from ((select x, 'a' s from generate_series(1,10,2) x order by x) union all (select x, 'b' from generate_series(1,10,3) x order by x) union all (select x, 'c' from generate_series(2,10,2) x order by x)) u order by x
select * from ((select x, 'a' s from generate_series(1,10,2) x order by x) union all (select x, 'b' from generate_series(1,10,3) x order by x) union all (select x, 'c' from generate_series(2,10,2) x order by x)) u order by x limit 6
select * from ((select x % 3 k, x from generate_series(1,20) x order by 1) union all (select x % 3, x from generate_series(21,30) x order by 1)) u order by k
select * from ((select x from generate_series(1,5) x where false order by x) union all (select x from generate_series(1,3) x order by x)) u order by 1
select * from ((select x::text t from generate_series(1,12) x order by 1) union all (select (x * 3)::text from generate_series(1,6) x order by 1)) u order by t desc
select x from generate_series(1,10) x intersect select x from generate_series(5,15) x order by 1
select x % 4 from generate_series(1,20) x intersect all select x % 3 from generate_series(1,12) x order by 1
select x % 4 from generate_series(1,20) x except select x % 3 from generate_series(1,12) x order by 1
select x % 4 from generate_series(1,20) x except all select x % 3 from generate_series(1,12) x order by 1
select x % 4, x % 2 from generate_series(1,20) x except all select x % 3, x % 2 from generate_series(1,12) x order by 1, 2
select v from (values (1), (null), (null), (2)) t(v) intersect all select v from (values (null), (2), (null)) t(v) order by 1
select v from (values ('a'), (null), ('b')) t(v) except select v from (values (null)) t(v) order by 1
select distinct v from (values (3), (null), (1), (null), (3)) t(v) order by 1
select distinct on (x % 3) x % 3, x from generate_series(1,10) x order by x % 3, x desc
select distinct x % 5, (x % 5)::text from generate_series(1,30) x order by 1
select distinct v from (values ('b'), ('a'), (null), ('b')) t(v) order by v nulls first
with recursive t(n) as (select 1 union all select n + 1 from t where n < 100) select count(*), sum(n::float8) from t
with recursive t(n, s) as (select 1, 'x'::text union all select n + 1, s || 'x' from t where n < 5) select * from t
with recursive t(n) as (values (1), (2) union select n * 2 from t where n < 30) select * from t order by 1
with recursive t(a, b) as (select 1, 1 union all select a + 1, b * 2 from t where a < 10) select a, b from t where a % 2 = 0
with recursive t(n) as (select 1 union all select n + 1 from t where n < 3), u(m) as (select n from t union all select m + 10 from u where m < 20) select * from u
with recursive t(n) as (select null::int union all select 1 from t where n is null) select * from t
with recursive t(x) as (select 1 union select x from t) select * from t
with recursive t(n) as (select 0 union all select n + 1 from t where n < 4) select n, (select count(*) from t t2 where t2.n <= t.n) from t
with t as materialized (select x, x * x sq from generate_series(1,6) x) select * from t a join t b on a.x = b.sq
with t as materialized (select x from generate_series(1,4) x) select (select count(*) from t), (select max(x) from t)
with t as materialized (select x from generate_series(1,5) x) select x, (select count(*) from t t2 where t2.x < t.x) from t
with t as materialized (select x from generate_series(1,3) x) select * from t, lateral (select * from t t2 where t2.x >= t.x) s
with t as materialized (select x from generate_series(1,10) x) select * from t limit 3
with t as materialized (select x from generate_series(1,6) x) select * from t where x in (select x * 2 from t)
select x, exists(select 1 from generate_series(1,3) y where y = x) from generate_series(1,5) x
select x, x in (select y * 2 from generate_series(1,5) y) from generate_series(1,8) x
select x, x not in (select y from (values (1), (null)) t(y)) from generate_series(1,3) x
select x, x = any (select y from generate_series(2,4) y) from generate_series(1,5) x
select v, v in (select y from generate_series(1,3) y) from (values (1), (null), (5)) t(v)
select x, (x, x + 1) in (select y, y + 1 from generate_series(1,3) y) from generate_series(0,4) x
select x, x::text in (select y::text from generate_series(1,3) y) from generate_series(1,4) x
select count(*) from generate_series(1,1000) x where x in (select y * 3 from generate_series(1,500) y)
select count(*) from generate_series(1,1000) x where x not in (select y * 3 from generate_series(1,500) y)
-- abbreviated sort keys (text, bpchar, bytea, uuid): radix sort partitions and the order of equal keys
select x, (x % 4)::text m from generate_series(1,90) x order by m
select x, (x % 4)::text m from generate_series(1,45) x order by m
select x, (x % 4)::text m from generate_series(1,10) x order by m
select x, (x % 4)::text m from generate_series(1,45) x order by m, x % 9
select x, (x % 4)::text m from generate_series(1,45) x order by m desc
select x, 'abcdefghij' || (x % 3) m from generate_series(1,300) x order by m
select x, 'abcdefghij' || (x % 3) m from generate_series(1,300) x order by m nulls first
select x, (x % 5)::text::bytea m from generate_series(1,60) x order by m
select x, ((x % 7)::text)::char(3) m from generate_series(1,60) x order by m
select x, md5((x % 6)::text)::uuid m from generate_series(1,60) x order by m
select x, case when x % 4 = 0 then null else 'p' || (x % 3) end m from generate_series(1,80) x order by m
select x, 'k' || (x % 200) m from generate_series(1,1000) x order by m
select x, repeat('z', 70) || (x % 5) m from generate_series(1,400) x order by m
select x, (x % 4)::text m from generate_series(1,90) x order by m limit 30
select x, 'abcdefghij' || (x % 200) m from generate_series(1,1000) x order by m
select x, 'abcdefgh' || (x % 3) m, x % 2 k from generate_series(1,500) x order by m, k
select x, 'ab' || (x % 150) m from generate_series(1,700) x order by m desc
select x, ('abcdefghij' || (x % 200))::bytea m from generate_series(1,700) x order by m
