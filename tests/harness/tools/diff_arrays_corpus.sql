-- Arrays (E09.10): the differential corpus of diff_arrays.py (run through diff_execute.py's capture / runner).
-- Every value reaches the functions at run time: multi-row VALUES lists (a single-row one is flattened and
-- constant-folded by the planner), text-to-array casts (CoerceViaIO: array_in) and Vars.
--
-- array_in / array_out per element type
select a::int2[] from (values ('{1,-2,32767,-32768}'), ('{}'), ('{{1,2},{3,4}}'), ('[0:1]={5,6}'), (null)) v(a)
select a::int4[] from (values ('{1,2,3}'), (' { 1 , 2 , 3 } '), ('{NULL,1,null}'), ('[-3:-1]={7,8,9}'), ('{{{1}},{{2}}}')) v(a)
select a::int8[] from (values ('{9223372036854775807,-9223372036854775808}'), ('{0}'), ('[2:2][3:4]={{1,2}}')) v(a)
select a::oid[] from (values ('{0,4294967295,23}'), ('{}')) v(a)
select a::float4[] from (values ('{1.5,-0,NaN,Infinity,-Infinity,1e-45}'), ('{3.4028235e38}')) v(a)
select a::float8[] from (values ('{0.1,-1.7976931348623157e+308,NaN,5e-324}'), ('{1,2.5}')) v(a)
select a::numeric[] from (values ('{1.50,-0.001,NaN,Infinity,123456789012345678901234567890}'), ('{{1},{2.0}}')) v(a)
select a::bool[] from (values ('{t,f,true,false,yes,no,on,off,1,0}'), ('{NULL}')) v(a)
select a::"char"[] from (values ('{a,b,"",\\101}'), ('{x}')) v(a)
select a::name[] from (values ('{abc,"with space",""}'), ('{x}')) v(a)
select a::text[] from (values ('{a,b c,"d,e","f\"g","h\\i","",NULL,"NULL",null,"null"}'), ('{{a,b},{c,d}}')) v(a)
select a::text[] from (values ('{ a  b , " c " ,d\ ,\{,\}}'), ('{x\,y,"{}",\\\\}')) v(a)
select a::varchar[] from (values ('{abc,"x y"}'), ('{}')) v(a)
select a::varchar(2)[] from (values ('{abc,"x y",z}'), ('{}')) v(a)
select a::bpchar(3)[] from (values ('{a,bb,ccc}'), ('{"x  "}')) v(a)
select a::date[] from (values ('{2000-01-01,infinity,"4714-11-24 BC"}'), ('{1999-12-31}')) v(a)
select a::time[] from (values ('{12:34:56,"24:00:00"}'), ('{00:00}')) v(a)
select a::timetz[] from (values ('{"12:34:56+05:30"}'), ('{"00:00:00-15:59:59"}')) v(a)
select a::timestamp[] from (values ('{"2000-01-01 00:00:00",-infinity}'), ('{"294276-12-31 23:59:59.999999"}')) v(a)
select a::interval[] from (values ('{"1 year 2 mons","-00:00:00.000001",infinity}'), ('{"3 days"}')) v(a)
select a::money[] from (values ('{"$1,234.56","-$0.01"}'), ('{0}')) v(a)
select a::int4[] from (values ('[1:3]={1,2,3}'), ('[0:0]={1}'), ('[2147483646:2147483646]={1}'), ('[-2147483648:-2147483648]={1}')) v(a)
select a::int4[] from (values ('[1:2][1:2]={{1,2},{3,4}}'), ('[3]={1,2,3}'), ('[1:1]={{1}}'), ('{{},{}}'), ('{}')) v(a)
select a::text[] from (values ('{{"a"},{NULL}}'), (E'{\ta\t,\n"b"\n}'), ('  {}  ')) v(a)
select a::int4[] from (values ('{1,2,3}'), ('[1:3]={1,2,3}')) v(a) where a::int4[] = '{1,2,3}'
-- array_in errors
select a::int4[] from (values ('{1,2}'), ('1,2')) v(a)
select a::int4[] from (values ('{1,2}'), ('[1:2]{1,2}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[1:2]=1,2')) v(a)
select a::int4[] from (values ('{1,2}'), ('{1,2}x')) v(a)
select a::int4[] from (values ('{1,2}'), ('{1,2} }')) v(a)
select a::int4[] from (values ('{1,2}'), ('[1:2][1:2][1:2][1:2][1:2][1:2][1:2]={1}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[a]={1}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[1:]={1}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[1:2={1,2}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[2:1]={1}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[1:2147483647]={1}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[0:2147483646]={1}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[99999999999]={1}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{1,{2}}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{{{{{{{1}}}}}}}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{{1},2}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{1,,2}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{,1}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{1 2}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{{1,2},{3}}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{{1},{2,3}}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[1:3]={1,2}')) v(a)
select a::int4[] from (values ('{1,2}'), ('[1:2]={{1},{2}}')) v(a)
select a::text[] from (values ('{a}'), ('{"a"b}')) v(a)
select a::text[] from (values ('{a}'), ('{a{b}')) v(a)
select a::text[] from (values ('{a}'), ('{a"b"}')) v(a)
select a::text[] from (values ('{a}'), ('{"a')) v(a)
select a::text[] from (values ('{a}'), ('{a\')) v(a)
select a::text[] from (values ('{a}'), ('{a,')) v(a)
select a::text[] from (values ('{a}'), ('')) v(a)
select a::text[] from (values ('{a}'), ('{}}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{1,a}')) v(a)
select a::int4[] from (values ('{1,2}'), ('{1,99999999999}')) v(a)
select a::varchar(2)[] from (values ('{ab}'), ('{"x y"}')) v(a)
select a::bool[] from (values ('{t}'), ('{maybe}')) v(a)
select a::date[] from (values ('{2000-01-01}'), ('{2000-13-01}')) v(a)
-- dimension functions
select array_ndims(a), array_dims(a), array_lower(a, 1), array_upper(a, 1), array_length(a, 1), cardinality(a) from (values ('{1,2,3}'::int[]), ('{}'), ('[-2:0]={1,2,3}'), ('{{1,2},{3,4},{5,6}}'), (null)) v(a)
select array_lower(a, 2), array_upper(a, 2), array_length(a, 2), array_length(a, 0), array_length(a, 3) from (values ('{1,2,3}'::int[]), ('{{1,2},{3,4},{5,6}}'), ('[5:5][-1:0]={{1,2}}')) v(a)
-- comparison
select a, b, a = b, a <> b, a < b, a > b, a <= b, a >= b, btarraycmp(a, b) from (values ('{1,2}'::int[], '{1,2}'::int[]), ('{1,2}', '{1,3}'), ('{1,2}', '{1,2,0}'), ('{1,2}', '[0:1]={1,2}'), ('{1,NULL}', '{1,2}'), ('{NULL}', '{NULL}'), ('{}', '{}'), ('{}', '{1}'), ('{{1,2}}', '{1,2}'), ('{{1},{2}}', '{{1,2}}')) v(a, b)
select a, b, a = b, a < b, btarraycmp(a, b) from (values ('{a,b}'::text[], '{a,c}'::text[]), ('{B}', '{a}'), ('{"",x}', '{"",x}'), ('{aa}', '{a}')) v(a, b)
select a, b, a = b, a < b from (values ('{1.0,2}'::numeric[], '{1,2.00}'::numeric[]), ('{NaN}', '{Infinity}')) v(a, b)
select a, b, a = b, a < b from (values ('{1.5,NaN}'::float8[], '{1.5,NaN}'::float8[]), ('{-0}', '{0}')) v(a, b)
select greatest(a, b), least(a, b) from (values ('{1,2}'::int[], '{1,3}'::int[]), ('{5}', '{4,9}')) v(a, b)
select max(a), min(a) from (values ('{1,2}'::int[]), ('{1,3}'), ('{0,9}'), (null)) v(a)
-- @>, <@, &&
select a, b, a @> b, a <@ b, a && b from (values ('{1,2,3}'::int[], '{3,1}'::int[]), ('{1,2}', '{4}'), ('{1,NULL}', '{NULL}'), ('{}', '{}'), ('{1,2}', '{}'), ('{{1,2},{3,4}}', '{4,1}'), ('{1,1,1}', '{1}')) v(a, b)
select a @> b, a && b from (values ('{a,B}'::text[], '{b}'::text[]), ('{x,y}', '{y}')) v(a, b)
-- ||
select a || b from (values ('{1,2}'::int[], '{3,4}'::int[]), ('{}', '{1}'), ('{1}', '{}'), ('{1,2}', '{{3,4}}'), ('{{1,2}}', '{3,4}'), ('{{1,2}}', '{{3,4}}'), ('[0:1]={1,2}', '[5:6]={3,4}'), (null, '{1}'), ('{1}', null), (null, null)) v(a, b)
select a || 9, 9 || a, a || null::int, null::int || a from (values ('{1,2}'::int[]), ('{}'), ('[-1:0]={5,6}'), (null)) v(a)
select array_append(a, 'x'), array_prepend('y', a), array_cat(a, a) from (values ('{a,b}'::text[]), ('{}'), (null)) v(a)
select a || b from (values ('{1,2}'::int[], '{3}'::int[]), ('{{1,2}}', '{{3}}')) v(a, b)
select a || b from (values ('{1,2}'::int[], '{3}'::int[]), ('{{1,2}}', '{{{3}}}')) v(a, b)
select a || b from (values ('{{1,2}}'::int[], '{3,4}'::int[]), ('{{1,2}}', '{3}')) v(a, b)
select a || b from (values ('{1}'::int[], '{{1,2}}'::int[]), ('{3}', '{{1,2}}')) v(a, b)
select a || b from (values ('{1}'::int[], '{{1}}'::int[]), ('[2:2][1:1]={{1}}', '[1:1][2:2]={{1}}')) v(a, b)
select a || 1 from (values ('{1}'::int[]), ('{{1}}')) v(a)
select 1 || a from (values ('{1}'::int[]), ('{{1}}')) v(a)
select a || 1 from (values ('{1}'::int[]), ('[2147483646:2147483646]={1}')) v(a)
-- search
select array_position(a, 2), array_position(a, 2, 3), array_positions(a, 2), array_position(a, null), array_positions(a, null) from (values ('{1,2,3,2,NULL}'::int[]), ('[0:2]={2,2,2}'), ('{}'), (null)) v(a)
select array_position(a, 'b'), array_positions(a, 'b') from (values ('{a,b,c,b}'::text[]), ('{B}')) v(a)
select array_position(a, 1) from (values ('{1}'::int[]), ('{{1}}')) v(a)
select array_positions(a, 1) from (values ('{1}'::int[]), ('{{1}}')) v(a)
select array_position(a, 1, b) from (values ('{1}'::int[], 1), ('{1}', null)) v(a, b)
select array_remove(a, 2), array_remove(a, null), array_replace(a, 2, 9), array_replace(a, null, 0), array_replace(a, 2, null) from (values ('{1,2,3,2,NULL}'::int[]), ('[0:2]={2,2,2}'), ('{}'), (null)) v(a)
select array_remove(a, 'b') from (values ('{a,b,c}'::text[]), ('{b}')) v(a)
select array_remove(a, 1) from (values ('{1}'::int[]), ('{{1}}')) v(a)
-- array_fill
select array_fill(a, b), array_fill(a, b, c) from (values (7, '{2,3}'::int[], '{0,-1}'::int[]), (null, '{2}', '{5}'), (1, '{}', '{}'), (2, '{0}', '{1}')) v(a, b, c)
select array_fill(a, b) from (values ('x'::text, '{3}'::int[]), ('y', '{1,1}')) v(a, b)
select array_fill(a, b) from (values (1, '{3}'::int[]), (1, null)) v(a, b)
select array_fill(a, b, c) from (values (1, '{3}'::int[], '{1}'::int[]), (1, '{3}', null)) v(a, b, c)
select array_fill(a, b) from (values (1, '{3}'::int[]), (1, '{{1}}')) v(a, b)
select array_fill(a, b) from (values (1, '{3}'::int[]), (1, '{1,NULL}')) v(a, b)
select array_fill(a, b, c) from (values (1, '{3}'::int[], '{1}'::int[]), (1, '{3}', '{1,2}')) v(a, b, c)
select array_fill(a, b) from (values (1, '{3}'::int[]), (1, '{1,1,1,1,1,1,1}')) v(a, b)
select array_fill(a, b) from (values (1, '{3}'::int[]), (1, '{-1}')) v(a, b)
select array_fill(a, b, c) from (values (1, '{3}'::int[], '{1}'::int[]), (1, '{2}', '{2147483647}')) v(a, b, c)
-- array_to_string / string_to_array
select array_to_string(a, ','), array_to_string(a, '-', '*'), array_to_string(a, '') from (values ('{1,2,NULL,3}'::int[]), ('{}'), ('{{1,2},{3,4}}'), (null)) v(a)
select array_to_string(a, b, c) from (values ('{a,NULL}'::text[], ',', null), ('{a}', null, 'x')) v(a, b, c)
select string_to_array(a, b), string_to_array(a, b, 'x') from (values ('a,b,,c', ','), ('axbxc', 'x'), ('abc', ''), ('abc', null), ('', ','), (null, ','), ('ab,,cd,', ',,'), ('héllo', null)) v(a, b)
-- unnest, generate_subscripts
select unnest(a) from (values ('{1,2,NULL}'::int[]), ('{}'), ('{{3,4},{5,6}}'), (null)) v(a)
select * from unnest('{a,b,NULL}'::text[]) x
select * from unnest('{1,2}'::int[], '{a,b,c}'::text[]) as u(x, y)
select * from unnest('{{a,b},{c,d}}'::text[]) with ordinality u(x, n)
select generate_subscripts(a, 1), generate_subscripts(a, 1, true) from (values ('[-1:1]={1,2,3}'::int[]), ('{}'), ('{{1,2},{3,4}}')) v(a)
select generate_subscripts(a, 2) from (values ('{{1,2,3},{4,5,6}}'::int[]), ('{1}')) v(a)
-- array_agg
select array_agg(x) from generate_series(1, 5) x
select array_agg(x) from generate_series(1, 0) x
select array_agg(x::text) from generate_series(1, 3) x
select array_agg(nullif(x, 2)) from generate_series(1, 3) x
select x % 2, array_agg(x) from generate_series(1, 7) x group by x % 2 order by 1
select array_agg(a) from (values ('{1,2}'::int[]), ('{3,4}'), ('{5,6}')) v(a)
select array_agg(a) from (values ('[0:1]={1,2}'::int[]), ('[0:1]={3,4}')) v(a)
select array_agg(a) from (values ('{1,2}'::int[]), (null)) v(a)
select array_agg(a) from (values ('{1,2}'::int[]), ('{}')) v(a)
select array_agg(a) from (values ('{1,2}'::int[]), ('{1}')) v(a)
select array_agg(a) from (values ('{}'::int[]), ('{1}')) v(a)
select array_agg(x), array_agg(x) filter (where x > 2), count(*) from generate_series(1, 4) x
select array_agg(a) from (values ('{{1}}'::int[]), ('{{2}}')) v(a)
-- trim_array, array_reverse, array_sort, shuffle, sample
select trim_array(a, 1), trim_array(a, 0) from (values ('{1,2,3}'::int[]), ('[0:2]={1,2,3}'), ('{{1,2},{3,4}}'), ('{1}')) v(a)
select trim_array(a, 2) from (values ('{1,2,3}'::int[]), ('{1}')) v(a)
select trim_array(a, -1) from (values ('{1,2,3}'::int[]), ('{1}')) v(a)
select trim_array(a, 1) from (values ('{1,2,3}'::int[]), ('{}')) v(a)
select array_reverse(a) from (values ('{1,2,3}'::int[]), ('{}'), ('{{1,2},{3,4},{5,6}}'), ('[-1:1]={1,NULL,3}'), ('{7}')) v(a)
select array_sort(a), array_sort(a, true), array_sort(a, false, true), array_sort(a, true, false) from (values ('{3,1,NULL,2}'::int[]), ('{}'), ('{{3,4},{1,2},{1,1}}'), ('{5}')) v(a)
select array_sort(a) from (values ('{b,A,a,B}'::text[]), ('{"",NULL}')) v(a)
select array_sort(a) from (values ('[0:2]={3,1,2}'::int[]), ('[5:6][2:3]={{3,4},{1,2}}')) v(a)
select cardinality(array_shuffle(a)), array_sort(array_shuffle(a)) = array_sort(a), array_dims(array_shuffle(a)) from (values ('{1,2,3,4,5}'::int[]), ('[0:1][1:2]={{1,2},{3,4}}'), ('{}')) v(a)
select cardinality(array_sample(a, 2)), array_sample(a, 2) <@ a, array_dims(array_sample(a, 1)) from (values ('{1,2,3,4,5}'::int[]), ('[0:1][1:2]={{1,2},{3,4}}')) v(a)
select array_sample(a, 0) from (values ('{1,2,3}'::int[]), ('{}')) v(a)
select array_sample(a, 4) from (values ('{1,2,3}'::int[]), ('{}')) v(a)
-- width_bucket, hashing
select width_bucket(x, '{1,3,5,7}'::int[]), width_bucket(x::float8, '{1,3,5,7}'::float8[]), width_bucket(x::numeric, '{1,3,5,7}'::numeric[]) from generate_series(0, 8) x
select width_bucket(x, a) from (values (1, '{1,2}'::int[]), (1, '{{1,2}}')) v(x, a)
select width_bucket(x, a) from (values (1, '{1,2}'::int[]), (1, '{1,NULL}')) v(x, a)
select width_bucket(x, a) from (values ('b'::text, '{a,c}'::text[]), ('z', '{}')) v(x, a)
select hash_array(a), hash_array_extended(a, 0), hash_array_extended(a, 42) from (values ('{1,2,3}'::int[]), ('{}'), ('{NULL}'), ('{{1,2},{3,4}}'), ('[0:2]={1,2,3}')) v(a)
select hash_array(a), hash_array_extended(a, 7) from (values ('{a,b}'::text[]), ('{"",NULL}')) v(a)
select hash_array(a), hash_array_extended(a, 7) from (values ('{1.5,NaN,0,-0}'::float8[]), ('{1,2}'::int8[]::float8[])) v(a)
select hash_array(a), hash_array_extended(a, 7) from (values ('{1.5,2.00}'::numeric[]), ('{NaN,-0}')) v(a)
select hash_array(a) from (values ('{t,f}'::bool[]), ('{f}')) v(a)
select hash_array(a) from (values ('{2000-01-01}'::date[]), ('{infinity}')) v(a)
select hash_array(a) from (values ('{1}'::int2[]), ('{-1}')) v(a)
select hash_array(a) from (values ('{"1 day"}'::interval[]), ('{"12:00"}')) v(a)
select hash_array(a) from (values ('{abc}'::name[]), ('{x}')) v(a)
select hash_array(a) from (values ('{a}'::"char"[]), ('{\\377}')) v(a)
-- executor: ArrayExpr, ScalarArrayOpExpr, SubscriptingRef, ArrayCoerceExpr
select array[x, x * 2, null] from generate_series(1, 3) x
select array[x::text, 'a'] from generate_series(1, 2) x
select array[array[x, x], array[x + 1, x + 2]] from generate_series(1, 2) x
select array[a, b] from (values ('{1,2}'::int[], '{3,4}'::int[]), ('{1}', null), (null, null), ('{}', '{}'), ('{}', null)) v(a, b)
select array[a, b] from (values ('{1,2}'::int[], '{3,4}'::int[]), ('{1,2}', '{3}')) v(a, b)
select array[a, b] from (values ('{1,2}'::int[], '{3,4}'::int[]), ('{1,2}', '{}')) v(a, b)
select array[a, b] from (values ('{1}'::int[], '{3}'::int[]), ('[0:0]={1}', '{3}')) v(a, b)
select array[]::int[], array[x] from generate_series(1, 2) x
select x, x in (1, 3, 5), x not in (1, 3, 5), x = any('{2,4}'::int[]), x <> all('{2,4}'::int[]), x > any('{3}'::int[]) from generate_series(1, 5) x
select x, x in (1, null), x not in (1, null), x = any(a), x = all(a) from (values (1, '{1,1}'::int[]), (2, '{1,NULL}'), (null, '{1}'), (null, '{}'), (3, null), (1, '{}')) v(x, a)
select x from generate_series(1,5) x where x in (1, 3, 5)
select x from generate_series(1, 20) x where x in (1, 3, 5, 7, 9, 11, 13, 15, 17, 19)
select x from generate_series(1, 20) x where x not in (1, 3, 5, 7, 9, 11, 13, 15, 17, 19)
select t from (values ('a'::text), ('b'), ('c')) v(t) where t in ('a', 'c', 'x')
select t, t = any(a), t <> all(a) from (values ('ab'::text, '{a%,ab}'::text[]), ('x', '{y,NULL}')) v(t, a)
select a[1], a[2], a[0], a[1][1], a[2:3], a[:2], a[2:], a[:] from (values ('{1,2,3}'::int[]), ('[0:1]={5,6}'), ('{{1,2},{3,4}}'), ('{}'), (null)) v(a)
select a[i], a[i:j], a[i][j] from (values ('{10,20,30}'::int[], 2, 3), ('{10,20,30}', null, 1), ('{{1,2},{3,4}}', 2, 1), ('{10,20,30}', 3, 1)) v(a, i, j)
select a[2], a[1:1] from (values ('{a,b,NULL}'::text[]), ('{x}')) v(a)
select (array[x, x + 1])[2], (array[x, x + 1])[1:1] from generate_series(1, 2) x
select a::int8[], a::text[], a::float8[], a::numeric[] from (values ('{1,2,NULL}'::int[]), ('[0:1]={-5,6}'), ('{}'), ('{{1,2},{3,4}}'), (null)) v(a)
select a::varchar(2)[], a::int[], a::varchar[] from (values ('{ab,cde}'::text[]::varchar[]), ('{1,22}')) v(a)
select a::int[] from (values ('{1,2}'::text[]), ('{x}')) v(a)
select a::int2[] from (values ('{1,2}'::int[]), ('{40000}')) v(a)
-- catalog array columns
select oid, proargtypes, proallargtypes, proargmodes, proargnames from pg_proc where oid in (1574, 2331, 6105) order by oid
select indexrelid, indkey, indclass, indoption from pg_index where indexrelid in (2662, 2659) order by 1
select relname, reloptions from pg_class where oid in (1259, 2662) order by 1
select proname, proargtypes[0], proargtypes[1], array_length(proargtypes, 1), array_lower(proargtypes, 1) from pg_proc where oid in (177, 1574) order by 1
select typname, typarray, array_ndims(array[typname]) from pg_type where oid in (16, 1000) order by 1
