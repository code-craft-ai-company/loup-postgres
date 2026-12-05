<a id="monitoring"></a>

# Monitoring Database Activity

A database administrator frequently wonders, “What is the system doing right now?” This chapter discusses how to find that out.

Several tools are available for monitoring database activity and analyzing performance. Most of this chapter is devoted to describing PostgreSQL's cumulative statistics system, but one should not neglect regular Unix monitoring programs such as `ps`, `top`, `iostat`, and `vmstat`. Also, once one has identified a poorly-performing query, further investigation might be needed using PostgreSQL's [`EXPLAIN`](../../reference/sql-commands/sql-explain.md) command. [Using EXPLAIN](../../sql/performance-tips/using-explain.md) discusses `EXPLAIN` and other methods for understanding the behavior of an individual query.


## Contents

- [Standard Unix Tools](monitoring-ps.md)
- [The Cumulative Statistics System](monitoring-stats.md)
- [Viewing Locks](monitoring-locks.md)
- [Progress Reporting](progress-reporting.md)
- [Dynamic Tracing](dynamic-trace.md)
- [Monitoring Disk Usage](diskusage.md)
