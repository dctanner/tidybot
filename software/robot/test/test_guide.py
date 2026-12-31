import importlib.util
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import lens_scan as lens
import motor_setup as motors
import robotctl
import setup_guide as guide
from read_status import status


class FirstUse(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.object(guide, "FILE", self.root / "record.json"))

        self.enterContext(patch.object(motors, "FILE", self.root / "motors.json"))
        self.devices = self.enterContext(
            patch.object(motors, "devices", return_value={"usbA": 1, "usbB": 2})
        )
        self.boot = self.enterContext(
            patch.object(motors, "boot_id", return_value="boot1")
        )

    def test_optional_shutdown_sessions_resume_after_each_reboot(self):
        self.enterContext(patch.object(motors, "power_clear", return_value=True))
        for staged in (False, True):
            with self.subTest(staged=staged):
                motors.FILE.unlink(missing_ok=True)
                guide.FILE.unlink(missing_ok=True)
                self.boot.return_value = "boot1"
                self.devices.return_value = {"usbA": 1, "usbB": 2}
                if staged:
                    motors.command("stage")
                self.assertEqual(
                    guide.report({})["needs"],
                    [*guide.PARTS, "powered", "qualification"],
                )
                guide.command("begin", "needed")
                self.assertEqual(guide.report({})["part"], "cables")
                self.assertEqual(guide.report({})["step"], "safety")
                prompt = guide.report({})["prompt"]
                self.assertIn("stable surface", prompt)
                self.assertNotIn("resting position", prompt)
                self.assertNotIn("technician", prompt.lower())
                guide.command("safe", None)
                guide.command("cold_option", None)
                self.assertEqual(guide.report({})["step"], "cold_check")
                self.assertIn("separate power lead", guide.report({})["prompt"])
                # An old chat reply can't choose the live USB method.
                with self.assertRaises(ValueError):
                    guide.command("usb", None)
                guide.command("cold", None)
                self.assertEqual(guide.report({})["step"], "power_out")
                self.assertIn(
                    "disconnect all power", guide.report({})["prompt"].lower()
                )
                self.assertIn("power lead", guide.report({})["prompt"])
                self.devices.return_value = {"usbB": 2}
                with self.assertRaises(ValueError):
                    guide.command("both_out", None)
                self.boot.return_value = "boot2"
                self.assertEqual(guide.report({})["step"], "confirm_out")
                self.assertIn(
                    "both the USB cable and the power lead", guide.report({})["prompt"]
                )
                with self.assertRaises(ValueError):
                    guide.command("removed", None)
                guide.command("both_out", None)
                self.assertEqual(guide.report({})["step"], "power_back")
                self.assertIn("original sockets", guide.report({})["prompt"])
                guide.command("pause", None)
                self.assertTrue(guide.report({})["paused"])
                self.boot.return_value = "boot3"
                self.devices.return_value = {"usbA": 2, "usbB": 1}
                guide.command("safe", None)
                self.assertEqual(guide.report({})["step"], "confirm_back")
                with self.assertRaises(ValueError):
                    guide.command("restored", None)
                guide.command("both_back", None)
                self.assertEqual(motors.load()["arm"], "usbA")
                self.assertEqual(motors.load()["wheels"], "usbB")
                self.assertEqual(guide.report({})["parts"]["cables"], "paired")
                self.assertEqual(guide.report({})["part"], "arm")
                self.assertEqual(motors.load()["checks"], {})
                self.assertEqual(guide.report({})["step"], "pose")
                guide.command("begin", "all")
                self.assertEqual(guide.report({})["part"], "arm")

    def test_two_leads_stop_on_power_warning_or_different_boards(self):
        clear = self.enterContext(
            patch.object(motors, "power_clear", return_value=False)
        )
        motors.command("stage")
        guide.command("begin", "needed")
        guide.command("safe", None)
        guide.command("cold_option", None)
        with self.assertRaises(ValueError):
            guide.command("cold", None)
        clear.return_value = True
        guide.command("cold", None)
        self.boot.return_value = "b"
        for wrong in ({}, {"other": 2}, {"usbA": 1, "usbB": 2}):
            self.devices.return_value = wrong
            self.assertEqual(guide.report({})["parts"]["cables"], "recheck")
            with self.assertRaises(ValueError):
                guide.command("both_out", None)
        self.devices.return_value = {"usbB": 2}
        guide.command("both_out", None)
        self.devices.return_value = {"usbA": 1, "usbB": 2}
        with self.assertRaises(ValueError):
            guide.command("both_back", None)
        self.boot.return_value = "c"
        clear.return_value = False
        self.assertIn("warning", guide.report({})["prompt"])
        with self.assertRaises(ValueError):
            guide.command("both_back", None)
        clear.return_value = True
        self.devices.return_value = {"other": 1, "usbB": 2}
        with self.assertRaises(ValueError):
            motors.command("both_back")
        self.assertNotEqual(motors.load()["step"], "paired")

    def test_existing_full_shutdown_session_keeps_its_method(self):
        motors.command("begin")
        guide.command("begin", "needed")
        self.assertEqual(guide.report({})["step"], "remove")
        self.boot.return_value = "boot2"
        self.devices.return_value = {"usbA": 1}
        guide.command("removed", None)
        self.assertEqual(guide.report({})["step"], "restore")

    def test_undervoltage_flags_and_missing_reading_veto_usb(self):
        with patch("subprocess.run") as read:
            read.return_value.stdout = b"throttled=0x0\n"
            self.assertTrue(motors.power_clear())
            for result in (b"throttled=0x1", b"throttled=0x10000", b""):
                read.return_value.stdout = result
                self.assertFalse(motors.power_clear())
            read.side_effect = OSError()
            self.assertFalse(motors.power_clear())

    def start_usb(self):
        self.clear = self.enterContext(
            patch.object(motors, "power_clear", return_value=True)
        )
        self.sessions = {"usbA": ["1", "2", "2"], "usbB": ["3", "2", "2"]}
        self.enterContext(
            patch.object(
                motors,
                "usb_sessions",
                side_effect=lambda connected: {
                    key: self.sessions[key] for key in connected
                },
            )
        )
        guide.command("begin", "needed")
        with self.assertRaises(ValueError):
            guide.command("top_usb", None)
        guide.command("safe", None)
        # Old replies must not confirm a different board or power procedure.
        for wrong in ("usb_option", "usb", "cold", "removed"):
            with self.assertRaises(ValueError):
                guide.command(wrong, None)
        self.assertIn("power warning", guide.report({})["prompt"])
        self.assertEqual(guide.report({})["step"], "top_check")
        self.clear.return_value = False
        with self.assertRaises(ValueError):
            guide.command("top_usb", None)
        self.assertEqual(motors.load()["step"], "staged")
        self.clear.return_value = True
        guide.command("top_usb", None)
        self.assertEqual(guide.report({})["step"], "top_remove")

    def test_live_usb_pairing_preserves_board_power_and_rechecks_safety(self):
        self.start_usb()
        self.assertNotIn("usbA", json.dumps(guide.report({})))
        prompt = guide.report({})["prompt"]
        self.assertIn("only the USB-C end at the top board", prompt)
        self.assertIn("Leave both power leads and the middle arm board alone", prompt)
        with self.assertRaises(ValueError):
            guide.command("top_removed", None)
        self.devices.return_value = {"usbB": 2}
        self.assertEqual(guide.report({})["step"], "top_unplugged")
        self.assertIn(
            "only the USB-C cable at the top wheel board", guide.report({})["prompt"]
        )
        guide.command("top_removed", None)
        self.assertEqual(guide.report({})["step"], "top_restore")
        self.assertIn(
            "original socket on the top wheel board", guide.report({})["prompt"]
        )
        guide.command("pause", None)
        self.assertEqual(guide.report({})["step"], "safety")
        guide.command("safe", None)
        self.assertEqual(guide.report({})["step"], "top_check")
        self.assertTrue(guide.report({})["top_detached"])
        guide.command("top_usb", None)
        self.devices.return_value = {"usbA": 1, "usbB": 2}
        with self.assertRaises(ValueError):
            guide.command("top_restored", None)  # same enumeration isn't a reconnect
        self.sessions["usbA"] = ["1", "2", "3"]
        self.assertEqual(guide.report({})["step"], "top_reconnected")
        self.assertFalse(guide.report({})["top_detached"])
        self.assertIn("Both boards are back", guide.report({})["prompt"])
        guide.command("top_restored", None)
        self.assertEqual(motors.load()["arm"], "usbB")
        self.assertEqual(motors.load()["wheels"], "usbA")
        self.assertNotIn("sessions", motors.load())
        self.assertEqual(guide.report({})["part"], "arm")
        self.assertEqual(guide.report({})["step"], "pose")
        self.assertFalse(motors.load()["checks"])

    def test_live_usb_rejects_resets_substitution_and_power_warnings(self):
        self.start_usb()
        self.devices.return_value = {"usbB": 2}
        self.boot.return_value = "restarted"
        with self.assertRaises(ValueError):
            guide.command("top_removed", None)
        self.boot.return_value = "boot1"
        guide.command("top_removed", None)
        self.devices.return_value = {"usbB": 2, "unknown": 3}
        with self.assertRaises(ValueError):
            guide.command("top_restored", None)
        self.devices.return_value = {"usbA": 1, "usbB": 2}
        for wheel, arm, clear in [
            (["1", "1", "3"], "2", True),
            (["1", "2", "3"], "3", True),
            (["1", "2", "3"], "2", False),
        ]:
            self.sessions.update(usbA=wheel, usbB=["3", "2", arm])
            self.clear.return_value = clear
            self.assertEqual(motors.report()["step"], "mismatch")
            with self.assertRaises(ValueError):
                guide.command("top_restored", None)
        self.assertFalse(motors.paired(motors.load(), self.devices.return_value))

    def test_legacy_usb_pairing_cannot_swap_boards(self):
        self.start_usb()
        with motors.locked() as legacy:
            legacy["step"] = "usb_remove"
            motors.save(legacy)
        self.devices.return_value = {"usbB": 2}
        self.assertIn("lower arm board", guide.report({})["prompt"])
        with self.assertRaises(ValueError):
            guide.command("top_removed", None)
        guide.command("removed", None)
        self.sessions["usbA"][2] = "3"
        self.devices.return_value = {"usbA": 1, "usbB": 2}
        guide.command("restored", None)
        self.assertEqual(motors.load()["arm"], "usbA")
        self.assertEqual(motors.load()["wheels"], "usbB")

    def test_top_usb_rejects_early_reconnect_and_unrelated_changes(self):
        self.start_usb()
        self.devices.return_value = {"usbB": 2}
        for wrong in ("cold_option", "cold", "removed", "top_restored"):
            with self.assertRaises(ValueError):
                guide.command(wrong, None)
        self.sessions["usbA"][2] = "3"
        self.devices.return_value = {"usbA": 1, "usbB": 2}
        self.assertEqual(guide.report({})["parts"]["cables"], "recheck")
        with self.assertRaises(ValueError):
            guide.command("top_removed", None)

    def test_ruler_draft_upgrades_to_visual_only_with_explicit_confirmation(self):
        self.enterContext(
            patch.object(motors, "report", return_value={"step": "paired"})
        )
        guide.command("begin", "needed")
        with guide.edit() as state:
            state.update(
                boot="boot1",
                work={"reach": 27},
                hint="28 mm ahead",
                motor_isolation_at=time.time(),
            )
        report = guide.report({})
        self.assertEqual(report["part"], "arm")
        self.assertEqual(report["step"], "pose")
        self.assertEqual(report["hint"], "")
        self.assertIn("without touching", report["prompt"])
        self.assertEqual(report["prompt"].count("?"), 1)
        for wrong, arg in (
            ("reach", "27"),
            ("rise", "5"),
            ("safe", None),
            ("match", "90"),
            ("scan", None),
        ):
            with self.assertRaises(ValueError):
                guide.command(wrong, arg)
        self.assertNotIn("arm", guide.load()["saved"])
        self.assertEqual(guide.load()["work"], {"reach": 27})
        self.boot.return_value = "boot2"
        guide.command("match", None)
        self.assertEqual(guide.report({})["step"], "paper")
        self.assertEqual(guide.report({})["parts"]["arm"], "visual")
        self.assertEqual(guide.load()["work"], {})
        with self.assertRaises(ValueError):
            guide.command("match", None)

    def test_visual_reference_pause_resume_and_targeted_redo(self):
        self.enterContext(
            patch.object(motors, "report", return_value={"step": "paired"})
        )
        guide.command("begin", "all")
        self.assertEqual(guide.report({})["step"], "pose")
        guide.command("pause", None)
        self.assertEqual(guide.report({})["step"], "paused")
        with self.assertRaises(ValueError):
            guide.command("match", None)
        guide.command("resume", None)
        self.assertEqual(guide.report({})["step"], "pose")
        guide.command("match", None)
        self.assertEqual(guide.report({})["part"], "front")
        self.assertEqual(
            set(guide.load()["saved"]["arm"]), {"at", "reference", "method"}
        )
        self.assertEqual(guide.load()["saved"]["arm"]["method"], "visual")
        self.assertFalse(guide.load()["motor_isolation_at"])
        self.assertEqual(guide.FILE.stat().st_mode & 0o777, 0o600)
        with (
            patch.object(guide, "preview", return_value={}),
            self.assertRaises(ValueError),
        ):
            guide.command("scan", None)
        with guide.edit() as state:
            for name in ["front", "wrist"]:
                guide.finish(state, source=name * 2)
        self.assertEqual(guide.report({})["parts"]["front"], "offline")
        sources = {"front": "frontfront", "wrist": "other"}
        self.assertEqual(
            guide.report(sources)["needs"], ["wrist", "powered", "qualification"]
        )
        guide.command("begin", "wrist")
        self.assertEqual(guide.report(sources)["parts"]["arm"], "visual")
        self.assertEqual(guide.report(sources)["parts"]["front"], "fitted")
        self.assertEqual(guide.report(sources)["step"], "paper")

    def test_bad_record_does_not_hide_camera_or_mark_complete(self):
        guide.FILE.write_text("broken")
        guide.telemetry.publish(
            self.root / "tidybot-front/preview.json",
            {
                "version": 1,
                "timestamp": time.time(),
                "seq": 1,
                "front": "/9j/",
                "source": "a" * 64,
            },
        )
        sample = status(self.root / "robot.json", self.root)
        self.assertIn("front", sample)
        self.assertEqual(sample["calibration"], {"step": "error"})
        self.assertNotIn("a" * 64, json.dumps(sample))

    def test_no_launch_when_locked_and_no_images_in_summary(self):
        with (
            patch.object(
                robotctl,
                "call",
                return_value={
                    "version": 1,
                    "robot": "test",
                    "busy": True,
                    "calibration": guide.report({}),
                    "front": "private",
                },
            ),
            patch.object(guide, "command") as command,
            patch("sys.argv", ["robotctl", "calibrate", "scan"]),
            patch("sys.stderr"),
        ):
            self.assertNotIn("private", json.dumps(robotctl.summary()))
            with self.assertRaises(SystemExit):
                robotctl.main()
            command.assert_not_called()

    def test_scan_revocation_and_expiry(self):
        guide.command("begin", "front")
        with (
            patch.object(guide, "preview", return_value={"source": "one"}),
            patch("subprocess.run") as run,
        ):
            guide.command("scan", None)
            self.assertEqual(run.call_count, 1)
            old = guide.load()["run"]
            self.assertEqual(guide.report({})["step"], "scanning")
            with patch("time.time", return_value=time.time() + 185):
                self.assertEqual(guide.report({})["step"], "paper")
            guide.command("pause", None)
            self.assertNotEqual(guide.load().get("run"), old)
            self.assertEqual(guide.report({})["step"], "paused")
            with self.assertRaises(ValueError):
                guide.command("scan", None)
            guide.command("resume", None)
            self.assertEqual(guide.report({})["step"], "paper")


@unittest.skipUnless(
    importlib.util.find_spec("cv2"), "run with camera environment for real lens test"
)
class LensTest(unittest.TestCase):
    def test_worker_persists_corners_only_and_pauses_on_lost_stream(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(guide, "FILE", Path(tmp) / "record.json"),
        ):
            guide.command("begin", "front")
            frame = {"source": "one", "front": "private photo"}
            with (
                patch.object(guide, "preview", return_value=frame),
                patch("subprocess.run"),
            ):
                guide.command("scan", None)
            frames = [dict(frame, timestamp=i) for i in (1, 1, 2)] + [{}]
            with (
                patch.object(guide, "preview", side_effect=frames),
                patch.object(
                    robotctl,
                    "summary",
                    return_value={
                        "previews": ["front"],
                        "busy": False,
                        "wheel_permit": False,
                    },
                ),
                patch.object(
                    lens, "detect", return_value={"box": [[10, 10]] * 4}
                ) as detect,
                patch("time.sleep"),
            ):
                lens.main(guide.load()["run"])
            self.assertEqual(detect.call_count, 2)
            self.assertEqual(guide.report({})["count"], 1)
            self.assertEqual(guide.report({})["step"], "paper")
            self.assertNotIn("private photo", guide.FILE.read_text())

    def test_project_printed_pattern_into_preview_jpegs(self):
        import cv2
        import numpy as np
        from astra_amp import target, watch

        board = np.full((1440, 1900), 255, np.uint8)
        for (x, y), w, h in target.ink("floor"):
            board[
                round(y * 10000) : round((y + h) * 10000),
                round(x * 10000) : round((x + w) * 10000),
            ] = 0
        K = np.array([[510.0, 0, 320], [0, 510, 240], [0, 0, 1]])

        def shot(x, y, tilt, turn, z):
            R = cv2.Rodrigues(np.array([tilt, turn, 0.0], float))[0]
            H = K @ np.column_stack(
                (R[:, :2] * 0.0001, [x, y, z] - R @ [0.095, 0.072, 0])
            )
            img = cv2.warpPerspective(
                board, H, (640, 480), flags=cv2.INTER_LINEAR, borderValue=180
            )
            return lens.detect(watch.image(cv2.GaussianBlur(img, (3, 3), 0.65)))

        state = guide.empty()
        state.update(todo=["front"], work={"source": "test", "samples": []})
        for i, (x, y, a, b, z) in enumerate(
            [
                (0, 0, 0, 0, 0.31),
                (-0.07, -0.05, 0, 0.4, 0.34),
                (0.07, -0.05, 0, -0.4, 0.34),
                (-0.07, 0.05, 0.4, 0, 0.34),
                (0.07, 0.05, -0.4, 0, 0.34),
                (0, 0, 0, 0.4, 0.24),
                (0, -0.045, -0.4, 0, 0.28),
                (0, 0.045, 0.4, 0, 0.28),
                (0, 0, 0, -0.4, 0.41),
                (-0.05, 0, 0, -0.4, 0.28),
                (0.05, 0, 0, 0.4, 0.28),
                (0, 0, -0.4, 0, 0.22),
                (0, 0, 0.4, 0, 0.26),
            ]
        ):
            sample = shot(x, y, a, b, z)
            lens.accept(state, sample, None)
            self.assertEqual(len(state["work"]["samples"]), i)
            lens.accept(state, sample, sample)
            if i < 12:
                lens.accept(state, sample, sample)
                self.assertIn("Already seen", state["hint"])
        self.assertFalse(state["todo"], state["hint"])
        saved = state["saved"]["front"]
        self.assertLess(saved["check_px"], 2.5)
        self.assertAlmostEqual(saved["K"][0][0], 510, delta=12)
        self.assertNotIn("samples", json.dumps(state))
        for suspect in (True, False):
            guide.update(state, "check", "front")
            with patch.object(guide, "preview", return_value={"source": "test"}):
                guide.update(state, "scan")
            current = dict(sample)
            if suspect:
                noisy = np.asarray(current["uv"])
                noisy[::4] += 12
                current["uv"] = noisy.tolist()
            lens.accept(state, current, current)
            report = guide.describe(state, {"front": "test"})
            self.assertEqual(
                report["parts"]["front"], "recheck" if suspect else "fitted"
            )
            self.assertEqual(report["step"], "idle")
