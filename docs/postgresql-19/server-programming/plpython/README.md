<a id="plpython"></a>

# PL/Python — Python Procedural Language

The PL/Python procedural language allows PostgreSQL functions and procedures to be written in the [Python language](https://www.python.org).

To install PL/Python in a particular database, use `CREATE EXTENSION plpython3u`.

> [!TIP]
> If a language is installed into `template1`, all subsequently created databases will have the language installed automatically.

PL/Python is only available as an “untrusted” language, meaning it does not offer any way of restricting what users can do in it and is therefore named `plpython3u`. A trusted variant `plpython` might become available in the future if a secure execution mechanism is developed in Python. The writer of a function in untrusted PL/Python must take care that the function cannot be used to do anything unwanted, since it will be able to do anything that could be done by a user logged in as the database administrator. Only superusers can create functions in untrusted languages such as `plpython3u`.

> [!NOTE]
> Users of source packages must specially enable the build of PL/Python during the installation process. (Refer to the installation instructions for more information.) Users of binary packages might find PL/Python in a separate subpackage.


## Contents

- [PL/Python Functions](plpython-funcs.md)
- [Data Values](plpython-data.md)
- [Sharing Data](plpython-sharing.md)
- [Anonymous Code Blocks](plpython-do.md)
- [Trigger Functions](plpython-trigger.md)
- [Event Trigger Functions](plpython-event-trigger.md)
- [Database Access](plpython-database.md)
- [Explicit Subtransactions](plpython-subtransaction.md)
- [Transaction Management](plpython-transactions.md)
- [Utility Functions](plpython-util.md)
- [Python 2 vs. Python 3](plpython-python23.md)
- [Environment Variables](plpython-envar.md)
