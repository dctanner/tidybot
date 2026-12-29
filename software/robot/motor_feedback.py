"""Technician-only foreground check. No motion, torque, ID or EEPROM commands."""

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commission
import motor_setup as motors
import robotctl


def arm_feedback(port):
    from astra_amp.servo_feedback import check_configuration, read_ticks

    port.reset_input_buffer()
    for servo in range(1, 6):
        check_configuration(port, servo)
    first = read_ticks(port)
    time.sleep(0.15)
    second = read_ticks(port)
    if any(
        abs((b - a + 2048) % 4096 - 2048) > 3
        for a, b in zip(first, second, strict=True)
    ):
        raise ValueError("Arm moved. Do not use this sample.")
    return {"ticks": second}


def wheel_feedback(port, wheel):
    if wheel not in (1, 2):
        raise ValueError("Unknown wheel")
    # HAT model selection is volatile. The identity query is single-hub only.
    # Do not call prepare(): even a zero-speed request is a motor command.
    port.reset_input_buffer()
    commission.send(port, T=11002, type=210)
    commission.receive(port, b"DDSM210")
    commission.check(port, wheel)
    return {"id": wheel, "speed": 0}


def require_idle():
    status = robotctl.summary()
    if (
        status["busy"]
        or status["wheel_permit"]
        or status["calibration"]["step"] != "idle"
        or (motors.FILE.parent / "stand.sock").exists()
    ):
        raise ValueError(
            "Close all tests, permits and setup sessions before checking feedback."
        )


def require_bound(state):
    connected = motors.devices()
    if not motors.paired(state, connected):
        raise ValueError(
            "Controller cables must be identified and present. No guessing."
        )
    return connected


def read_once(state, target):
    import serial
    from astra_amp import servo_feedback

    connected = require_bound(state)
    name = state["arm" if target == "arm" else "wheels"]
    path = str(motors.ALIASES / name)
    if target == "arm":
        port = servo_feedback.open_bus({"arm": path})
    else:
        port = serial.Serial(
            None, 115200, timeout=0.025, write_timeout=0.04, exclusive=True
        )
        port.dtr = port.rts = False
        port.port = path
        port.open()
    with port:
        if target != "arm":
            time.sleep(2)  # USB open can reset the HAT.
        if (
            os.fstat(port.fileno()).st_rdev != connected[name]
            or require_bound(state) != connected
        ):
            raise ValueError("USB changed during check.")
        require_idle()
        if target == "arm":
            return arm_feedback(port)
        return wheel_feedback(port, motors.WHEELS.index(target) + 1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("target", choices=("arm", *motors.WHEELS))
    target = p.parse_args().target
    if os.getuid() == 0 or not sys.stdin.isatty():
        p.error(
            "A trained operator at the stand and an unprivileged interactive terminal are required."
        )
    try:
        with motors.locked() as state:
            require_bound(state)
            require_idle()
            condition = (
                "Arm supported, direct USB mode, five unique position-mode IDs in order, torque independently verified OFF, wheels isolated."
                if target == "arm"
                else f"ONLY the {target} hub physically connected, chassis raised, arm isolated, ESP32-USB and speed mode verified."
            )
            phrase = f"READ {target.upper()}"
            if (
                input(
                    f"Qualified current-limited power, independent cutoff ready, no other controllers, cables verified. {condition} Type {phrase}: "
                )
                != phrase
            ):
                return
            require_idle()
            motors.record(state, target, "incomplete")
            result = read_once(state, target)
            require_bound(state)
            motors.record(state, target, "checked", **result)
            print(
                target,
                result,
                "Stationary sample only. No motion clearance or zero assignment.",
            )
    except (ValueError, RuntimeError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
