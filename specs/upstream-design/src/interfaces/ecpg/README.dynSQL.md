# src/interfaces/ecpg/README.dynSQL

> Upstream PostgreSQL 19.0 design document `src/interfaces/ecpg/README.dynSQL`, converted to markdown without rewording (code and diagrams in fenced blocks).

src/interfaces/ecpg/README.dynSQL

descriptor statements have the following shortcomings

- input descriptors (USING DESCRIPTOR &lt;name>) are not supported

```text
  Reason: to fully support dynamic SQL the frontend/backend communication
          should change to recognize input parameters.
          Since this is not likely to happen in the near future and you
          can cover the same functionality with the existing infrastructure
          (using s[n]printf), I'll leave the work to someone else.
```
