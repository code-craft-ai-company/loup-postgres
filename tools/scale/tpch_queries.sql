\timing on
set max_parallel_workers_per_gather=0;
\echo q1
select l_returnflag, l_linestatus, sum(l_quantity), sum(l_extendedprice), sum(l_extendedprice*(1-l_discount)), sum(l_extendedprice*(1-l_discount)*(1+l_tax)), avg(l_quantity), avg(l_discount), count(*) from lineitem where l_shipdate <= date '1998-12-01' - interval '90 day' group by 1,2 order by 1,2;
\echo q3
select l_orderkey, sum(l_extendedprice*(1-l_discount)) as revenue, o_orderdate, o_shippriority from customer, orders, lineitem where c_mktsegment='BUILDING' and c_custkey=o_custkey and l_orderkey=o_orderkey and o_orderdate < date '1995-03-15' and l_shipdate > date '1995-03-15' group by 1,3,4 order by revenue desc, o_orderdate limit 10;
\echo q4
select o_orderpriority, count(*) from orders where o_orderdate >= date '1993-07-01' and o_orderdate < date '1993-10-01' and exists (select * from lineitem where l_orderkey=o_orderkey and l_commitdate < l_receiptdate) group by 1 order by 1;
\echo q6
select sum(l_extendedprice*l_discount) from lineitem where l_shipdate >= date '1994-01-01' and l_shipdate < date '1995-01-01' and l_discount between 0.05 and 0.07 and l_quantity < 24;
\echo q12
select l_shipmode, sum(case when o_orderpriority in ('1-PRIO','2-PRIO') then 1 else 0 end), count(*) from orders, lineitem where o_orderkey=l_orderkey and l_shipmode in ('MAIL','SHIP') and l_commitdate<l_receiptdate group by 1 order by 1;
\echo q18
select c_name, o_orderkey, sum(l_quantity) from customer, orders, lineitem where o_orderkey in (select l_orderkey from lineitem group by 1 having sum(l_quantity)>150) and c_custkey=o_custkey and o_orderkey=l_orderkey group by 1,2 order by 3 desc,2 limit 5;
\echo count
select count(*) from lineitem;
\echo sort
select l_comment from lineitem order by l_comment desc offset 59990;
\echo window
select max(r) from (select row_number() over (partition by l_partkey order by l_shipdate) r from lineitem) x;
\echo distinct
select count(distinct l_partkey) from lineitem;
\echo like
select count(*) from lineitem where l_comment like '%99%';
\echo bulkins
begin; create table bk as select * from lineitem; update bk set l_quantity=l_quantity+1 where l_linenumber=2; delete from bk where l_linenumber=3; rollback;
