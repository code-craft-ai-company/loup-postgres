<a id="event-triggers"></a>

# Event Triggers

To supplement the trigger mechanism discussed in [Triggers](../triggers/README.md), PostgreSQL also provides event triggers. Unlike regular triggers, which are attached to a single table and capture only DML events, event triggers are global to a particular database and are capable of capturing DDL events.

Like regular triggers, event triggers can be written in any procedural language that includes event trigger support, or in C, but not in plain SQL.


## Contents

- [Overview of Event Trigger Behavior](event-trigger-definition.md)
- [Writing Event Trigger Functions in C](event-trigger-interface.md)
- [A Complete Event Trigger Example](event-trigger-example.md)
- [A Table Rewrite Event Trigger Example](event-trigger-table-rewrite-example.md)
- [A Database Login Event Trigger Example](event-trigger-database-login-example.md)
