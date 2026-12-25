#!/usr/bin/env python3
"""What idle connections cost: opens N sessions to a running server (trust authentication over TCP), runs one statement
in each, and prints the memory the server's processes grew by, how long connecting took, and how fast a statement runs
beside the idle sessions.

Usage: idle_connections.py PORT PID [N ...]
PID is the server's process, or the postmaster of upstream's (its children are counted too, as proportional set size, so
that shared memory is not counted once per process). Start the server with a max_connections above the largest N, and
raise `ulimit -n`: every session needs one descriptor on each side.
"""
import os
import socket
import struct
import sys
import time


def children(pid):
    out = [pid]
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                with open(f"/proc/{p}/stat") as f:
                    if int(f.read().rsplit(")", 1)[1].split()[1]) == pid:
                        out.append(int(p))
            except (OSError, IndexError):
                pass
    return out


def memory(pid):
    """Kilobytes: proportional set size and swap."""
    total = 0
    for p in children(pid):
        try:
            with open(f"/proc/{p}/smaps_rollup") as f:
                for line in f:
                    if line.startswith(("Pss:", "SwapPss:")):
                        total += int(line.split()[1])
        except OSError:
            pass
    return total


def read_exact(s, n):
    b = b""
    while len(b) < n:
        got = s.recv(n - len(b))
        if not got:
            raise EOFError("the server closed the connection")
        b += got
    return b


def until_ready(s):
    while True:
        kind, size = struct.unpack("!cI", read_exact(s, 5))
        body = read_exact(s, size - 4)
        if kind == b"E":
            raise RuntimeError(body.replace(b"\0", b" ").decode(errors="replace"))
        if kind == b"Z":
            return


def connect(port):
    s = socket.create_connection(("127.0.0.1", port))
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    body = struct.pack("!I", 196608) + b"user\0postgres\0database\0postgres\0\0"
    s.sendall(struct.pack("!I", len(body) + 4) + body)
    until_ready(s)
    return s


def query(s, text):
    b = text.encode() + b"\0"
    s.sendall(b"Q" + struct.pack("!I", len(b) + 4) + b)
    until_ready(s)


def speed(s, count=500):
    t = time.monotonic()
    for _ in range(count):
        query(s, "select 1")
    return (time.monotonic() - t) / count * 1e6


def main():
    port, pid = int(sys.argv[1]), int(sys.argv[2])
    steps = [int(a) for a in sys.argv[3:]] or [100, 1000, 10000]
    probe = connect(port)
    query(probe, "select count(*) from pg_class")
    speed(probe)
    base = memory(pid)
    print(f"{'sessions':>8} {'memory kB':>10} {'kB/session':>10} {'connect us':>10} {'select 1 us':>11}")
    print(f"{0:>8} {base:>10} {'':>10} {'':>10} {speed(probe):>11.0f}")
    idle = []
    for n in steps:
        t = time.monotonic()
        opened = n - len(idle)
        while len(idle) < n:
            s = connect(port)
            query(s, "select count(*) from pg_class")
            idle.append(s)
        each = (time.monotonic() - t) / max(opened, 1) * 1e6
        now = memory(pid)
        print(f"{n:>8} {now:>10} {(now - base) / n:>10.1f} {each:>10.0f} {speed(probe):>11.0f}", flush=True)


main()
