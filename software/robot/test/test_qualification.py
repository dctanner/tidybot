"""Exercise the same stand/monitor handshake using temporary records, never devices."""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import motor_feedback as feedback
import motor_setup as motors
import qualification as q
import robotctl
import setup_guide as guide


class QualificationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.enterContext(patch.object(motors, "FILE", root / "motors.json"))
        self.enterContext(patch.object(guide, "FILE", root / "guide.json"))
        self.adapters = self.enterContext(
            patch.object(motors, "devices", return_value={"A": 1, "B": 2})
        )
        self.enterContext(patch.object(robotctl, "summary", side_effect=self.status))
        self.enterContext(
            patch.object(guide, "preview", side_effect=lambda view: {"source": view})
        )
        state = motors.load()
        state.update(step="paired", arm="A", wheels="B", candidates=["A", "B"])
        motors.save(state)
        # Pre-upgrade first-use record: no technician stages in the saved queue.
        with guide.edit() as setup:
            setup["saved"] = {
                "arm": {"at": 100, "mm": {"reach": 28, "rise": 6, "gap": 30}},
                "front": {"source": "front"},
                "wrist": {"source": "wrist"},
            }
        self.read = self.enterContext(
            patch.object(feedback, "read_once", side_effect=self.fake_read)
        )

    def status(self):
        return {
            "busy": False,
            "wheel_permit": False,
            "calibration": guide.report({"front": "front", "wrist": "wrist"}),
        }

    def stage(self):
        return self.status()["calibration"]["stand"]["stage"]

    def fake_read(self, state, target):
        self.assertEqual(self.stage(), "sampling")
        if target == "ranges":
            return {
                "center": [2000] * 5,
                "low": [1500] * 5,
                "high": [2500] * 5,
                "samples": 60,
            }
        if target == "arm":
            return {"ticks": [2048] * 5}
        return {
            "id": motors.WHEELS.index(target) + 1,
            "speed": 0,
            "temperature_c": 20,
            "fault": 0,
        }

    def sign(self, stage):
        refs = q.ELECTRICAL if stage == "electrical" else q.REVIEW
        with (
            motors.locked() as state,
            patch(
                "builtins.input",
                side_effect=[
                    "reviewer-01",
                    *["stand-report-01"] * len(refs),
                    "APPROVE " + stage.upper(),
                ],
            ),
            patch("builtins.print"),
        ):
            feedback.sign_off(state, stage)

    def take(self, target, confirmation="ISOLATED", endpoints="RANGES MATCH"):
        with (
            motors.locked() as state,
            patch(
                "builtins.input",
                side_effect=["READ " + target.upper(), confirmation, endpoints],
            ),
            patch("builtins.print"),
            patch.object(motors, "power_clear", return_value=True),
        ):
            feedback.sample(state, target)

    def test_full_sequence_requires_actual_feedback_then_separate_review(self):
        self.assertEqual(self.stage(), "electrical")
        self.assertEqual(
            self.status()["calibration"]["needs"], ["powered", "qualification", "wrist"]
        )
        with self.assertRaises(ValueError):
            self.take("arm")
        self.read.assert_not_called()
        self.sign("electrical")
        with self.assertRaises(ValueError):
            self.take("right")
        with self.assertRaises(ValueError):
            self.sign("review")
        for target in q.TARGETS:
            self.assertEqual(self.stage(), target)
            self.take(target)
        self.assertEqual(self.stage(), "review")
        self.assertEqual(
            self.status()["calibration"]["needs"], ["qualification", "wrist"]
        )
        with self.assertRaises(ValueError):
            q.sign(
                motors.load(),
                guide.load()["saved"]["arm"],
                "review",
                "tech",
                {"arm": "ref"},
            )
        self.sign("review")
        result = self.status()["calibration"]
        self.assertEqual(result["stand"]["stage"], "reviewed")
        self.assertEqual(result["needs"], ["wrist"])
        self.assertEqual(result["step"], "wrist_wait")
        self.assertIn("simulation", result["prompt"])
        self.assertEqual(result["parts"]["wrist"], "pending")
        with self.assertRaises(ValueError):
            feedback.require_idle()
        with self.assertRaises(ValueError):
            guide.command("scan", "wrist")
        for private in ("2048", "reviewer-01", "stand-report-01"):
            self.assertNotIn(private, json.dumps(result))
        state = motors.load()
        state["checks"]["arm"]["ticks"][0] += 1
        motors.save(state)
        self.assertEqual(self.stage(), "hold")

    def test_old_wrist_draft_moves_to_stand_without_deleting_saved_checks(self):
        with guide.edit() as state:
            state.update(
                todo=["wrist"],
                paused=True,
                work={"placement_retry": True},
                checking=True,
            )
        result = self.status()["calibration"]
        self.assertEqual(result["step"], "stand")
        self.assertTrue(result["paused"])
        self.assertEqual(result["parts"]["wrist"], "pending")
        self.assertEqual(guide.load()["saved"]["wrist"], {"source": "wrist"})
        guide.command("resume", None)
        self.assertEqual(feedback.require_idle(), "electrical")
        self.assertIsNone(guide.report({"front": "front"})["stand"])

    def test_only_joint_names_visible_during_capture(self):
        self.sign("electrical")
        self.take("arm")
        with motors.locked() as state:
            motors.record(
                state,
                "ranges",
                "sampling",
                pid=os.getpid(),
                boot=motors.boot_id(),
                observed=["wrist_roll", "unexpected"],
                low=[1327] * 5,
            )
            public = self.status()["calibration"]["stand"]
            self.assertEqual(public["stage"], "sampling")
            self.assertEqual(public["ranges"], ["wrist_roll"])
            self.assertNotIn("1327", json.dumps(public))
        self.assertEqual(self.stage(), "hold")

    def test_unconfirmed_ranges_block_wheels_and_review(self):
        self.sign("electrical")
        self.take("arm")
        self.assertEqual(self.stage(), "ranges")
        with self.assertRaises(ValueError):
            self.take("left")
        with self.assertRaises(ValueError):
            self.take("ranges", endpoints="not sure")
        self.assertEqual(self.stage(), "hold")
        self.assertEqual(motors.load()["checks"]["ranges"]["result"], "incomplete")

    def test_visual_match_never_substitutes_for_servo_calibration_or_stand(self):
        self.sign("electrical")
        self.assertEqual(self.stage(), "arm")
        guide.command("begin", "arm")
        self.assertIn("mm", guide.load()["saved"]["arm"])
        guide.command("match", None)
        self.assertEqual(self.stage(), "electrical")
        self.assertEqual(self.status()["calibration"]["parts"]["arm"], "visual")
        self.assertEqual(
            self.status()["calibration"]["needs"], ["powered", "qualification", "wrist"]
        )
        self.read.assert_not_called()

    def test_fault_or_no_power_isolation_blocks_following_targets(self):
        self.sign("electrical")
        with self.assertRaises(ValueError):
            self.take("arm", "not sure")
        self.assertEqual(self.stage(), "hold")
        with self.assertRaises(ValueError):
            self.take("left")
        self.assertEqual(self.read.call_count, 1)

    def test_pause_expiry_drift_and_no_implicit_qualification(self):
        guide.command("pause", None)
        with self.assertRaises(ValueError):
            feedback.require_idle()
        guide.command("resume", None)
        with self.assertRaises(ValueError):
            guide.command("safe", None)
        self.sign("electrical")
        now = time.time()
        with patch("time.time", return_value=now + q.BATCH_SECONDS + 1):
            self.assertEqual(self.stage(), "hold")
        with guide.edit() as setup:
            setup["saved"]["arm"]["at"] += 1
        self.assertEqual(self.stage(), "electrical")
        self.adapters.return_value = {"B": 1, "C": 2}
        self.assertIsNone(self.status()["calibration"]["stand"])
        self.assertIn("cables", self.status()["calibration"]["needs"])
        self.read.assert_not_called()

    def test_no_remote_sampling_even_with_a_terminal(self):
        self.sign("electrical")
        with (
            patch("sys.argv", ["motor_feedback"]),
            patch("sys.stderr"),
            patch("sys.stdin.isatty", return_value=True),
            patch("sys.stdout.isatty", return_value=True),
            patch("os.getuid", return_value=1000),
            patch.dict("os.environ", {"SSH_CONNECTION": "remote"}),
            patch("builtins.input") as question,
            self.assertRaises(SystemExit),
        ):
            feedback.main()
        question.assert_not_called()
        self.read.assert_not_called()

    def test_power_loss_or_incomplete_sample_requires_investigation(self):
        self.sign("electrical")
        self.take("arm")
        self.take("ranges")
        self.read.return_value = {"id": 1, "speed": 0}
        self.read.side_effect = None
        with self.assertRaises(ValueError):
            self.take("left")
        self.assertEqual(self.stage(), "hold")
        self.assertEqual(
            self.status()["calibration"]["stand"]["verified"], ["arm", "ranges"]
        )
        motors.record(motors.load(), "left", "sampling", boot="old", pid=1)
        self.assertEqual(self.stage(), "hold")
        with motors.locked(), self.assertRaises(ValueError):
            guide.command("begin", "arm")
        motors.command("restart")
        self.assertNotIn("electrical", motors.load())
        self.assertEqual(motors.load()["checks"], {})
