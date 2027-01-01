# The module _sha3: the Keccak functions of FIPS 202.

from _hashes import Hash as _Hash, _bytes

implementation = 'Loup'
_M = (1 << 64) - 1


def _constants():
    rounds, r = [], 1
    for _ in range(24):
        c = 0
        for j in range(7):
            if r & 1:
                c ^= 1 << (1 << j) - 1
            r = (r << 1 ^ (r >> 7) * 0x171) & 0xff
        rounds.append(c)
    turns, x, y = [], 1, 0
    for t in range(24):
        turns.append((x, y, (t + 1) * (t + 2) // 2 % 64))
        x, y = y, (2 * x + 3 * y) % 5
    return rounds, turns


_rounds, _turns = _constants()


def _permute(a):
    for c in _rounds:
        d = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20] for x in range(5)]
        for x in range(5):
            v = d[x - 1] ^ ((d[(x + 1) % 5] << 1 | d[(x + 1) % 5] >> 63) & _M)
            for y in (0, 5, 10, 15, 20):
                a[x + y] ^= v
        last = a[1]
        for x, y, n in _turns:
            k = y + 5 * ((2 * x + 3 * y) % 5)
            last, a[k] = a[k], (last << n | last >> 64 - n) & _M
        for y in (0, 5, 10, 15, 20):
            p, q, r, s, t = a[y:y + 5]
            a[y] = p ^ ~q & _M & r
            a[y + 1] = q ^ ~r & _M & s
            a[y + 2] = r ^ ~s & _M & t
            a[y + 3] = s ^ ~t & _M & p
            a[y + 4] = t ^ ~p & _M & q
        a[0] ^= c


def _sponge(data, rate, suffix, size):
    data = bytearray(data)
    data.append(suffix)
    data += bytes(-len(data) % rate)
    data[-1] |= 0x80
    a = [0] * 25
    for at in range(0, len(data), rate):
        for i in range(rate // 8):
            a[i] ^= int.from_bytes(data[at + 8 * i:at + 8 * i + 8], 'little')
        _permute(a)
    out = b''
    while True:
        out += b''.join(v.to_bytes(8, 'little') for v in a[:rate // 8])
        if len(out) >= size:
            return out[:size]
        _permute(a)


def _make(name, size, rate, suffix):
    d = {'__module__': '_sha3', '__slots__': (), 'name': name, 'digest_size': size, 'block_size': rate,
         '_capacity_bits': 1600 - rate * 8, '_rate_bits': rate * 8, '_suffix': bytes((suffix,)),
         '__new__': lambda cls, data=b'', /, *, usedforsecurity=True: object.__new__(cls),
         '__init__': lambda self, data=b'', /, *, usedforsecurity=True: _Hash.__init__(self, _bytes(data))}
    if size:
        d['_sum'] = lambda self, data: _sponge(data, rate, suffix, size)
    else:
        def digest(self, length, /):
            """Return the digest value as a bytes object."""
            return _sponge(self._data, rate, suffix, length)

        def hexdigest(self, length, /):
            """Return the digest value as a string of hexadecimal digits."""
            return digest(self, length).hex()
        d['digest'], d['hexdigest'] = digest, hexdigest
    return type(name, (_Hash,), d)


sha3_224 = _make('sha3_224', 28, 144, 6)
sha3_256 = _make('sha3_256', 32, 136, 6)
sha3_384 = _make('sha3_384', 48, 104, 6)
sha3_512 = _make('sha3_512', 64, 72, 6)
shake_128 = _make('shake_128', 0, 168, 0x1f)
shake_256 = _make('shake_256', 0, 136, 0x1f)
