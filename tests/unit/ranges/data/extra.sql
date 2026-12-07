-- Range and multirange cases beyond the regression tests (tests/harness/tools/diff_ranges.py).
-- text I/O of every built-in range type
select '[1,10)'::int4range, '(1,10]'::int4range, '[1,10]'::int4range, '(1,2)'::int4range, '(,)'::int4range;
select '[-2147483648,2147483647)'::int4range, '[1,2147483647]'::int4range;
select '[-9223372036854775808,0]'::int8range, '(0,9223372036854775807)'::int8range;
select '[1,9223372036854775807]'::int8range;
select '[1.50,2.250]'::numrange, '(-1e10,1e-10)'::numrange, '[NaN,NaN]'::numrange;
select '[2000-01-01,2000-12-31]'::daterange, '(2000-01-01,2000-01-02)'::daterange, '[-infinity,infinity]'::daterange;
select '(infinity,infinity)'::daterange, '[2000-01-01,)'::daterange;
select '["2000-01-01 00:00","2000-01-01 12:30:01.5")'::tsrange, '[-infinity,infinity]'::tsrange;
set timezone = 'UTC';
select '["2000-01-01 00:00+02","2000-01-01 12:30:01.5-05")'::tstzrange;
reset timezone;
select '  [ 1 , 5 )  '::int4range, 'EMPTY'::int4range, ' empty '::int4range;
select '[,]'::int4range, '(,]'::int4range, '[,5]'::int4range;
-- text I/O errors
select ''::int4range;
select '['::int4range;
select '[1'::int4range;
select '[1,'::int4range;
select '[1,2'::int4range;
select '[1,2) x'::int4range;
select '1,2'::int4range;
select '[1,2,3)'::int4range;
select '[x,2)'::int4range;
select '[2,1)'::int4range;
select '[2147483647,2147483647]'::int4range;
select '[1,"2)'::int4range;
select 'emptyx'::int4range;
select '[1.5,2)'::int4range;
-- quoting on output
create type textrange_x as range (subtype = text, collation = "C");
select '[a,"b c")'::textrange_x, '["",z]'::textrange_x, '["a\"b","c\\d")'::textrange_x, '[" ",",")'::textrange_x;
select textrange_x('(', ')'), textrange_x('a', null), textrange_x(null, null, '()');
select textrange_x('b', 'a');
select '{[a,"b c"), ["x y",z]}'::textrange_xmultirange;
drop type textrange_x;
-- constructors
select int4range(1, 10, '[]'), int4range(1, 10, '(]'), int4range(1, 10, '()'), int4range(null, 10), int4range(1, null, '[]');
select int4range(1, 10, 'x');
select int4range(1, 10, '[[');
select int4range(1, 10, null);
select int4range(5, 5), int4range(5, 5, '[]'), int4range(5, 5, '(]'), int4range(5, 6, '()');
select int8range(1, 2, '(]'), numrange(1, 1, '[]'), numrange(1, 1), daterange('2000-01-01', '2000-01-01', '[]');
select daterange('infinity', 'infinity', '[]'), daterange('-infinity', '2000-01-01', '[]');
select tsrange('2000-01-01', '2000-01-02', '[]'), tstzrange(null, null);
-- accessors
select lower(r), upper(r), isempty(r), lower_inc(r), upper_inc(r), lower_inf(r), upper_inf(r)
  from (values ('[1,5)'::int4range), ('empty'), ('(,)'), ('(1,)'), (null)) v(r);
select lower('[1.5,2.5]'::numrange), upper('[,2.5]'::numrange), lower('empty'::daterange);
-- operators
select r1 = r2, r1 <> r2, r1 < r2, r1 <= r2, r1 > r2, r1 >= r2, r1 @> r2, r1 <@ r2, r1 && r2, r1 << r2, r1 >> r2,
       r1 &< r2, r1 &> r2, r1 -|- r2
  from (values ('[1,5)'::int4range, '[5,8)'::int4range), ('[1,5)', '[1,5)'), ('empty', '[1,2)'), ('(,)', 'empty'),
               ('(,3)', '[2,)'), ('[3,4)', '(,3)'), ('[10,20)', '[1,5)'), ('[1,5)', '[2,3)')) v(r1, r2);
select r + s, r * s from (values ('[1,5)'::int4range, '[3,8)'::int4range), ('[1,5)', 'empty'), ('(,3)', '[2,)')) v(r, s);
select '[1,5)'::int4range + '[6,8)'::int4range;
select '[1,10)'::int4range - '[3,5)'::int4range;
select '[1,10)'::int4range - '[3,15)'::int4range, '[1,10)'::int4range - '(,)'::int4range, '[1,10)'::int4range - 'empty'::int4range;
select range_merge('[1,3)'::int4range, '[5,8)'::int4range), range_merge('empty'::int4range, '[5,8)'::int4range);
select '[1,5)'::int4range @> 3, 3 <@ '[1,5)'::int4range, '[1,5)'::int4range @> 5, '(,)'::int4range @> null::int;
select '[2000-01-01,2000-02-01)'::daterange @> '2000-01-15'::date;
select int4range(1, 5) @> '[1,5)'::int4range;
-- comparison and sorting
select r from (values ('[1,5)'::int4range), ('empty'), ('(,3)'), ('[1,3)'), ('[1,5]'), ('(1,5)'), ('[0,)'), ('(,)')) v(r)
  order by r;
select r from (values ('{[1,5)}'::int4multirange), ('{}'), ('{(,3)}'), ('{[1,3),[4,5)}'), ('{[1,3)}')) v(r) order by r;
select range_cmp('[1,5)'::int4range, '[1,6)'::int4range), multirange_cmp('{[1,5)}'::int4multirange, '{}');
-- hashing
select hash_range('[1,5)'::int4range), hash_range('empty'::int4range), hash_range('(,)'::int4range),
       hash_range('[1.5,2)'::numrange), hash_range('[2000-01-01,2000-02-01)'::daterange);
select hash_range_extended('[1,5)'::int4range, 0), hash_range_extended('[1,5)'::int4range, 42),
       hash_range_extended('empty'::int4range, 1);
select hash_multirange('{[1,5)}'::int4multirange), hash_multirange('{}'::int4multirange),
       hash_multirange_extended('{[1,5),[7,9)}'::int4multirange, 7);
-- subtype difference and canonical functions
select int4range_subdiff(5, 2), int8range_subdiff(2, 5), numrange_subdiff(1.5, 0.25), daterange_subdiff('2000-03-01', '2000-02-01');
select tsrange_subdiff('2000-01-02', '2000-01-01'), tstzrange_subdiff('2000-01-02 00:00+00', '2000-01-01 00:00+00');
select int4range_canonical('(1,5]'::int4range), daterange_canonical('(2000-01-01,2000-01-05]'::daterange);
-- multiranges: I/O
select '{}'::int4multirange, ' { } '::int4multirange, '{[1,2)}'::int4multirange, '{ [1,2) , [3,4) }'::int4multirange;
select '{[1,3),[2,5),[7,8),empty}'::int4multirange, '{(,1),[1,)}'::int4multirange, '{[1,2),[2,3)}'::int4multirange;
select '{[1.5,2),[1.75,3]}'::nummultirange, '{[2000-01-01,2000-01-05),[2000-01-05,2000-01-07]}'::datemultirange;
select ''::int4multirange;
select '{'::int4multirange;
select '{[1,2)'::int4multirange;
select '{[1,2),}'::int4multirange;
select '{[1,2)} x'::int4multirange;
select '{[1,2) [3,4)}'::int4multirange;
select '[1,2)'::int4multirange;
select '{[x,2)}'::int4multirange;
select '{empt}'::int4multirange;
-- multiranges: constructors and functions
select int4multirange(), int4multirange('[1,2)'::int4range), int4multirange('[1,2)', '[5,6)', '[2,3)'),
       int4multirange(variadic array['[1,2)'::int4range, '[3,4)']);
select int4multirange(null::int4range);
select int4multirange('[1,2)'::int4range, null);
select int4multirange(variadic null::int4range[]);
select int4multirange(variadic '{}'::int4range[]);
select lower(m), upper(m), isempty(m), lower_inc(m), upper_inc(m), lower_inf(m), upper_inf(m)
  from (values ('{[1,5),[7,9]}'::int4multirange), ('{}'), ('{(,3),[5,)}')) v(m);
select m + n, m - n, m * n
  from (values ('{[1,5),[7,9)}'::int4multirange, '{[3,8)}'::int4multirange), ('{}', '{[1,2)}'), ('{(,)}', '{[1,2),[4,5)}')) v(m, n);
select range_merge('{[1,5),[7,9)}'::int4multirange), range_merge('{}'::int4multirange);
select unnest('{[1,5),[7,9),[12,20)}'::int4multirange), unnest('{}'::int4multirange);
select multirange('[1,5)'::int4range), multirange('empty'::numrange);
select '{[1,5),[7,9)}'::int4multirange @> 8, '{[1,5),[7,9)}'::int4multirange @> 6, 4 <@ '{[1,5)}'::int4multirange;
select '{[1,5),[7,9)}'::int4multirange @> '[2,3)'::int4range, '[2,3)'::int4range <@ '{[1,5)}'::int4multirange,
       '[1,9)'::int4range @> '{[1,5),[7,9)}'::int4multirange, '{[1,5)}'::int4multirange <@ '[1,9)'::int4range;
select m && r, m << r, m >> r, m &< r, m &> r, m -|- r, r && m, r << m, r >> m, r &< m, r &> m, r -|- m
  from (values ('{[1,5),[7,9)}'::int4multirange, '[5,7)'::int4range), ('{}', '[1,2)'), ('{[1,3)}', 'empty'),
               ('{[10,12)}', '[1,3)')) v(m, r);
select m && n, m << n, m >> n, m &< n, m &> n, m -|- n, m @> n, m <@ n, m = n, m <> n, m < n
  from (values ('{[1,5),[7,9)}'::int4multirange, '{[5,7)}'::int4multirange), ('{}', '{[1,2)}'), ('{[1,3)}', '{[1,3)}')) v(m, n);
-- aggregates
select range_agg(r) from (values ('[1,3)'::int4range), ('[5,7)'), ('[2,4)'), (null), ('empty')) v(r);
select range_agg(r) from (values (null::int4range)) v(r);
select range_agg(m) from (values ('{[1,3),[10,12)}'::int4multirange), ('{[2,5)}'), ('{}')) v(m);
select range_intersect_agg(r) from (values ('[1,10)'::int4range), ('[3,12)'), ('(2,8]')) v(r);
select range_intersect_agg(r) from (values ('[1,10)'::int4range), ('empty')) v(r);
select range_intersect_agg(m) from (values ('{[1,10),[20,30)}'::int4multirange), ('{[5,25)}')) v(m);
select k, range_agg(r order by r) from (values (1, '[1,3)'::int4range), (1, '[3,5)'), (2, '[7,9)'), (2, '(,1)')) v(k, r)
  group by k order by k;
-- set-returning and minus
select * from range_minus_multi('[1,10)'::int4range, '[3,5)'::int4range);
select * from range_minus_multi('[1,10)'::int4range, '(,)'::int4range);
select * from multirange_minus_multi('{[1,10)}'::int4multirange, '{[3,5),[7,8)}'::int4multirange);
-- casts and binary-ish round trips
select '[1,5)'::int4range::text, '{[1,5)}'::int4multirange::text, '[1,5)'::int4range::int4multirange;
select array['[1,5)'::int4range, 'empty', '(,)'], array['{[1,5)}'::int4multirange, '{}'];
select '{"[1,5)","empty"}'::int4range[], '{"{[1,5)}","{}"}'::int4multirange[];
-- pg_input_is_valid
select pg_input_is_valid('[1,5)', 'int4range'), pg_input_is_valid('[1,5', 'int4range'),
       pg_input_is_valid('[5,1)', 'int4range'), pg_input_is_valid('{[1,5)}', 'int4multirange'),
       pg_input_is_valid('{[1,5)', 'int4multirange'), pg_input_is_valid('[1,2147483647]', 'int4range');
select pg_input_is_valid('42', 'int4'), pg_input_is_valid('x', 'int4'), pg_input_is_valid('1e400', 'float8'),
       pg_input_is_valid('2000-13-01', 'date'), pg_input_is_valid('abc', 'varchar(2)');
select pg_input_is_valid('1', 'no_such_type');
-- tables, filters and plans
create table range_corpus_t (id int, r int4range, m int4multirange, d daterange);
insert into range_corpus_t select i, int4range(i, i + 10), int4multirange(int4range(i, i + 2), int4range(i + 5, i + 7)),
  daterange('2000-01-01'::date + i, '2000-01-01'::date + i + 3) from generate_series(1, 50) i;
insert into range_corpus_t values (100, 'empty', '{}', 'empty'), (101, null, null, null);
select count(*) from range_corpus_t where r && '[5,8)';
select count(*) from range_corpus_t where r @> 20;
select count(*) from range_corpus_t where 20 <@ r;
select count(*) from range_corpus_t where r <@ '[1,30)';
select count(*) from range_corpus_t where m @> 7;
select count(*) from range_corpus_t where m && '[10,12)'::int4range;
select count(*) from range_corpus_t where m && '{[10,12),[40,41)}';
select count(*) from range_corpus_t where isempty(r);
select count(*) from range_corpus_t where r = 'empty';
select count(*) from range_corpus_t where d @> '2000-01-20'::date;
select id, r, m from range_corpus_t where r -|- '[1,3)' order by id;
select id from range_corpus_t where r << '[5,6)' order by id;
select id from range_corpus_t where r >> '[45,46)' order by id;
select range_agg(r) from range_corpus_t;
select range_agg(m) from range_corpus_t where id < 5;
select range_intersect_agg(r) from range_corpus_t where id between 3 and 7;
explain (costs off) select * from range_corpus_t where r && '[5,8)';
explain select * from range_corpus_t where r && '[5,8)';
explain select * from range_corpus_t where r @> 20;
explain select * from range_corpus_t where r <@ 'empty';
explain select * from range_corpus_t where r @> 'empty'::int4range;
explain select * from range_corpus_t where r < 'empty'::int4range;
explain select * from range_corpus_t where r <= 'empty'::int4range;
explain select * from range_corpus_t where r > 'empty'::int4range;
explain select * from range_corpus_t where m && '{[10,12)}';
explain select * from range_corpus_t where m @> 5;
explain select * from range_corpus_t where m @> '[1,2)'::int4range;
explain select * from range_corpus_t where m && '{}';
explain select * from range_corpus_t where m <@ '{}';
explain select * from range_corpus_t where m @> '{}'::int4multirange;
explain (costs off) select * from range_corpus_t where id <@ int4range(1, 10);
explain (costs off) select * from range_corpus_t where id <@ int4range(1, null);
explain (costs off) select * from range_corpus_t where int4range(null, 10, '[]') @> id;
explain (costs off) select * from range_corpus_t where id <@ 'empty'::int4range;
explain (costs off) select * from range_corpus_t where id <@ '(,)'::int4range;
explain (costs off) select * from range_corpus_t where (id + 1) <@ '[1,5)'::int4range;
drop table range_corpus_t;
