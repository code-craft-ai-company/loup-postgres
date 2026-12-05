<a id="oauth-validators"></a>

# OAuth Validator Modules

PostgreSQL provides infrastructure for creating custom modules to perform server-side validation of OAuth bearer tokens. Because OAuth implementations vary so wildly, and bearer token validation is heavily dependent on the issuing party, the server cannot check the token itself; validator modules provide the integration layer between the server and the OAuth provider in use.

OAuth validator modules must at least consist of an initialization function (see [Initialization Functions](oauth-validator-init.md)) and the required callback for performing validation (see [Validate Callback](oauth-validator-callbacks.md#oauth-validator-callback-validate)).

> [!WARNING]
> Since a misbehaving validator might let unauthorized users into the database, correct implementation is crucial for server safety. See [Safely Designing a Validator Module](oauth-validator-design.md) for design considerations.


## Contents

- [Safely Designing a Validator Module](oauth-validator-design.md)
- [Initialization Functions](oauth-validator-init.md)
- [OAuth Validator Callbacks](oauth-validator-callbacks.md)
- [Custom HBA Options](oauth-validator-hba.md)
