# The module _blake2: BLAKE2 as RFC 7693 describes it, with its parameter block.

from _hashes import Hash as _Hash, _bytes

BLAKE2B_MAX_DIGEST_SIZE = BLAKE2B_MAX_KEY_SIZE = 64
BLAKE2B_PERSON_SIZE = BLAKE2B_SALT_SIZE = 16
BLAKE2S_MAX_DIGEST_SIZE = BLAKE2S_MAX_KEY_SIZE = 32
BLAKE2S_PERSON_SIZE = BLAKE2S_SALT_SIZE = 8

_sigma = ((0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15), (14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3),
          (11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4), (7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8),
          (9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13), (2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9),
          (12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11), (13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10),
          (6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5), (10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0))
_mix = ((0, 4, 8, 12), (1, 5, 9, 13), (2, 6, 10, 14), (3, 7, 11, 15), (0, 5, 10, 15), (1, 6, 11, 12), (2, 7, 8, 13),
        (3, 4, 9, 14))
_iv_b = (0x6a09e667f3bcc908, 0xbb67ae8584caa73b, 0x3c6ef372fe94f82b, 0xa54ff53a5f1d36f1, 0x510e527fade682d1,
         0x9b05688c2b3e6c1f, 0x1f83d9abfb41bd6b, 0x5be0cd19137e2179)
_iv_s = (0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19)


def _sum(data, bits, parameters, last_node, size):
    wide = bits == 64
    block, word, rounds = (128, 8, 12) if wide else (64, 4, 10)
    r1, r2, r3, r4 = (32, 24, 16, 63) if wide else (16, 12, 8, 7)
    mask = (1 << bits) - 1
    iv = _iv_b if wide else _iv_s
    h = [v ^ int.from_bytes(parameters[i * word:i * word + word], 'little') for i, v in enumerate(iv)]
    at = 0
    while True:
        piece = data[at:at + block]
        at += block
        last = at >= len(data)
        m = [int.from_bytes(piece[i * word:i * word + word], 'little') for i in range(16)]
        v = h + list(iv)
        t = min(at, len(data))
        v[12] ^= t & mask
        v[13] ^= t >> bits
        if last:
            v[14] ^= mask
            if last_node:
                v[15] ^= mask
        for r in range(rounds):
            s = _sigma[r % 10]
            for i, (a, b, c, d) in enumerate(_mix):
                x = v[a] + v[b] + m[s[2 * i]] & mask
                w = v[d] ^ x
                w = w >> r1 | w << bits - r1 & mask
                y = v[c] + w & mask
                z = v[b] ^ y
                z = z >> r2 | z << bits - r2 & mask
                v[a] = x = x + z + m[s[2 * i + 1]] & mask
                w ^= x
                v[d] = w = w >> r3 | w << bits - r3 & mask
                v[c] = y = y + w & mask
                z ^= y
                v[b] = z >> r4 | z << bits - r4 & mask
        h = [a ^ b ^ c for a, b, c in zip(h, v, v[8:])]
        if last:
            return b''.join(x.to_bytes(word, 'little') for x in h)[:size]


def _make(name, bits, block, size, part):
    def init(self, data=b'', /, *, digest_size=size, key=b'', salt=b'', person=b'', fanout=1, depth=1, leaf_size=0,
             node_offset=0, node_depth=0, inner_size=0, last_node=False, usedforsecurity=True):
        key, salt, person = _bytes(key), _bytes(salt), _bytes(person)
        if not 1 <= digest_size <= size:
            raise ValueError('digest_size for %s must be between 1 and %d bytes, here it is %d'
                             % (name.capitalize(), size, digest_size))
        if len(salt) > part:
            raise ValueError('maximum salt length is %d bytes' % part)
        if len(person) > part:
            raise ValueError('maximum person length is %d bytes' % part)
        if not 0 <= fanout <= 255:
            raise ValueError('fanout must be between 0 and 255')
        if not 1 <= depth <= 255:
            raise ValueError('depth must be between 1 and 255')
        if node_offset < 0 or bits == 32 and node_offset >> 48:
            raise OverflowError('node_offset is too large')
        if not 0 <= node_depth <= 255:
            raise ValueError('node_depth must be between 0 and 255')
        if not 0 <= inner_size <= size:
            raise ValueError('inner_size must be between 0 and is %d' % size)
        if len(key) > size:
            raise ValueError('maximum key length is %d bytes' % size)
        p = bytes((digest_size, len(key), fanout, depth)) + leaf_size.to_bytes(4, 'little')
        if bits == 64:
            p += node_offset.to_bytes(8, 'little') + bytes((node_depth, inner_size)) + bytes(14)
        else:
            p += node_offset.to_bytes(6, 'little') + bytes((node_depth, inner_size))
        self._p = p + salt.ljust(part, b'\0') + person.ljust(part, b'\0')
        self._last = bool(last_node)
        self.digest_size = digest_size
        _Hash.__init__(self, key.ljust(block, b'\0') if key else b'')
        self.update(data)

    def copy(self):
        """Return a copy of the hash object."""
        new = _Hash.copy(self)
        new._p, new._last, new.digest_size = self._p, self._last, self.digest_size
        return new
    return type(name, (_Hash,), {
        '__module__': '_blake2', '__slots__': ('_p', '_last', 'digest_size'), 'name': name, 'block_size': block,
        'MAX_DIGEST_SIZE': size, 'MAX_KEY_SIZE': size, 'SALT_SIZE': part, 'PERSON_SIZE': part, '__init__': init,
        'copy': copy, '_sum': lambda self, data: _sum(data, bits, self._p, self._last, self.digest_size)})


blake2b = _make('blake2b', 64, 128, 64, 16)
blake2s = _make('blake2s', 32, 64, 32, 8)
