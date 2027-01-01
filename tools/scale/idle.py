#!/usr/bin/env python3
"""What idle sessions cost: memory, the time to connect, and what they add to the statements of a busy session.

idle.py PORT PID [COUNT,COUNT...]        connects to 127.0.0.1:PORT as postgres (trust) until COUNT sessions are idle,
                                         then prints the resident memory of the server PID, the connect time and the
                                         latency of `select 1`; default 100,1000,10000. Start the server with enough
                                         max_connections, and both with `ulimit -n` above the count.
"""
import resource
import socket
import struct
import sys
import time

READY = b"Z\0\0\0\5I"


def rss(pid):
    for line in open("/proc/%d/status" % pid):
        if line.startswith("VmRSS"):
            return int(line.split()[1])
    return 0


def until_ready(s):
    data = b""
    while data[-6:] != READY:
        more = s.recv(65536)
        if not more:
            raise SystemExit("the server closed the connection: %r" % data[-200:])
        data += more


def connect(port):
    s = socket.create_connection(("127.0.0.1", port))
    body = struct.pack("!i", 196608) + b"user\0postgres\0database\0postgres\0\0"
    s.sendall(struct.pack("!i", len(body) + 4) + body)
    until_ready(s)
    return s


def latency(s, count=500):
    body = b"select 1\0"
    start = time.time()
    for _ in range(count):
        s.sendall(b"Q" + struct.pack("!i", len(body) + 4) + body)
        until_ready(s)
    return (time.time() - start) / count * 1e6


def main():
    port, pid = int(sys.argv[1]), int(sys.argv[2])
    counts = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "100,1000,10000").split(",")]
    hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]
    resource.setrlimit(resource.RLIMIT_NOFILE, (hard, hard))
    open_ = [connect(port)]
    latency(open_[0])
    first = rss(pid)
    print("%6d idle: %8d KB, select 1 in %4.0f us" % (0, first, latency(open_[0])), flush=True)
    for n in counts:
        start = time.time()
        made = n + 1 - len(open_)
        while len(open_) <= n:
            open_.append(connect(port))
        took = time.time() - start
        now = rss(pid)
        print("%6d idle: %8d KB, %6.1f KB each, %5.2f ms to connect, select 1 in %4.0f us" %
              (n, now, (now - first) / n, took / max(made, 1) * 1e3, latency(open_[0])), flush=True)
    for s in open_:
        s.close()
    time.sleep(2)
    print("closed:      %8d KB" % rss(pid))


main()
