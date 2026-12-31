#!/usr/bin/env python3
"""Fuzz the wire protocol: the same mutated startup packets and message streams go to the reference server and ours, and
every reply byte is compared (roadmap E17.8).

    python3 tools/fuzz/proto_fuzz.py REFHOST REFPORT OURHOST OURPORT [--kind start|msg] [--runs N] [--seed N] [--out F]
                                [--no-copy]

A host that starts with / is a Unix socket directory. Each run is one connection; its bytes depend on the seed and the
run's number only (`--only RUN` repeats one and prints both replies). Left out of the comparison: the cancel key, and
the process id in it. The client closes its sending side after the last byte, so no run can wait for more input.
"""
import argparse
import random
import socket
import struct
import sys

V3 = 196608
QUERIES = ["select 1", "", ";", "select 1; select 2", "select 1/0", "selec", "begin", "commit", "rollback",
           "select $1::int", "select $1", "values (1), (2), (3)", "copy (select 1) to stdout", "copy pf_t from stdin",
           "copy pf_t from stdin (format binary)", "savepoint s", "declare c cursor for select 1",
           "fetch c", "set application_name = 'x'", "show application_name", "select 'a'::text, null, 2.5",
           "select generate_series(1, 5)", "insert into pf_t values (1) returning a", "create temp table pf_t(a int)",
           "prepare s1 as select 1", "execute s1", "deallocate all", "discard all", "listen x", "notify x, 'y'",
           "\xe9", "select '\x80'", "do $$ begin raise notice 'n'; end $$", "explain (costs off) select 1"]
NAMES = ["", "s1", "p1", "c", "x" * 70, "\xff"]
OIDS = [0, 23, 25, 16, 705, 1700, 99999999, 2 ** 32 - 1, 2249, 1007]
VALUES = [None, b"", b"1", b"abc", b"\0\0\0\1", b"\0" * 8, b"\xff\xff", b"12345678901", b"t", b"\0"]


def cstr(s):
    return s.encode("latin1") + b"\0"


def msg(kind, body, length=None):
    return kind + struct.pack("!I", (len(body) + 4 if length is None else length) & 0xffffffff) + body


class Gen:
    def __init__(self, r, copy=True):
        self.r = r
        self.queries = [q for q in QUERIES if copy or not q.startswith("copy")]

    def pick(self, xs):
        return self.r.choice(xs)

    def count(self, n):
        """A 16-bit count: mostly the true one."""
        return struct.pack("!H", n if self.r.random() < 0.93 else self.pick([0, 1, n + 1, 65535, 32768, 300]))

    def formats(self, n):
        k = self.pick([0, 0, 1, n, n + 1])
        return self.count(k) + b"".join(struct.pack("!h", self.pick([0, 0, 0, 1, 1, 2, -1])) for _ in range(k))

    def value(self):
        v = self.pick(VALUES)
        if v is None:
            return struct.pack("!i", -1)
        n = len(v) if self.r.random() < 0.95 else self.pick([-2, len(v) + 1, 2 ** 31 - 1, 0])
        return struct.pack("!i", n) + v

    def message(self):
        r = self.r
        k = self.pick("QQQPPPBBBDDEEECSSSHFdcfXp~\0")
        if k == "Q":
            b = cstr(self.pick(self.queries))
        elif k == "P":
            n = self.pick([0, 0, 1, 2])
            b = (cstr(self.pick(NAMES[:4])) + cstr(self.pick(self.queries)) + self.count(n)
                 + b"".join(struct.pack("!I", self.pick(OIDS)) for _ in range(n)))
        elif k == "B":
            n = self.pick([0, 0, 1, 1, 2])
            b = (cstr(self.pick(NAMES[:4])) + cstr(self.pick(NAMES[:4])) + self.formats(n) + self.count(n)
                 + b"".join(self.value() for _ in range(n)) + self.formats(1))
        elif k in "DC":
            b = self.pick([b"S", b"P", b"S", b"P", b"x", b""]) + cstr(self.pick(NAMES))
        elif k == "E":
            b = cstr(self.pick(NAMES)) + struct.pack("!i", self.pick([0, 0, 1, 2, -1, 2 ** 31 - 1]))
        elif k == "F":
            n = self.pick([0, 1, 2])
            b = (struct.pack("!I", self.pick([0, 177, 313, 99999999, 2100, 1397])) + self.formats(n) + self.count(n)
                 + b"".join(self.value() for _ in range(n)) + struct.pack("!h", self.pick([0, 1, 2])))
        elif k == "d":
            b = self.pick([b"1\n", b"x\n", b"\\.\n", b"", b"1\n2\n", b"PGCOPY\n\xff\r\n\0" + b"\0" * 8 + b"\xff\xff"])
        elif k == "f":
            b = cstr(self.pick(["stop", ""]))
        elif k == "p":
            b = cstr("secret")
        else:
            b = b""
        if r.random() < 0.10:
            b = self.damage(b)
        length = None
        if r.random() < 0.02:
            length = self.pick([0, 3, 4, len(b) + 3, len(b) + 5, 2 ** 31 - 1, 2 ** 32 - 1, 2 ** 30 + 4])
        return msg(k.encode("latin1"), b, length)

    def damage(self, b):
        r = self.r
        k = r.randrange(5)
        if k == 0 and b:
            return b[:r.randrange(len(b))]
        if k == 1:
            return b + self.pick([b"\0", b"x", b"\0\0\0\0", b"y\0"])
        if k == 2 and b:
            i = r.randrange(len(b))
            return b[:i] + bytes([r.randrange(256)]) + b[i + 1:]
        if k == 3 and b:
            i = r.randrange(len(b))
            return b[:i] + b[i + 1:]
        return b.replace(b"\0", b"")

    def startup(self, plain=True):
        opts = [("user", "postgres"), ("database", "postgres")]
        if plain:
            body = struct.pack("!I", V3) + b"".join(cstr(k) + cstr(v) for k, v in opts) + b"\0"
            return struct.pack("!I", len(body) + 4) + body
        extra = [("application_name", "a\xe9b"), ("client_encoding", "LATIN1"), ("client_encoding", "nope"),
                 ("options", "-c geqo=off"), ("options", "-c nope=1"), ("options", "-z"), ("options", "--work-mem=1MB x"),
                 ("options", "-c search_path=a\\ b"), ("datestyle", "German"), ("DateStyle", "nope"), ("work_mem", "-1"),
                 ("_pq_.x", "1"), ("_pq_.y", ""), ("replication", "false"), ("replication", "maybe"),
                 ("replication", "database"), ("user", ""), ("user", "nobody_here"), ("database", ""),
                 ("database", "nodb"), ("database", "x" * 80), ("nope", "1"), ("a.b", "1"), ("port", "1"), ("", "x"),
                 ("server_version", "1"), ("is_superuser", "off"), ("timezone", "Mars/X"), ("options", "")]
        if self.r.random() < 0.15:
            opts = opts[self.r.randrange(3):]
        for _ in range(self.pick([0, 1, 1, 2, 3])):
            opts.insert(self.r.randrange(len(opts) + 1), self.pick(extra))
        version = self.pick([V3] * 6 + [V3 + 1, V3 + 2, V3 + 9999, V3 + 0xffff, 2 << 16, 4 << 16, 0, 1, 80877102, 80877103,
                                        80877104, 80877105])
        body = struct.pack("!I", version) + b"".join(cstr(k) + cstr(v) for k, v in opts) + b"\0"
        if self.r.random() < 0.2:
            body = self.damage(body)
        n = len(body) + 4
        if self.r.random() < 0.08:
            n = self.pick([0, 3, 4, 7, 8, n - 1, n + 1, 10000, 10001, 10005, 2 ** 31, 2 ** 32 - 1])
        return struct.pack("!I", n) + body

    def stream(self, kind):
        r = self.r
        if kind == "start":
            out = b""
            while r.random() < 0.25:
                out += struct.pack("!II", 8, self.pick([80877103, 80877104]))
            return out + self.startup(False) + msg(b"Q", cstr("select 1")) + msg(b"X", b"")
        out = self.startup() + msg(b"Q", cstr("create temp table pf_t(a int)"))
        for _ in range(r.randint(1, 12)):
            out += self.message()
        return out + msg(b"S", b"") + msg(b"Q", cstr("select 'end'")) + msg(b"X", b"")


def talk(host, port, data):
    s = socket.socket(socket.AF_UNIX if host.startswith("/") else socket.AF_INET)
    s.settimeout(20)
    out = b""
    try:
        s.connect("%s/.s.PGSQL.%d" % (host, port) if host.startswith("/") else (host, port))
        try:
            s.sendall(data)
            s.shutdown(socket.SHUT_WR)
        except OSError:
            pass
        while True:
            b = s.recv(65536)
            if not b:
                break
            out += b
    except socket.timeout:
        out += b"<TIMEOUT>"
    except ConnectionError:
        # (closed with input unread: what was sent before arrives or not, by chance)
        out += b""
    finally:
        s.close()
    return out


def row_columns(b):
    """The columns of a RowDescription; the OIDs of user tables, which differ, are left out."""
    out = []
    i = 2
    while i < len(b):
        z = b.index(b"\0", i)
        f = struct.unpack("!IhIhih", b[z + 1:z + 19])
        out.append((b[i:z], "user table" if f[0] >= 16384 else f[0]) + f[1:])
        i = z + 19
    return out


def parse(b):
    """The replies as readable lines."""
    out = []
    i = 0
    while i < len(b):
        if b[i:i + 1] in b"NSG" and (i + 5 > len(b) or b[i + 1:i + 2] in b"NSGRE" and i < 8):
            out.append("ssl/gss " + b[i:i + 1].decode())
            i += 1
            continue
        if i + 5 > len(b):
            out.append("rest %r" % b[i:])
            break
        k = b[i:i + 1].decode("latin1")
        n = struct.unpack("!I", b[i + 1:i + 5])[0]
        if n < 4 or i + 1 + n > len(b):
            out.append("rest %r" % b[i:i + 300])
            break
        body = b[i + 5:i + 1 + n]
        i += 1 + n
        if k == "K":
            out.append("K length %d" % len(body))
        elif k == "T":
            out.append("T " + repr(row_columns(body)))
        elif k == "A":
            out.append("A %r" % body[4:])
        else:
            out.append("%s %s" % (k, repr(body)[2:-1].replace("\\x00", "|")))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("refhost")
    ap.add_argument("refport", type=int)
    ap.add_argument("ourhost")
    ap.add_argument("ourport", type=int)
    ap.add_argument("--kind", default="msg", choices=["msg", "start"])
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--only", type=int, default=-1)
    ap.add_argument("--out", default="")
    ap.add_argument("--no-copy", action="store_true")
    a = ap.parse_args()
    f = open(a.out, "w") if a.out else sys.stdout
    bad = 0
    for run in range(a.runs) if a.only < 0 else [a.only]:
        data = Gen(random.Random("%s %d %d" % (a.kind, a.seed, run)), not a.no_copy).stream(a.kind)
        r = parse(talk(a.refhost, a.refport, data))
        o = parse(talk(a.ourhost, a.ourport, data))
        if a.only >= 0:
            print("sent %r" % data)
            print("\n".join(["-- reference"] + r + ["-- ours"] + o))
        if r != o:
            bad += 1
            k = 0
            while k < len(r) and k < len(o) and r[k] == o[k]:
                k += 1
            print("== %s seed %d run %d, reply %d\nREF %s\nOUR %s" % (
                a.kind, a.seed, run, k, " // ".join(r[k:k + 3])[:700], " // ".join(o[k:k + 3])[:700]), file=f, flush=True)
    print("%d runs, %d differ" % (a.runs if a.only < 0 else 1, bad), file=f)


main()
