<a id="contrib"></a>

# Additional Supplied Modules and Extensions

This appendix and the next one contain information on the optional components found in the `contrib` directory of the PostgreSQL distribution. These include porting tools, analysis utilities, and plug-in features that are not part of the core PostgreSQL system. They are separate mainly because they address a limited audience or are too experimental to be part of the main source tree. This does not preclude their usefulness.

This appendix covers extensions and other server plug-in module libraries found in `contrib`. [Additional Supplied Programs](../contrib-prog/README.md) covers utility programs.

When building from the source distribution, these optional components are not built automatically, unless you build the "world" target (see [Build](../../admin/installation/install-make.md#build)). You can build and install all of them by running:

    make
    make install

in the `contrib` directory of a configured source tree; or to build and install just one selected module, do the same in that module's subdirectory. Many of the modules have regression tests, which can be executed by running:

    make check

before installation or

    make installcheck

once you have a PostgreSQL server running.

If you are using a pre-packaged version of PostgreSQL, these components are typically made available as a separate subpackage, such as `postgresql-contrib`.

Many components supply new user-defined functions, operators, or types, packaged as *extensions*. To make use of one of these extensions, after you have installed the code you need to register the new SQL objects in the database system. This is done by executing a [CREATE EXTENSION](../../reference/sql-commands/sql-createextension.md) command. In a fresh database, you can simply do

    CREATE EXTENSION extension_name;

This command registers the new SQL objects in the current database only, so you need to run it in every database in which you want the extension's facilities to be available. Alternatively, run it in database `template1` so that the extension will be copied into subsequently-created databases by default.

For all extensions, the `CREATE EXTENSION` command must be run by a database superuser, unless the extension is considered “trusted”. Trusted extensions can be run by any user who has `CREATE` privilege on the current database. Extensions that are trusted are identified as such in the sections that follow. Generally, trusted extensions are ones that cannot provide access to outside-the-database functionality.

<a id="contrib-trusted-extensions"></a> The following extensions are trusted in a default installation: [btree_gin](btree-gin.md), [btree_gist](btree-gist.md), [citext](citext.md), [cube](cube.md), [dict_int](dict-int.md), [fuzzystrmatch](fuzzystrmatch.md), [hstore](hstore.md), [intarray](intarray.md), [isn](isn.md), [lo](lo.md), [ltree](ltree.md), [pgcrypto](pgcrypto.md), [pg_trgm](pgtrgm.md), [seg](seg.md), [tablefunc](tablefunc.md), [tcn](tcn.md), [tsm_system_rows](tsm-system-rows.md), [tsm_system_time](tsm-system-time.md), [unaccent](unaccent.md), [uuid-ossp](uuid-ossp.md)

Many extensions allow you to install their objects in a schema of your choice. To do that, add `SCHEMA schema_name` to the `CREATE EXTENSION` command. By default, the objects will be placed in your current creation target schema, which in turn defaults to `public`.

Note, however, that some of these components are not “extensions” in this sense, but are loaded into the server in some other way, for instance by way of [shared_preload_libraries](../../admin/runtime-config/runtime-config-client.md#guc-shared-preload-libraries). See the documentation of each component for details.


## Contents

- [amcheck](amcheck.md)
- [auth_delay](auth-delay.md)
- [auto_explain](auto-explain.md)
- [basebackup_to_shell](basebackup-to-shell.md)
- [basic_archive](basic-archive.md)
- [bloom](bloom.md)
- [btree_gin](btree-gin.md)
- [btree_gist](btree-gist.md)
- [citext](citext.md)
- [cube](cube.md)
- [dblink](dblink.md)
- [dict_int](dict-int.md)
- [dict_xsyn](dict-xsyn.md)
- [earthdistance](earthdistance.md)
- [file_fdw](file-fdw.md)
- [fuzzystrmatch](fuzzystrmatch.md)
- [hstore](hstore.md)
- [intagg](intagg.md)
- [intarray](intarray.md)
- [isn](isn.md)
- [lo](lo.md)
- [ltree](ltree.md)
- [pageinspect](pageinspect.md)
- [passwordcheck](passwordcheck.md)
- [pg_buffercache](pgbuffercache.md)
- [pgcrypto](pgcrypto.md)
- [pg_freespacemap](pgfreespacemap.md)
- [pg_logicalinspect](pglogicalinspect.md)
- [pg_overexplain](pgoverexplain.md)
- [pg_plan_advice](pgplanadvice.md)
- [pg_prewarm](pgprewarm.md)
- [pgrowlocks](pgrowlocks.md)
- [pg_stash_advice](pgstashadvice.md)
- [pg_stat_statements](pgstatstatements.md)
- [pgstattuple](pgstattuple.md)
- [pg_surgery](pgsurgery.md)
- [pg_trgm](pgtrgm.md)
- [pg_visibility](pgvisibility.md)
- [pg_walinspect](pgwalinspect.md)
- [postgres_fdw](postgres-fdw.md)
- [seg](seg.md)
- [sepgsql](sepgsql.md)
- [spi](contrib-spi.md)
- [sslinfo](sslinfo.md)
- [tablefunc](tablefunc.md)
- [tcn](tcn.md)
- [test_decoding](test-decoding.md)
- [tsm_system_rows](tsm-system-rows.md)
- [tsm_system_time](tsm-system-time.md)
- [unaccent](unaccent.md)
- [uuid-ossp](uuid-ossp.md)
- [xml2](xml2.md)
