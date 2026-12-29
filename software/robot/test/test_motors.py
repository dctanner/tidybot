import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import motor_feedback as feedback
import motor_setup as motors
import robotctl


class PairingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(motors, "FILE", Path(tmp.name) / "motors.json"))
        self.boot = self.enterContext(patch.object(motors, "boot_id", return_value="a"))
        self.devices = self.enterContext(
            patch.object(motors, "devices", return_value={"z": 1, "a": 2})
        )

    def pair(self):
        motors.command("stage")
        motors.command("begin")
        self.devices.return_value = {"a": 2}
        self.boot.return_value = "b"
        motors.command("removed")
        self.devices.return_value = {"z": 2, "a": 1}
        self.boot.return_value = "c"
        motors.command("restored")

    def test_separate_buses_and_historical_checks(self):
        self.assertEqual(motors.report()["step"], "new")
        self.pair()
        self.assertEqual(motors.load()["arm"], "z")
        self.assertEqual(motors.load()["wheels"], "a")
        self.assertEqual(motors.report()["step"], "paired")
        self.assertEqual([r["id"] for r in motors.report()["arm"]], [1, 2, 3, 4, 5])
        self.assertEqual([r["id"] for r in motors.report()["wheels"]], [1, 2])
        self.assertEqual(motors.FILE.stat().st_mode & 0o777, 0o600)
        motors.record(motors.load(), "left", "checked", speed=0)
        motors.record(motors.load(), "arm", "checked", ticks=[2011] * 5)
        report = motors.report()
        self.assertEqual(
            [r["last"] for r in report["wheels"]], ["checked", "unchecked"]
        )
        self.assertTrue(all("ticks" not in row for row in report["arm"]))
        self.devices.return_value = {"a": 1, "swap": 2}
        self.assertEqual(motors.report()["step"], "mismatch")
        self.assertNotIn('"checked"', json.dumps(motors.report()))
        with self.assertRaises(ValueError):
            feedback.require_bound(motors.load())
        motors.command("restart")
        self.assertFalse(motors.load()["checks"])

    def test_no_inference_or_ports_on_pairing(self):
        motors.command("stage")
        self.assertNotIn("arm", motors.load())
        with self.assertRaises(ValueError):
            feedback.require_bound(motors.load())
        motors.command("begin")
        self.boot.return_value = "b"
        for devices in ({}, {"a": 2, "z": 1}, {"other": 1}):
            self.devices.return_value = devices
            with self.assertRaises(ValueError):
                motors.command("removed")
        self.devices.return_value = {"z": 2}
        motors.command("removed")
        self.boot.return_value = "c"
        self.devices.return_value = {"z": 1, "other": 2}
        with self.assertRaises(ValueError):
            motors.command("restored")
        self.assertEqual(motors.report()["step"], "mismatch")
        motors.FILE.write_text("{}")
        self.assertEqual(motors.report()["step"], "error")

    def test_no_noninteractive_or_busy_sampling(self):
        self.pair()
        with (
            patch("sys.argv", ["motor_feedback", "arm"]),
            patch("sys.stderr"),
            patch("sys.stdin.isatty", return_value=False),
            patch.object(feedback, "read_once") as read,
        ):
            with self.assertRaises(SystemExit):
                feedback.main()
            read.assert_not_called()
        with (
            patch.object(
                robotctl, "summary", return_value={"busy": False, "wheel_permit": True}
            ),
            self.assertRaises(ValueError),
        ):
            feedback.require_idle()


class Arm:
    def __init__(self, override=None):
        self.override = override or {}
        self.requests = []

    def reset_input_buffer(self):
        pass

    def write(self, packet):
        self.requests.append(packet)
        return len(packet)

    def read(self, _):
        _, _, i, _, _, reg, n, _ = self.requests[-1]
        values = {40: 0, 3: 777, 5: i, 6: 0, 33: 0, 56: 2000 + i}
        value = self.override.get(reg, values[reg])
        body = bytes([i, n + 2, 0]) + value.to_bytes(n, "little")
        return b"\xff\xff" + body + bytes([~sum(body) & 255])


class FeedbackTests(unittest.TestCase):
    def test_five_sts_only_read_registers(self):
        port = Arm()
        self.assertEqual(feedback.arm_feedback(port)["ticks"], list(range(2001, 2006)))
        for packet in port.requests:
            self.assertIn(packet[2], range(1, 6))
            self.assertEqual(packet[4], 2)
            self.assertIn(packet[5], (3, 5, 6, 33, 40, 56))
        for wrong in ({3: 0}, {5: 2}, {6: 1}, {33: 1}, {40: 1}, {56: 4096}):
            with self.assertRaises(ValueError):
                feedback.arm_feedback(Arm(wrong))

    def test_hub_check_only_selects_type_and_queries_one_id(self):
        from test_commission import Hat

        for wheel in (1, 2):
            hat = Hat(id=wheel)
            self.assertEqual(feedback.wheel_feedback(hat, wheel)["speed"], 0)
            self.assertEqual(hat.commands, [{"T": 11002, "type": 210}, {"T": 10031}])
            for bad in ({"id": 3 - wheel}, {"spd": 1}, {"err": 1}, {"typ": 115}):
                with self.assertRaises(RuntimeError):
                    feedback.wheel_feedback(Hat(**({"id": wheel} | bad)), wheel)
