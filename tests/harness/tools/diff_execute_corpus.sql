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
