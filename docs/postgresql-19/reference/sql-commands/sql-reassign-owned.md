<a id="sql-reassign-owned"></a>

# REASSIGN OWNED

REASSIGN OWNED — change the ownership of database objects owned by a database role

## Synopsis

    REASSIGN OWNED BY { old_role | CURRENT_ROLE | CURRENT_USER | SESSION_USER } [, ...]
                   TO { new_role | CURRENT_ROLE | CURRENT_USER | SESSION_USER }

## Description

`REASSIGN OWNED` instructs the system to change the ownership of database objects owned by any of the *old_roles* to *new_role*.

## Parameters

- ***old_role***

  The name of a role. The ownership of all the objects within the current database, and of all shared objects (databases, tablespaces), owned by this role will be reassigned to *new_role*. Subscriptions, although stored in a shared catalog, belong to a specific database and are reassigned only when `REASSIGN OWNED` is executed in that database.

- ***new_role***

  The name of the role that will be made the new owner of the affected objects.

## Notes

`REASSIGN OWNED` is often used to prepare for the removal of one or more roles. Because `REASSIGN OWNED` does not affect objects within other databases, it is usually necessary to execute this command in each database that contains objects owned by a role that is to be removed.

You must have every privilege that an individual `ALTER ... OWNER TO` would require you to have. Unlike `ALTER TABLE ... OWNER TO`, `ALTER TYPE ... OWNER TO`, and other relation and type ownership changes, this does not require the target role to have `CREATE` privilege on the containing schema.

The [`DROP OWNED`](sql-drop-owned.md) command is an alternative that simply drops all the database objects owned by one or more roles.

The `REASSIGN OWNED` command does not affect any privileges granted to the *old_roles* on objects that are not owned by them. Likewise, it does not affect default privileges created with `ALTER DEFAULT PRIVILEGES`. Use `DROP OWNED` to revoke such privileges.

See [Dropping Roles](../../admin/user-manag/role-removal.md) for more discussion.

## Compatibility

The `REASSIGN OWNED` command is a PostgreSQL extension.

## See Also

DROP OWNED

DROP ROLE

ALTER DATABASE
