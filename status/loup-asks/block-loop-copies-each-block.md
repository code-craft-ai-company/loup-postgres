# A block loop copies every block, one checked element at a time

Loup main 082df382cb (after 1.36.2, loup#4670), `loup build --runtime libos`, x86-64, 28 Dec 2026.

`for (b in data by N) { … } tail (r) { … }` fills a `buffer[T, N]` before each pass. Its design names reading in place
as a later step. Until then it is slower than the loop with an index that it replaces. A `list[int]` of 6,000 elements,
ns for the whole list:

| Body | index loop | block loop |
|---|---|---|
| xor of 8 elements, `by 8` | 4,297 | 7,487 |
| base64, `by 3` | 16,780 | 21,084 |
| 64 bytes as sixteen 32-bit words, `by 64` | 3,903 | 7,427 |
| the same, `by 4` | 3,903 | 8,808 |

**Asked:** where the body only reads `b[k]`, let that read the source at `at + k` and make no buffer. The loop's condition
already shows that `at + N` is inside the source, so a constant `k` needs no check at all, and the block loop would be the
fastest way to write such a loop. PostgreSQL's candidates are its hashes (MD5, SHA-1, SHA-2 without SHA instructions),
base64, hex and checksums.

**Until then:** we use block loops only where speed does not matter.

```loup
@mode(host.native)
from system.time import (monotonicNs);

func byIndex(d: list[int]): int {
    var s = 0;
    var i = 0;
    while (i + 8 <= d.length()) {
        s = s + (d[i] ^ d[i + 1] ^ d[i + 2] ^ d[i + 3] ^ d[i + 4] ^ d[i + 5] ^ d[i + 6] ^ d[i + 7]);
        i = i + 8;
    }
    return s;
}

func byBlock(d: list[int]): int {
    var s = 0;
    for (b in d by 8) { s = s + (b[0] ^ b[1] ^ b[2] ^ b[3] ^ b[4] ^ b[5] ^ b[6] ^ b[7]); } tail (_) { }
    return s;
}

func main(): void {
    var d: list[int] = [];
    for (var i = 0; i < 6000; i = i + 1) { d.push(i * 7919); }
    var s = 0;
    var t = monotonicNs();
    for (var i = 0; i < 3000; i = i + 1) { s = s + byIndex(d); }
    println("index " + ((monotonicNs() - t) / 3000).to_string());
    t = monotonicNs();
    for (var i = 0; i < 3000; i = i + 1) { s = s - byBlock(d); }
    println("block " + ((monotonicNs() - t) / 3000).to_string() + ", difference " + s.to_string());
}
```
