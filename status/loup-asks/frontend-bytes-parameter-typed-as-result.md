# In a large program the checker takes a `bytes` parameter for a `Result` (Loup 1.36.1)

`loup check source/backend/main/main.lphc` (the whole server) ends with E_ENUM_PAYLOAD_UNNARROWED in functions like

```loup
pub func macaddr8_trunc(addr: bytes): bytes {
    let out = [addr[0] as int, addr[1] as int, addr[2] as int, 0, 0, 0, 0, 0];
    return intsToBytes(out);
}
```

"payload access `addr.1` needs `addr` narrowed to one variant of `Result`". `addr` is a plain parameter of type
`bytes`, and the module alone checks without errors. Two runs over the same sources (commit 4bfcf68) differed: the
first named line 180 (`addr.3`) only, the second lines 160 and 173 (`addr.1`, `addr6.1`) only. So the
type of an expression depends on something that changes from run to run. No small repro: it needs the whole module
graph.

Workaround: read the parameter into a list first (`let b = bytesToInts(addr);`).
