"""Local stand only: foreground feedback checks. No motion, torque, ID or EEPROM commands."""

import argparse
import os
import select
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commission
import joint_ranges
import motor_setup as motors
import qualification
import robotctl
import setup_guide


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
    return commission.check(port, wheel)


def require_idle(expected=None):
    status = robotctl.summary()
    guide = status.get("calibration") or {}
    if (
        status.get("busy") is not False
        or status.get("wheel_permit") is not False
        or (motors.FILE.parent / "stand.sock").exists()
        or guide.get("step") != "stand"
        or guide.get("paused") is not False
    ):
        raise ValueError(
            "Require an active stand stage in the guide, no tests or permits."
        )
    stage = guide["stand"]["stage"]
    if expected is not None and stage != expected:
        raise ValueError("Guide changed. Check status before continuing.")
    return stage


def require_bound(state):
    connected = motors.devices()
    if not motors.paired(state, connected):
        raise ValueError(
            "Controller cables must be identified and present. No guessing."
        )
    return connected


def show_ranges(row, current, redraw):
    """Private local display only; Studio receives joint names, not raw readings."""
    lines = [f"{'Joint':16} Start   Low   Now  High"]
    for i, name in enumerate(motors.ARM):
        lines.append(
            f"{name:16} {row['start'][i]:5} {row['low'][i]:5} {current[i]:5} {row['high'][i]:5}"
        )
    prefix = f"\033[{len(lines)}F" if redraw else ""
    print(prefix + "\n".join(lines), flush=True)


def range_feedback(port, state, *, from_pose=False):
    """Local approved fixture only. Poll existing torque-off reader, never set torque."""
    from astra_amp.servo_feedback import read_ticks

    if not motors.power_clear():
        raise ValueError("Power check failed.")
    recorder = joint_ranges.Recorder(arm_feedback(port)["ticks"], from_pose=from_pose)
    progress = state["checks"]["arm" if from_pose else "ranges"]
    print(
        "Reference recorded. Approved fixture procedure only. Keep hands clear of powered joints. Never force a stop. Enter DONE to finish or any other line to cancel."
    )
    deadline = time.monotonic() + 120
    refresh = 0
    current = recorder.row["center"]
    while time.monotonic() < deadline:
        if time.monotonic() >= refresh:
            require_bound(state)
            require_idle("sampling")
            if not motors.power_clear():
                raise ValueError("Power check failed.")
            observed = joint_ranges.coverage(recorder.row)
            # Persist only changes in progress while sampling, not a stream of raw ticks.
            if observed != progress.get("observed"):
                progress["observed"] = observed
                motors.save(state)
            if from_pose:
                show_ranges(recorder.row, current, refresh != 0)
            else:
                print(
                    "Both directions:",
                    ", ".join(observed) or "waiting",
                    end="                           \r",
                    flush=True,
                )
            refresh = time.monotonic() + 0.5
        current = read_ticks(port)
        recorder.add(current)
        if select.select([sys.stdin], [], [], 0.04)[0]:
            if sys.stdin.readline().strip() != "DONE" or not joint_ranges.complete(
                recorder.row
            ):
                raise ValueError("Cancelled or missing joint travel.")
            require_idle("sampling")
            if not motors.power_clear():
                raise ValueError("Power check failed.")
            require_bound(state)
            stationary = arm_feedback(port)["ticks"]
            recorder.add(stationary)
            if not joint_ranges.complete(recorder.row) or time.monotonic() >= deadline:
                raise ValueError("Range check incomplete or expired.")
            return recorder.row
    raise ValueError("Range check timed out.")


def read_once(state, target):
    import serial
    from astra_amp import servo_feedback

    connected = require_bound(state)
    on_arm = target in ("arm", "ranges")
    name = state["arm" if on_arm else "wheels"]
    path = str(motors.ALIASES / name)
    if on_arm:
        port = servo_feedback.open_bus({"arm": path})
    else:
        port = serial.Serial(
            None, 115200, timeout=0.025, write_timeout=0.04, exclusive=True
        )
        port.dtr = port.rts = False
        port.port = path
        port.open()
    with port:
        if not on_arm:
            time.sleep(2)  # USB open can reset the HAT.
        if (
            os.fstat(port.fileno()).st_rdev != connected[name]
            or require_bound(state) != connected
        ):
            raise ValueError("USB changed during check.")
        require_idle("sampling")
        if target == "ranges":
            return range_feedback(port, state)
        if target == "arm":
            if qualification.single_session(state):
                return range_feedback(port, state, from_pose=True)
            return arm_feedback(port)
        return wheel_feedback(port, motors.WHEELS.index(target) + 1)


def acknowledge(message, phrase):
    if input(f"{message} Type {phrase}: ") != phrase:
        raise ValueError("Not confirmed.")


def sign_off(state, stage):
    scopes = qualification.ELECTRICAL if stage == "electrical" else qualification.REVIEW
    print(
        "Qualified reviewer only. Stop if any evidence is missing, failed or for a different build."
    )
    reviewer = input("Reviewer ID (no credentials): ").strip()
    reports = {
        key: input(f"{scope} — approved report reference: ").strip()
        for key, scope in scopes.items()
    }
    acknowledge(
        "Motor power isolated. I reviewed the cited evidence for this robot and stand.",
        f"APPROVE {stage.upper()}",
    )
    require_bound(state)
    require_idle(stage)
    qualification.sign(
        state, setup_guide.load()["saved"]["arm"], stage, reviewer, reports
    )


def sample(state, target):
    combined = target == "arm" and qualification.single_session(state)
    recording = combined or target == "ranges"
    if target == "arm":
        condition = "Arm supported, direct USB mode, five unique position-mode IDs in order, torque independently verified OFF, wheels isolated."
        if combined:
            condition += " Supported L reference independently verified. One recording for all five joints."
    elif target == "ranges":
        condition = "Wheels isolated, five supported joints at independently established mid-travel references, direct USB mode."
    else:
        condition = f"ONLY the {target} hub physically connected, chassis raised, arm isolated, ESP32-USB and speed mode verified."
    if recording:
        condition += " Approved hands-clear range procedure and torque independently verified OFF throughout."
        if not motors.power_clear():
            raise ValueError("Power check failed.")
    acknowledge(
        "Qualified current-limited power, independent cutoff ready, no other controllers, cables verified. "
        + condition,
        f"READ {target.upper()}",
    )
    require_bound(state)
    require_idle(target)
    motors.record(state, target, "sampling", pid=os.getpid(), boot=motors.boot_id())
    try:
        require_idle("sampling")
        result = read_once(state, target)
        if recording:
            if not joint_ranges.complete(result) or combined != ("start" in result):
                raise ValueError("Incomplete joint recording.")
            state["checks"][target].update(
                observed=joint_ranges.coverage(result), finished=True
            )
            motors.save(state)
        print("Feedback received. Isolate motor power before any fixture changes.")
        acknowledge("Confirm motor power physically disconnected again.", "ISOLATED")
        if recording:
            print(
                "Encoder ticks in current settings — compare with the approved travel report."
            )
            print(
                "Joint            Start  Low  Mid High"
                if combined
                else "Joint              Low  Mid High"
            )
            if combined:
                print(
                    "Start = supported L. Mid = calculated halfway between observed ends, not a measured zero."
                )
            for i, name in enumerate(motors.ARM):
                start = f" {result['start'][i]:5}" if combined else ""
                print(
                    f"{name:16}{start} {result['low'][i]:4} {result['center'][i]:4} {result['high'][i]:4}"
                )
            acknowledge(
                "All references, middle values and both endpoints match the approved measurements.",
                "RANGES MATCH",
            )
            result["endpoints_confirmed"] = True
        require_bound(state)
        require_idle("sampling")
        if combined:
            metadata = {
                "result": "checked",
                "isolated": True,
                "at": time.time(),
                "reference": motors.ARM_REFERENCE,
            }
            pair = {
                "arm": dict(metadata, ticks=result["start"]),
                "ranges": dict(result, **metadata),
            }
            if not all(
                qualification.valid_sample(key, row) for key, row in pair.items()
            ):
                raise ValueError("Incomplete arm session.")
            state["checks"].update(pair)
            motors.save(state)
            return
        if not qualification.valid_sample(
            target, dict(result, result="checked", isolated=True)
        ):
            raise ValueError("Incomplete stand feedback.")
        motors.record(state, target, "checked", isolated=True, **result)
    except BaseException:
        if combined:
            state["checks"].pop("ranges", None)
        motors.record(state, target, "incomplete")
        raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "target",
        nargs="?",
        choices=("electrical", *qualification.TARGETS, "review", "reset"),
    )
    target = p.parse_args().target
    if (
        os.getuid() == 0
        or not sys.stdin.isatty()
        or not sys.stdout.isatty()
        or any(
            name in os.environ for name in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY")
        )
    ):
        p.error(
            "A trained operator at the stand and a local unprivileged interactive terminal are required."
        )
    try:
        with motors.locked() as state:
            require_bound(state)
            if target == "reset":
                acknowledge(
                    "Motor power isolated. Discard all powered checks and review after maintenance or a fault.",
                    "RESET STAND",
                )
                state.pop("electrical", None)
                state.pop("review", None)
                state["checks"] = {}
                motors.save(state)
                return
            stage = require_idle(target)
            if stage in ("electrical", "review"):
                sign_off(state, stage)
            elif stage in qualification.TARGETS:
                sample(state, stage)
            else:
                raise ValueError(
                    "Check interrupted or expired. Investigate and resolve the fault before a stand reset."
                )
            print("Saved. Check Studio for the next stage. No motion clearance.")
    except (
        ValueError,
        RuntimeError,
        OSError,
        EOFError,
        KeyboardInterrupt,
        ImportError,
    ) as exc:
        p.error(f"Stop and isolate motor power. {exc}")


if __name__ == "__main__":
    main()
