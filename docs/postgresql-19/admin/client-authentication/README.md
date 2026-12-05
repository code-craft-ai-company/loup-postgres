<a id="client-authentication"></a>

# Client Authentication

When a client application connects to the database server, it specifies which PostgreSQL database user name it wants to connect as, much the same way one logs into a Unix computer as a particular user. Within the SQL environment the active database user name determines access privileges to database objects — see [Database Roles](../user-manag/README.md) for more information. Therefore, it is essential to restrict which database users can connect.

> [!NOTE]
> As explained in [Database Roles](../user-manag/README.md), PostgreSQL actually does privilege management in terms of “roles”. In this chapter, we consistently use *database user* to mean “role with the `LOGIN` privilege”.

*Authentication* is the process by which the database server establishes the identity of the client, and by extension determines whether the client application (or the user who runs the client application) is permitted to connect with the database user name that was requested.

PostgreSQL offers a number of different client authentication methods. The method used to authenticate a particular client connection can be selected on the basis of (client) host address, database, and user.

PostgreSQL database user names are logically separate from user names of the operating system in which the server runs. If all the users of a particular server also have accounts on the server's machine, it makes sense to assign database user names that match their operating system user names. However, a server that accepts remote connections might have many database users who have no local operating system account, and in such cases there need be no connection between database user names and OS user names.


## Contents

- [The pg_hba.conf File](auth-pg-hba-conf.md)
- [User Name Maps](auth-username-maps.md)
- [Authentication Methods](auth-methods.md)
- [Trust Authentication](auth-trust.md)
- [Password Authentication](auth-password.md)
- [GSSAPI Authentication](gssapi-auth.md)
- [SSPI Authentication](sspi-auth.md)
- [Ident Authentication](auth-ident.md)
- [Peer Authentication](auth-peer.md)
- [LDAP Authentication](auth-ldap.md)
- [Certificate Authentication](auth-cert.md)
- [PAM Authentication](auth-pam.md)
- [BSD Authentication](auth-bsd.md)
- [OAuth Authorization/Authentication](auth-oauth.md)
- [Authentication Problems](client-authentication-problems.md)
