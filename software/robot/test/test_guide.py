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

    def test_overlay_only_on_the_bound_preview_and_not_in_model_status(self):
        with guide.edit() as state:
            state.update(
                todo=["front"],
                run="active",
                started=time.time(),
                boot=motors.boot_id(),
                work={"source": "camera1", "at": time.time(), "dots": [[1, 84, 64]]},
            )
        for source in ("camera1", "camera2"):
            frame = {"front": "private", "timestamp": time.time(), "source": source}
            with patch("read_status.preview", side_effect=[frame, {}]):
                data = status(self.root / "robot.json", self.root)
            self.assertNotIn("dots", data["calibration"])
            self.assertEqual("preview_dots" in data, source == "camera1")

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
    def test_worker_pauses_on_lost_stream_without_counting_old_frames(self):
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
            now = time.time()
            frames = [dict(frame, timestamp=now + i) for i in (-1, 0, 0, 0.1)] + [{}]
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
                patch.object(lens, "detect", return_value=self.projected()) as detect,
                patch("time.sleep"),
            ):
                lens.main(guide.load()["run"])
            self.assertEqual(detect.call_count, 2)
            self.assertEqual(guide.report({})["count"], 0)
            self.assertEqual(guide.report({})["step"], "paper")
            self.assertNotIn("private photo", guide.FILE.read_text())

    def projected(self, distance=0.54, f=420, yaw=0, height=0.075, fold=90):
        """Render the two pages from the PDF ink, independently of the fit."""
        import cv2
        import numpy as np
        from astra_amp import target, watch

        c, s = np.cos(yaw), np.sin(yaw)
        angle = np.deg2rad(fold / 2)
        image = np.full((2400, 3200), 190, np.uint8)
        for face in target.FACES:

            def quad(x, y, w, h, color, face=face):
                u, v = np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]]).T
                side = 1 if face == "floor" else -1
                width = v if side == 1 else 0.144 - v
                forward = distance - width * np.cos(angle)
                lateral = side * width * np.sin(angle)
                depth = forward * c + lateral * s
                uv = np.column_stack(
                    (
                        320 + f * (forward * s - lateral * c) / depth,
                        240 + f * (u - 0.200 + height) / depth,
                    )
                )
                cv2.fillConvexPoly(image, np.rint(uv * 5).astype("int32"), color)

            quad(-0.010, 0 if face == "floor" else -0.0045, 0.210, 0.1485, 255)
            for (x, y), w, h in target.ink(face):
                quad(x, y, w, h, 0)
        return lens.detect(
            watch.image(cv2.resize(image, (640, 480), interpolation=cv2.INTER_AREA))
        )

    def test_printed_book_burst_and_held_out_codes(self):
        import fixed_book as book

        sample = self.projected()
        result = book.solve([sample] * 4, "front")
        self.assertAlmostEqual(result["K"][0][0], 420, delta=16)
        self.assertAlmostEqual(
            result["book_from_camera"]["position_m"][0], -0.54, delta=0.02
        )
        self.assertAlmostEqual(
            result["book_from_camera"]["position_m"][2], 0.075, delta=0.005
        )
        self.assertGreaterEqual(result["withheld"], 4)
        self.assertLess(result["check_px"], 2.5)
        self.assertNotIn("samples", result)
        for bad in (
            {k: v for k, v in sample.items() if k < 100},
            self.projected(0.345),
            {k: v + [12, 0] for k, v in sample.items()},
        ):
            with self.assertRaises(ValueError):
                book.solve([sample] * 3 + [bad], "front")
        with self.assertRaises(ValueError):
            book.solve([self.projected(0.345)] * 4, "front")
        corrupt = dict(sample)
        for k in sorted(sample)[1::4]:
            corrupt[k] = sample[k] + [12, 0]
        with self.assertRaises(ValueError):
            book.solve([corrupt] * 4, "front")

    def test_pair_autoscan_and_recheck_without_saving_photos(self):
        sample = self.projected()
        state = guide.empty()
        state.update(
            todo=["front", "wrist"],
            work={"samples": [{"box": []}]},
            hint="old flat scan",
        )
        sources = {p: p for p in ("front", "wrist")}
        with (
            patch.object(guide, "preview", side_effect=lambda part: {"source": part}),
            patch.object(motors, "report", return_value={"step": "paired"}),
        ):
            before = guide.describe(state, sources)
            self.assertEqual(before["count"], 0)
            self.assertIn("600 mm", before["prompt"])
            self.assertTrue(before["book_pair"])
            guide.update(state, "scan_pair")
            token = state["run"]
            for part in ["front", "wrist"]:
                self.assertEqual(state["todo"][0], part)
                self.assertEqual(state["run"], token)
                frames = []
                for i in range(guide.BURST):
                    lens.observe(state, frames, sample, time.time())
                self.assertEqual(state["saved"][part]["source"], part)
            self.assertFalse(state["todo"])
            self.assertNotIn("dots", json.dumps(state))
            self.assertEqual(
                guide.describe(state, sources)["parts"]["front"], "aligned"
            )
            guide.update(state, "check", "front")
            guide.update(state, "scan")
            frames = []
            for i in range(guide.BURST):
                lens.observe(state, frames, sample, time.time())
            self.assertFalse(state["saved"]["front"]["suspect"])
            self.assertFalse(state["todo"])

    def test_pair_needs_both_sources_and_explicit_request(self):
        state = guide.empty()
        state["todo"] = ["front", "wrist"]
        with patch.object(
            guide,
            "preview",
            side_effect=lambda part: {"source": "a"} if part == "front" else {},
        ):
            with self.assertRaises(ValueError):
                guide.update(state, "scan_pair")
            guide.update(state, "scan")
        self.assertNotIn("next_source", state["work"])
        sample = self.projected()
        frames = []
        for i in range(guide.BURST):
            lens.observe(state, frames, sample, time.time())
        self.assertEqual(state["todo"], ["wrist"])
        self.assertIsNone(state["run"])

    def test_wrist_retry_uses_second_book_position_after_insufficient_visibility(self):
        import numpy as np

        state = guide.empty()
        state.update(
            todo=["wrist"],
            work={"source": "hand"},
            run="token",
            started=time.time(),
            boot=motors.boot_id(),
        )
        lens.observe(state, [], {}, time.time())
        state["run"] = None
        self.assertTrue(
            guide.describe(state, {}, motors={"step": "paired"})["book_retry"]
        )
        # Nominal example only: hand camera 235 mm ahead, 66 mm to the right,
        # 260 mm high, yaw 39 degrees. Opening now turned toward that camera.
        x, y = 0.600 - 0.235, 0.150 + 0.066
        sample = self.projected(
            np.hypot(x, y), 450, np.deg2rad(39) - np.arctan2(y, x), 0.260 - 0.150
        )
        frames = []
        for _ in range(guide.BURST):
            lens.observe(state, frames, sample, time.time())
        self.assertGreater(state["saved"]["wrist"]["tags"], 32)

    def test_wrong_fold_bad_model_and_no_chat_overlay(self):
        import fixed_book as book

        for fold in (60, 120):
            with self.assertRaises(ValueError):
                book.solve([self.projected(fold=fold)] * 4, "front")
        with self.assertRaises(ValueError):
            book.solve([self.projected()] * 4, "front", {})
        with patch.object(
            robotctl,
            "call",
            return_value={
                "version": 1,
                "robot": "test",
                "calibration": {"dots": [[1, 100, 99]], "seen": [0, 1]},
            },
        ):
            self.assertEqual(robotctl.summary()["calibration"], {"seen": [0, 1]})

    def test_last_frame_camera_swap_cannot_publish_over_a_saved_result(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(guide, "FILE", Path(tmp) / "record.json"),
            patch("subprocess.run"),
            patch("time.sleep"),
        ):
            with guide.edit() as state:
                state["saved"]["front"] = {"source": "original", "at": 100}
            guide.command("begin", "front")
            with patch.object(guide, "preview", return_value={"source": "original"}):
                guide.command("scan", None)
            started = guide.load()["started"]
            frames = [
                {"source": "original", "front": "private", "timestamp": started + i}
                for i in range(1, 5)
            ] + [{"source": "other"}]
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
                patch.object(lens, "detect", return_value=self.projected()),
            ):
                lens.main(guide.load()["run"])
            self.assertEqual(
                guide.load()["saved"]["front"], {"source": "original", "at": 100}
            )
            self.assertIsNone(guide.load()["run"])
