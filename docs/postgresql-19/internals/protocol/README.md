<a id="protocol"></a>

# Frontend/Backend Protocol

PostgreSQL uses a message-based protocol for communication between frontends and backends (clients and servers). The protocol is supported over TCP/IP and also over Unix-domain sockets. Port number 5432 has been registered with IANA as the customary TCP port number for servers supporting this protocol, but in practice any non-privileged port number can be used.

This document describes version 3.2 of the protocol, introduced in PostgreSQL version 18. The server and the libpq client library are backwards compatible with protocol version 3.0, implemented in PostgreSQL 7.4 and later.

In order to serve multiple clients efficiently, the server launches a new “backend” process for each client. In the current implementation, a new child process is created immediately after an incoming connection is detected. This is transparent to the protocol, however. For purposes of the protocol, the terms “backend” and “server” are interchangeable; likewise “frontend” and “client” are interchangeable.


## Contents

- [Overview](protocol-overview.md)
- [Message Flow](protocol-flow.md)
- [SASL Authentication](sasl-authentication.md)
- [Streaming Replication Protocol](protocol-replication.md)
- [Logical Streaming Replication Protocol](protocol-logical-replication.md)
- [Message Data Types](protocol-message-types.md)
- [Message Formats](protocol-message-formats.md)
- [Error and Notice Message Fields](protocol-error-fields.md)
- [Logical Replication Message Formats](protocol-logicalrep-message-formats.md)
- [Summary of Changes since Protocol 2.0](protocol-changes.md)
