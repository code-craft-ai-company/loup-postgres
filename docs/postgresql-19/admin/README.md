<a id="admin"></a>

# Server Administration

This part covers topics that are of interest to a PostgreSQL administrator. This includes installation, configuration of the server, management of users and databases, and maintenance tasks. Anyone running PostgreSQL server, even for personal use, but especially in production, should be familiar with these topics.

The information attempts to be in the order in which a new user should read it. The chapters are self-contained and can be read individually as desired. The information is presented in a narrative form in topical units. Readers looking for a complete description of a command are encouraged to review the [Reference](../reference/README.md).

The first few chapters are written so they can be understood without prerequisite knowledge, so new users who need to set up their own server can begin their exploration. The rest of this part is about tuning and management; that material assumes that the reader is familiar with the general use of the PostgreSQL database system. Readers are encouraged review the [Tutorial](../tutorial/README.md) and [The SQL Language](../sql/README.md) parts for additional information.


## Contents

- [Installation from Binaries](install-binaries/README.md)
- [Installation from Source Code](installation/README.md)
- [Server Setup and Operation](runtime/README.md)
- [Server Configuration](runtime-config/README.md)
- [Client Authentication](client-authentication/README.md)
- [Database Roles](user-manag/README.md)
- [Managing Databases](managing-databases/README.md)
- [Localization](charset/README.md)
- [Routine Database Maintenance Tasks](maintenance/README.md)
- [Backup and Restore](backup/README.md)
- [High Availability, Load Balancing, and Replication](high-availability/README.md)
- [Monitoring Database Activity](monitoring/README.md)
- [Reliability and the Write-Ahead Log](wal/README.md)
- [Logical Replication](logical-replication/README.md)
- [Just-in-Time Compilation (JIT)](jit/README.md)
- [Regression Tests](regress/README.md)
