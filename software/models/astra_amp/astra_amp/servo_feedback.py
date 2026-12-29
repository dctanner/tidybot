"""Shared direct-bus feedback for the Pi and USB bench. No movement instructions."""

from pathlib import Path


def read_packet(port, servo, register):
    if register not in (40, 56):
        raise ValueError("not a permitted feedback register")
    return _read(port, servo, register)


def check_configuration(port, servo):
    # STS3215 register table: model, ID, baud index, operating mode.
    for register, expected, label in [
        (40, 0, "torque off"),
        (3, 777, "STS3215"),
        (5, servo, "ID"),
        (6, 0, "1 Mbaud"),
        (33, 0, "position mode"),
    ]:
        if _read(port, servo, register) != expected:
            raise ValueError(
                f"Servo {servo}: expected {label}. Stop and verify this servo in isolation."
            )


def _read(port, servo, register):
    # Direct Feetech bus. Restrict both the addresses and the opcode.
    if type(servo) is not int or servo not in range(1, 6) or register not in (3, 5, 6, 33, 40, 56):
        raise ValueError("not a permitted feedback register")
    length = 2 if register in (3, 56) else 1
    body = bytes([servo, 4, 2, register, length])
    packet = b"\xff\xff" + body + bytes([~sum(body) & 255])
    if port.write(packet) != len(packet):
        raise ValueError("feedback request incomplete")
    reply = port.read(6 + length)
    if (
        len(reply) != 6 + length
        or reply[:5] != bytes([255, 255, servo, length + 2, 0])
        or sum(reply[2:]) & 255 != 255
    ):
        raise ValueError(f"Servo {servo}: fault, checksum, identity or timeout")
    return int.from_bytes(reply[5:-1], "little")


def read_ticks(port):
    result = []
    for servo in range(1, 6):
        if read_packet(port, servo, 40) != 0:
            raise ValueError("torque enabled: abort read-only session")
        value = read_packet(port, servo, 56)
        if not 0 <= value < 4096:
            raise ValueError("invalid single-turn position")
        result.append(value)
    return result


def open_bus(cfg):
    import serial

    path = cfg["arm"]
    if not Path(path).resolve().name.startswith(("ttyUSB", "ttyACM")):
        raise ValueError("not USB serial")
    port = serial.Serial(None, 1_000_000, timeout=0.035, write_timeout=0.035, exclusive=True)
    port.dtr = False
    port.rts = False
    port.port = path
    port.open()
    return port
