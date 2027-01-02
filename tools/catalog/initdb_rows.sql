-- The rows initdb leaves in the system catalogs, as names rather than OIDs. Run it in template1 of a fresh
-- PostgreSQL 19.0 cluster and of a fresh server (psql -XAtq -f) and diff the outputs. Expected differences: the
-- names of the toast tables of information_schema, when one side has the ICU collations and the other has not.
select 'pg_class', relname, relnamespace::regnamespace, relkind, relacl, relhasindex, relisshared, relnatts, relchecks, relhasrules, relhastriggers, relispopulated, relreplident, reloptions from pg_class where oid<16384 order by 2,3;
select 'pg_constraint', conname, connamespace::regnamespace, contype, conrelid::regclass, conkey, convalidated, connoinherit, conperiod, pg_get_constraintdef(oid) from pg_constraint where oid<16384 order by 2,5;
select 'pg_proc', oid::regprocedure, procost, prorows, provolatile, proacl, proisstrict, proparallel, md5(prosrc), probin, prosqlbody is null, proconfig, proargnames, proargmodes, proallargtypes from pg_proc where oid<16384 order by 2;
select 'pg_type', typname, typnamespace::regnamespace, typlen, typbyval, typtype, typcategory, typispreferred, typdelim, typelem::regtype, typarray::regtype, typinput, typoutput, typalign, typstorage, typnotnull, typbasetype::regtype, typtypmod, typdefault, typacl from pg_type where oid<16384 order by 2,3;
select 'pg_attribute', attrelid::regclass, attnum, attname, atttypid::regtype, attlen, atttypmod, attnotnull, atthasdef, attacl, attstattarget, attcollation::regcollation, attstorage from pg_attribute where attrelid<16384 order by 2,3;
select 'pg_depend', pg_describe_object(classid,objid,objsubid), pg_describe_object(refclassid,refobjid,refobjsubid), deptype from pg_depend where objid<16384 order by 2,3,4;
select 'pg_index', indexrelid::regclass, indrelid::regclass, indisunique, indisprimary, indisexclusion, indimmediate, indkey, indcollation, indoption from pg_index where indexrelid<16384 order by 2;
select 'pg_rewrite', ev_class::regclass, rulename, ev_type, is_instead, md5(pg_get_ruledef(oid)) from pg_rewrite where oid<16384 order by 2;
select 'pg_descr', classoid::regclass, pg_describe_object(classoid,objoid,objsubid), description from pg_description where classoid<>3456 order by 2,3;
select 'pg_shdescr', classoid::regclass, pg_describe_object(classoid,objoid,0), description from pg_shdescription where objoid<16384 order by 2,3;
select 'pg_ext', extname, extnamespace::regnamespace, extrelocatable, extversion from pg_extension order by 2;
select 'pg_lang', lanname, lanispl, lanpltrusted, lanplcallfoid::regproc, lanacl from pg_language order by 2;
select 'pg_ts', c.cfgname, m.maptokentype, m.mapseqno, m.mapdict::regdictionary from pg_ts_config_map m join pg_ts_config c on c.oid=mapcfg order by 2,3,4;
select 'pg_dict', dictname, tmplname, dictinitoption from pg_ts_dict d join pg_ts_template t on t.oid = dicttemplate order by 2;
select 'pg_am', amname, amhandler, amtype from pg_am order by 2;
select 'pg_opclass', opcname, opcmethod, opcfamily, opcintype::regtype, opcdefault, opckeytype from pg_opclass order by 2,3,5;
select 'pg_amop', amopfamily, amoplefttype, amoprighttype, amopstrategy, amoppurpose, amopopr from pg_amop order by 2,3,4,5;
select 'pg_amproc', amprocfamily, amproclefttype, amprocrighttype, amprocnum, amproc from pg_amproc order by 2,3,4,5;
select 'pg_cast', castsource::regtype, casttarget::regtype, castfunc::regproc, castcontext, castmethod from pg_cast order by 2,3;
select 'pg_operator', oid::regoperator, oprcode, oprrest, oprjoin, oprcom::regoperator, oprnegate::regoperator, oprcanmerge, oprcanhash from pg_operator order by oid;
select 'pg_aggregate', aggfnoid::regprocedure, aggkind, aggnumdirectargs, aggtransfn, aggfinalfn, aggcombinefn, aggsortop, aggtranstype::regtype, aggtransspace, agginitval from pg_aggregate order by 2;
select 'pg_conv', conname, conforencoding, contoencoding, conproc, condefault from pg_conversion order by 2;
select 'pg_range', rngtypid::regtype, rngsubtype::regtype, rngmultitypid::regtype, rngcollation, rngsubopc, rngcanonical, rngsubdiff from pg_range order by 1,2;
select 'pg_coll', collname, collprovider, collisdeterministic, collencoding, collcollate, collctype, colllocale, collversion from pg_collation where collprovider<>'i' order by 2,5;
select 'pg_stat', starelid::regclass, staattnum, stanullfrac, stawidth, stadistinct from pg_statistic where starelid<16384 order by 2,3;
