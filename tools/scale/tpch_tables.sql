create table if not exists lineitem(l_orderkey int, l_partkey int, l_suppkey int, l_linenumber int, l_quantity numeric(15,2), l_extendedprice numeric(15,2), l_discount numeric(15,2), l_tax numeric(15,2), l_returnflag char(1), l_linestatus char(1), l_shipdate date, l_commitdate date, l_receiptdate date, l_shipmode char(10), l_comment varchar(44));
create table if not exists orders(o_orderkey int primary key, o_custkey int, o_orderstatus char(1), o_totalprice numeric(15,2), o_orderdate date, o_orderpriority char(15), o_shippriority int);
create table if not exists customer(c_custkey int primary key, c_name varchar(25), c_nationkey int, c_acctbal numeric(15,2), c_mktsegment char(10));
truncate lineitem, orders, customer;
insert into customer select g, 'Customer#'||g, g%25, (g*37%10000)/10.0, (array['BUILDING','AUTOMOBILE','MACHINERY','HOUSEHOLD','FURNITURE'])[g%5+1] from generate_series(1,1500) g;
insert into orders select g, g*7%1500+1, (array['F','O','P'])[g%3+1], g*13%100000/7.0, date '1992-01-01'+(g*31%2400), (g%5+1)||'-PRIO', 0 from generate_series(1,15000) g;
insert into lineitem select g/4+1, g%2000+1, g%100+1, g%4+1, g%50+1, (g*97%90000)/3.0+900, (g%11)/100.0, (g%9)/100.0, (array['A','N','R'])[g%3+1], (array['F','O'])[g%2+1], date '1992-01-02'+(g*31%2500), date '1992-02-02'+(g*29%2500), date '1992-02-22'+(g*23%2500), (array['MAIL','SHIP','AIR','RAIL','TRUCK'])[g%5+1], 'comment '||g from generate_series(1,59999) g;
create index if not exists li_ok on lineitem(l_orderkey);
vacuum analyze lineitem; vacuum analyze orders; vacuum analyze customer;
