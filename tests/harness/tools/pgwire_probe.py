#!/usr/bin/env python3
"""
A tiny protocol-v3 client that prints every backend message a server sends, for comparing the Loup
server with the reference server message by message.

    python3 -I tests/harness/tools/pgwire_probe.py --port 54319 --user myron --query "SELECT 1"
"""
import argparse
import socket
import struct


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("server closed the connection")
        buf += chunk
    return buf


def messages(sock):
    while True:
        kind = recv_exact(sock, 1)
        (length,) = struct.unpack("!i", recv_exact(sock, 4))
        yield kind.decode(), recv_exact(sock, length - 4)


def describe(kind, body):
    if kind == "R":
        return "Authentication code={}".format(struct.unpack("!i", body[:4])[0])
    if kind == "S":
        name, value = body.split(b"\0")[:2]
        return "ParameterStatus {}={}".format(name.decode(), value.decode())
    if kind == "K":
        return "BackendKeyData pid={} keylen={}".format(struct.unpack("!i", body[:4])[0], len(body) - 4)
    if kind == "Z":
        return "ReadyForQuery {}".format(body.decode())
    if kind in "EN":
        fields = [f for f in body.split(b"\0") if f]
        return ("ErrorResponse " if kind == "E" else "NoticeResponse ") + " ".join(
            "{}={}".format(chr(f[0]), f[1:].decode()) for f in fields)
    if kind == "T":
        (n,) = struct.unpack("!h", body[:2])
        return "RowDescription fields={}".format(n)
    if kind == "D":
        return "DataRow {}".format(body.hex())
    if kind == "C":
        return "CommandComplete {}".format(body.rstrip(b"\0").decode())
    if kind == "v":
        return "NegotiateProtocolVersion {}".format(body.hex())
    return "{} {}".format(kind, body.hex())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5432)
    ap.add_argument("--user", default="postgres")
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--minor", type=int, default=0, help="protocol minor version to request (3.<minor>)")
    ap.add_argument("--query", action="append", default=[])
    a = ap.parse_args()
    sock = socket.create_connection((a.host, a.port))
    params = b"user\0" + a.user.encode() + b"\0database\0" + a.database.encode() + b"\0\0"
    sock.sendall(struct.pack("!ii", 8 + len(params), (3 << 16) | a.minor) + params)
    msgs = messages(sock)
    for kind, body in msgs:
        print(describe(kind, body))
        if kind in ("Z", "E"):
            break
    for q in a.query:
        data = q.encode() + b"\0"
        sock.sendall(b"Q" + struct.pack("!i", 4 + len(data)) + data)
        for kind, body in msgs:
            print(describe(kind, body))
            if kind == "Z":
                break
    sock.sendall(b"X" + struct.pack("!i", 4))
    sock.close()


if __name__ == "__main__":
    main()
