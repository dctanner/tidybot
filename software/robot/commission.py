"""Explicit, foreground, single raised DDSM210 commissioning. Not a drive backend."""

import argparse
import collections
import fcntl
import json
import os
import secrets
import select
import socket
import time
from pathlib import Path


def send(port, **fields):
    data = json.dumps(fields).encode() + b"\n"
    if port.write(data) != len(data):
        raise OSError("short write")


def receive(port, expected=None, timeout=0.12):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        line = port.read_until(b"\n", 256).strip()
        if not line or line.startswith(b"0x"):
            continue
        if expected and line == expected:
            return
        if line.startswith(b"{"):
            reply = json.loads(line)
            if not expected:
                return reply
            if reply.get("err") == 0 and reply.get("spd") == 0:
                continue
        raise RuntimeError("unexpected HAT reply")
    raise TimeoutError("no HAT feedback")


def check(port, wheel):
    send(port, T=10031)  # Only safe with a single connected hub.
    row = receive(port)
    expected = {"T": 20010, "typ": 210, "id": wheel, "err": 0, "spd": 0}
    if any(type(row.get(k)) is not int or row[k] != v for k, v in expected.items()):
        raise RuntimeError("expected a stationary, fault-free DDSM210 with matching ID")
    if type(row.get("tep")) is not int or not 0 <= row["tep"] < 50:
        raise RuntimeError("invalid or elevated temperature")
    return {
        "id": row["id"],
        "speed": row["spd"],
        "temperature_c": row["tep"],
        "fault": row["err"],
    }


def prepare(port, wheel):
    port.reset_input_buffer()
    send(port, T=11002, type=210)
    receive(port, b"DDSM210")
    check(port, wheel)
    send(port, T=11001, time=300)
    started = time.monotonic()
    send(port, T=10010, id=wheel, cmd=0, act=3)
    receive(port, b"Heartbeat Stop", 0.65)
    if not 0.25 <= time.monotonic() - started <= 0.45:
        raise RuntimeError("unexpected heartbeat timing")
    time.sleep(0.08)
    port.reset_input_buffer()
    check(port, wheel)


def pulse(port, wheel, cancelled):
    # A previous query can itself trigger a delayed heartbeat report.
    port.reset_input_buffer()
    check(port, wheel)
    if cancelled(0):
        return "Cancelled before pulse."
    # Reassert a finite watchdog immediately before the single command.
    send(port, T=11001, time=300)
    try:
        send(port, T=10010, id=wheel, cmd=30, act=3)
        cancelled(0.150)
    finally:
        send(port, T=10010, id=wheel, cmd=0, act=3)
    time.sleep(0.10)
    port.reset_input_buffer()
    check(port, wheel)
    return "Zero command sent. Hub reported zero speed; verify visually."


def supervise(listener, port, wheel):
    identity = secrets.token_hex(16)
    end = time.monotonic() + 60
    tickets = collections.deque(maxlen=6)
    while time.monotonic() < end:
        if not select.select([listener], [], [], max(0, end - time.monotonic()))[0]:
            return
        with listener.accept()[0] as client:
            client.settimeout(0.25)
            req = json.loads(client.makefile("rb").readline(1024))
            now = time.monotonic()
            if req["op"] == "status":
                ticket = secrets.token_hex(16)
                tickets.append((ticket, now + 2))
                data = {"wheel": wheel, "id": identity, "ticket": ticket}
                client.sendall(json.dumps(data).encode())
                continue
            if req["op"] == "stop":
                client.sendall(b'{"text":"Local permit revoked before pulse."}')
                return
            if not (
                req["op"] == "pulse"
                and req.get("wheel") == wheel
                and req.get("id") == identity
                and any(
                    req.get("ticket") == t and now < expiry for t, expiry in tickets
                )
                and now < end
            ):
                return  # Unexpected traffic consumes the permit, never retries.

            def cancel(wait):
                # Loss of requester or *any* new connection cuts the pulse short.
                return time.monotonic() >= end or bool(
                    select.select([client, listener], [], [], wait)[0]
                )

            text = pulse(port, wheel, cancel)
            print(text)
            client.sendall(json.dumps({"text": text}).encode())
            return


def main():
    import serial

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheel", type=int, choices=(1, 2), required=True)
    p.add_argument("--port", type=Path, required=True)
    a = p.parse_args()
    if (
        os.getuid() == 0
        or a.port.parent != Path("/dev/serial/by-id")
        or not a.port.is_symlink()
    ):
        p.error("run unprivileged with a verified /dev/serial/by-id/ alias")
    os.umask(0o077)
    sock = Path.home() / ".local/state/tidybot/stand.sock"
    if (
        not os.isatty(0)
        or input(
            f"One raised hub ID {a.wheel} ONLY; speed mode, independent power cut and heartbeat tested, arm isolated, area clear. Type STAND {a.wheel} to permit one +3 rpm test: "
        )
        != f"STAND {a.wheel}"
    ):
        return
    # Share the same exclusion lock as pairing and the guided stand checks.
    # Take it before binding/opening so simultaneous starts fail closed.
    with (
        (sock.parent / "motors.lock").open("a") as lock,
        socket.socket(socket.AF_UNIX) as listener,
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        listener.bind(str(sock))
        try:
            with serial.Serial(
                str(a.port), 115200, timeout=0.025, write_timeout=0.04, exclusive=True
            ) as port:
                time.sleep(2)
                prepare(port, a.wheel)
                listener.listen(4)
                print(
                    "One test permitted for 60 seconds. Ctrl-C revokes. Keep physical cutoff ready."
                )
                supervise(listener, port, a.wheel)
        finally:
            sock.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
