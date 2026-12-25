#!/usr/bin/env python3
"""A failing session must not disturb the others (roadmap E01.5): four sessions move money between accounts all the
time, while victim sessions fail in the middle of their work, holding locks: errors, lost connections, broken
messages, cancelled and terminated backends, too deep recursion. After every failure the script checks that the
victim got an error (its SQLSTATE is printed), that its locks are gone, that the other sessions go on with the
connections they have, that the sum of the accounts is unchanged and that the server did not restart.

Usage: session_failure.py PORT [USER [DATABASE]]      (trust authentication on 127.0.0.1; makes and drops sf_* tables)
Exit status 1 when something is wrong. The printed lines are the same for upstream and this server.
"""
import socket
import struct
import sys
import threading
import time

PORT = int(sys.argv[1])
USER = sys.argv[2] if len(sys.argv) > 2 else "postgres"
DATABASE = sys.argv[3] if len(sys.argv) > 3 else "postgres"
ACCOUNTS, BALANCE = 8, 1000


class Closed(Exception):
    pass


class Session:
    def __init__(self):
        self.sock = socket.create_connection(("127.0.0.1", PORT))
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.sock.settimeout(60)
        body = struct.pack("!I", 196608) + b"user\0%s\0database\0%s\0\0" % (USER.encode(), DATABASE.encode())
        self.sock.sendall(struct.pack("!I", len(body) + 4) + body)
        self.pid = 0
        self.answer()

    def exactly(self, n):
        b = b""
        while len(b) < n:
            try:
                got = self.sock.recv(n - len(b))
            except ConnectionError:
                got = b""
            if not got:
                raise Closed()
            b += got
        return b

    def answer(self):
        """The rows and the SQLSTATE ("" for none) up to ReadyForQuery, or up to CopyInResponse."""
        rows, state = [], ""
        while True:
            kind, size = struct.unpack("!cI", self.exactly(5))
            body = self.exactly(size - 4)
            if kind == b"K":
                self.pid = struct.unpack("!I", body[:4])[0]
            elif kind == b"E":
                state = [f[1:].decode() for f in body.split(b"\0") if f[:1] == b"C"][0]
                self.state = state
            elif kind == b"D":
                row, at = [], 2
                for _ in range(struct.unpack("!H", body[:2])[0]):
                    n = struct.unpack("!i", body[at:at + 4])[0]
                    at += 4
                    row.append(None if n < 0 else body[at:at + n].decode())
                    at += max(n, 0)
                rows.append(row)
            elif kind in (b"Z", b"G"):
                return rows, state

    def send(self, text):
        b = text.encode() + b"\0"
        self.sock.sendall(b"Q" + struct.pack("!I", len(b) + 4) + b)

    def run(self, text):
        self.send(text)
        return self.answer()

    def must(self, text):
        rows, state = self.run(text)
        if state:
            raise RuntimeError(f"{text}: {state}")
        return rows

    def reset(self):
        """The client dies: no Terminate message, and the kernel answers with RST."""
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        self.sock.close()


class Worker(threading.Thread):
    """Moves money between two accounts, always locking the lower number first."""

    def __init__(self, seed):
        super().__init__(daemon=True)
        self.seed, self.done, self.error, self.stop = seed, 0, "", False
        self.session = Session()

    def run(self):
        x = self.seed
        try:
            while not self.stop:
                x = (x * 1103515245 + 12345) & 0x7FFFFFFF
                a, b = (x >> 8) % ACCOUNTS, (x >> 16) % ACCOUNTS
                if a == b:
                    continue
                a, b = min(a, b), max(a, b)
                self.session.must(f"begin; update sf_accounts set v = v - 1 where id = {a}; "
                                  f"update sf_accounts set v = v + 1 where id = {b}; commit")
                self.done += 1
        except Exception as e:                                     # (reported by the main thread)
            self.error = repr(e)


def state_after(victim, text):
    """Runs `text`; the SQLSTATE of its error, with "closed" when the connection ended too."""
    victim.state = ""
    try:
        victim.run(text)
        return victim.state or "none"
    except Closed:
        return (victim.state + " closed").strip()


def lock(victim):
    victim.must("begin")
    victim.must("update sf_accounts set v = v + 100 where id = 3")
    victim.must("lock table sf_other in access exclusive mode")


def error_in_transaction(v, _):
    lock(v)
    first = state_after(v, "select 1/0")
    second = state_after(v, "select 1")
    v.must("rollback")
    return first + " " + second


def lost_connection(v, _):
    lock(v)
    v.reset()
    return "reset"


def lost_in_message(v, _):
    lock(v)
    v.sock.sendall(b"Q" + struct.pack("!I", 5000) + b"select 'half a mess")
    v.reset()
    return "reset"


def lost_while_running(v, _):
    lock(v)
    v.send("select count(*) from generate_series(1, 300000) a, generate_series(1, 20) b where a % 7 = b")
    time.sleep(0.2)
    v.reset()
    return "reset"


def lost_while_sending(v, _):
    lock(v)
    v.send("select repeat('x', 1000) from generate_series(1, 60000)")
    v.exactly(20000)
    v.reset()
    return "reset"


def lost_in_copy(v, _):
    lock(v)
    v.run("copy sf_other from stdin")
    v.sock.sendall(b"d" + struct.pack("!I", 4 + 6) + b"1\t2\n3\t")
    v.reset()
    return "reset"


def broken_message(v, _):
    lock(v)
    v.sock.sendall(b"!" + struct.pack("!I", 4))
    v.state = ""
    try:
        v.answer()
    except Closed:
        pass
    return v.state + " closed"


def cancelled(v, helper):
    lock(v)
    v.send("select pg_sleep(60)")
    time.sleep(0.3)
    helper.must(f"select pg_cancel_backend({v.pid})")
    v.state = ""
    v.answer()
    v.must("rollback")
    return v.state


def terminated(v, helper):
    lock(v)
    v.send("select pg_sleep(60)")
    time.sleep(0.3)
    helper.must(f"select pg_terminate_backend({v.pid})")
    v.state = ""
    try:
        v.answer()
        return "still open"
    except Closed:
        return v.state + " closed"


def terminated_waiting(v, helper):
    """The victim waits for a lock when it is terminated."""
    lock(v)
    w = Session()
    w.send("select * from sf_other")
    time.sleep(0.3)
    helper.must(f"select pg_terminate_backend({w.pid})")
    w.state = ""
    try:
        w.answer()
        return "still open"
    except Closed:
        v.must("rollback")
        return w.state + " closed"


def deep_recursion(v, _):
    lock(v)
    state = state_after(v, "select sf_deep(1)")
    v.must("rollback")
    return state


def failing_index(v, _):
    v.must("begin")
    state = state_after(v, "create unique index on sf_dup (id)")
    v.must("rollback")
    return state


def failing_function(v, _):
    lock(v)
    state = state_after(v, "do $$ begin insert into sf_dup select g from generate_series(1, 1000) g; "
                           "raise exception 'no' using errcode = 'ZZ001'; end $$")
    v.must("rollback")
    return state


def too_long(v, _):
    lock(v)
    state = state_after(v, "select length(repeat('x', 1100000000))")
    v.must("rollback")
    return state


CASES = [error_in_transaction, lost_connection, lost_in_message, lost_while_running, lost_while_sending, lost_in_copy,
         broken_message, cancelled, terminated, terminated_waiting, deep_recursion, failing_index, failing_function,
         too_long]


def main():
    bad = []
    main_session = Session()
    main_session.must("""drop table if exists sf_accounts, sf_other, sf_dup;
        create table sf_accounts (id int primary key, v int not null);
        create table sf_other (a int, b int);
        create table sf_dup as select g % 5000 as id from generate_series(1, 10000) g;
        create or replace function sf_deep(int) returns int language plpgsql
            as 'begin return sf_deep($1 + 1); end'""")
    main_session.must(f"insert into sf_accounts select g, {BALANCE} from generate_series(0, {ACCOUNTS - 1}) g")
    started = main_session.must("select pg_postmaster_start_time()")
    workers = [Worker(17 + i) for i in range(4)]
    for w in workers:
        w.start()
    for case in CASES:
        name = case.__name__
        victim = Session()
        print(f"{name}: {case(victim, main_session)}", flush=True)
        held = 1
        end = time.monotonic() + 20
        while held and time.monotonic() < end:
            held = int(main_session.must(f"select count(*) from pg_locks where pid = {victim.pid}")[0][0])
            if held:
                time.sleep(0.05)
        if held:
            bad.append(f"{name}: {held} locks are still held")
        before = [w.done for w in workers]
        end = time.monotonic() + 20
        while any(w.done < n + 2 and not w.error for w, n in zip(workers, before)) and time.monotonic() < end:
            time.sleep(0.02)
        for w, n in zip(workers, before):
            if w.error or w.done < n + 2:
                bad.append(f"{name}: another session stopped: {w.error or 'no progress'}")
        total = int(main_session.must("select sum(v) from sf_accounts")[0][0])
        if total != ACCOUNTS * BALANCE:
            bad.append(f"{name}: the accounts hold {total}")
        try:
            victim.sock.close()
        except OSError:
            pass
        if bad:
            break
    for w in workers:
        w.stop = True
    for w in workers:
        w.join(30)
    if main_session.must("select pg_postmaster_start_time()") != started:
        bad.append("the server restarted")
    main_session.must("drop table sf_accounts, sf_other, sf_dup; drop function sf_deep(int)")
    for b in bad:
        print("FAILED", b)
    print("the other sessions survived" if not bad else f"{len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
