# Kerberos and GSSAPI

Roadmap item E01.13. There is no C library: `source/port/krb5/` holds what PostgreSQL needs of Kerberos 5 and of the
GSSAPI mechanism, after the RFCs and MIT Kerberos 1.20.1 (notice in `source/port/krb5/LICENSE.md`).

| Module | Contents |
| --- | --- |
| `krb5_aes`, `krb5_crypto` | AES with ciphertext stealing; the encryption types aes128/256-cts-hmac-sha1-96 and aes128/256-cts-hmac-sha256-128/sha384-192 |
| `krb5_messages` | the DER messages (tickets, AP, TGS, CRED, ERROR) and the error texts |
| `krb5_files` | krb5.conf, keytabs, credentials caches (`FILE:`, `DIR:`, `MEMORY:` of a session) |
| `krb5_kdc` | tickets from a KDC over TCP, other realms, forwarded tickets |
| `gssapi` | `GssContext`: both ends of the exchange, messages with confidentiality |

- Server: `backend/libpq/be_secure_gssapi.loup` (encryption and credentials of a connection), `auth.loup` (the method
  "gss"), `hba.loup` (hostgssenc, hostnogssenc, krb_realm, include_realm, map).
- Client: `interfaces/libpq/fe_gssapi.loup`, and the states of `fe_connect.loup`.
- Sessions share one process, so the credentials that a client delegates are not put into the environment of the
  process, as upstream does. They belong to the session (`port/session_env.loup`), which sees them as
  `KRB5CCNAME=MEMORY:`; dblink and postgres_fdw in that session use them.
- A build like ours is one `--with-gssapi`: libpq's default `gssencmode` is `prefer`. Without a credentials cache
  nothing is sent.

Not there: SPNEGO, RC4 and DES, IAKERB, client keytabs, caches in the kernel's keyring (`KEYRING:`, `KCM:`), and our own
check of the realms a ticket came through: one that no KDC has checked is refused.

Tests: `tests/unit/krb5/`; upstream's `src/test/kerberos` and `src/interfaces/libpq/t/005_negotiate_encryption.pl`. These
two need MIT's programs (packages krb5-kdc, krb5-admin-server, krb5-user) and `with_gssapi=yes
with_krb_srvnam=postgres PG_TEST_EXTRA="kerberos libpq_encryption"`.
