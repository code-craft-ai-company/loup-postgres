<a id="libpq"></a>

# libpq — C Library

libpq is the C application programmer's interface to PostgreSQL. libpq is a set of library functions that allow client programs to pass queries to the PostgreSQL backend server and to receive the results of these queries.

libpq is also the underlying engine for several other PostgreSQL application interfaces, including those written for C++, Perl, Python, Tcl and ECPG. So some aspects of libpq's behavior will be important to you if you use one of those packages. In particular, [Environment Variables](libpq-envars.md), [The Password File](libpq-pgpass.md) and [SSL Support](libpq-ssl.md) describe behavior that is visible to the user of any application that uses libpq.

Some short programs are included at the end of this chapter ([Example Programs](libpq-example.md)) to show how to write programs that use libpq. There are also several complete examples of libpq applications in the directory `src/test/examples` in the source code distribution.

Client programs that use libpq must include the header file `libpq-fe.h` and must link with the libpq library.


## Contents

- [Database Connection Control Functions](libpq-connect.md)
- [Connection Status Functions](libpq-status.md)
- [Command Execution Functions](libpq-exec.md)
- [Asynchronous Command Processing](libpq-async.md)
- [Pipeline Mode](libpq-pipeline-mode.md)
- [Retrieving Query Results in Chunks](libpq-single-row-mode.md)
- [Canceling Queries in Progress](libpq-cancel.md)
- [The Fast-Path Interface](libpq-fastpath.md)
- [Asynchronous Notification](libpq-notify.md)
- [Functions Associated with the COPY Command](libpq-copy.md)
- [Control Functions](libpq-control.md)
- [Miscellaneous Functions](libpq-misc.md)
- [Notice Processing](libpq-notice-processing.md)
- [Event System](libpq-events.md)
- [Environment Variables](libpq-envars.md)
- [The Password File](libpq-pgpass.md)
- [The Connection Service File](libpq-pgservice.md)
- [LDAP Lookup of Connection Parameters](libpq-ldap.md)
- [SSL Support](libpq-ssl.md)
- [OAuth Support](libpq-oauth.md)
- [Behavior in Threaded Programs](libpq-threading.md)
- [Building libpq Programs](libpq-build.md)
- [Example Programs](libpq-example.md)
