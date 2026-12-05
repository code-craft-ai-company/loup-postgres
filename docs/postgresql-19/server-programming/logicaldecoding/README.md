<a id="logicaldecoding"></a>

# Logical Decoding

PostgreSQL provides infrastructure to stream the modifications performed via SQL to external consumers. This functionality can be used for a variety of purposes, including replication solutions and auditing.

Changes are sent out in streams identified by logical replication slots.

The format in which those changes are streamed is determined by the output plugin used. An example plugin is provided in the PostgreSQL distribution. Additional plugins can be written to extend the choice of available formats without modifying any core code. Every output plugin has access to each individual new row produced by `INSERT` and the new row version created by `UPDATE`. Availability of old row versions for `UPDATE` and `DELETE` depends on the configured replica identity (see [REPLICA IDENTITY](../../reference/sql-commands/sql-altertable.md#sql-altertable-replica-identity)).

Changes can be consumed either using the streaming replication protocol (see [Streaming Replication Protocol](../../internals/protocol/protocol-replication.md) and [Streaming Replication Protocol Interface](logicaldecoding-walsender.md)), or by calling functions via SQL (see [Logical Decoding SQL Interface](logicaldecoding-sql.md)). It is also possible to write additional methods of consuming the output of a replication slot without modifying core code (see [Logical Decoding Output Writers](logicaldecoding-writer.md)).


## Contents

- [Logical Decoding Examples](logicaldecoding-example.md)
- [Logical Decoding Concepts](logicaldecoding-explanation.md)
- [Streaming Replication Protocol Interface](logicaldecoding-walsender.md)
- [Logical Decoding SQL Interface](logicaldecoding-sql.md)
- [System Catalogs Related to Logical Decoding](logicaldecoding-catalogs.md)
- [Logical Decoding Output Plugins](logicaldecoding-output-plugin.md)
- [Writing Logical Decoding Output Plugins](logicaldecoding-output-plugin-writing.md)
- [Logical Decoding Output Writers](logicaldecoding-writer.md)
- [Synchronous Replication Support for Logical Decoding](logicaldecoding-synchronous.md)
- [Streaming of Large Transactions for Logical Decoding](logicaldecoding-streaming.md)
- [Two-phase Commit Support for Logical Decoding](logicaldecoding-two-phase-commits.md)
