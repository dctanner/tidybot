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
        self.power = self.enterContext(
            patch.object(motors, "power_clear", return_value=True)
        )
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
                "arm": {
                    "at": 100,
                    "reference": guide.ARM_REFERENCE,
                    "mm": {"reach": 28, "rise": 6, "gap": 30},
                },
                "front": {
                    "source": "front",
                    "method": guide.BOOK_METHOD,
                    "book_from_camera": {},
                    "tags": 65,
                    "withheld": 9,
                    "check_px": 1.2,
                },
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

    def test_other_hand_cannot_inherit_arm_checks_or_lose_cable_pairing(self):
        self.sign("electrical")
        self.take("arm")
        mixed = motors.load()
        mixed["checks"]["arm"].pop("reference")
        self.assertEqual(q.assess(mixed, guide.load()["saved"]["arm"]), ("hold", 0))
        previous = {"reference": "side_L_v1", "method": "visual", "at": 100}
        with guide.edit() as saved:
            saved["saved"]["arm"] = previous
        with motors.locked() as state:
            state["electrical"]["binding"] = q.binding(state, previous)
            state["checks"]["arm"].pop("reference")
            motors.save(state)
        self.assertEqual(q.assess(motors.load(), previous), ("electrical", 0))
        self.assertEqual(
            guide.arm_reference({"mm": {"reach": 28, "rise": 6, "gap": 30}}), "recheck"
        )
        self.assertEqual(guide.load()["saved"]["arm"], previous)
        self.assertEqual(self.status()["calibration"]["parts"]["arm"], "recheck")
        report = motors.report()
        self.assertEqual(report["step"], "paired")
        self.assertTrue(all(m["last"] == "unchecked" for m in report["arm"]))

    def test_books_are_a_visual_support_not_a_test_or_signoff(self):
        before = motors.FILE.read_bytes()
        report = self.status()["calibration"]
        self.assertEqual(report["prompt"], report["stand"]["prompt"])
        self.assertIn("Leave the robot, books and cables as they are", report["prompt"])
        self.assertIn("one recording", report["prompt"])
        self.assertIn("all five joints", report["prompt"])
        self.assertIn("hasn’t started", report["prompt"])
        self.assertIn("arm from dropping", report["prompt"])
        self.assertNotRegex(report["prompt"], r"stand|pause|approval|equipment|switch")
        self.assertNotIn("?", report["prompt"])
        for text in q.PROMPTS.values():
            self.assertNotRegex(
                text.lower(),
                r"fixture|approved setup|qualified operator|technician|wait for|waiting for|stay clear while",
            )
        for reply in ("yes", "safe", "match"):
            with self.assertRaises(ValueError):
                guide.command(reply, None)
        guide.command("pause", None)
        paused = self.status()["calibration"]
        self.assertTrue(paused["paused"])
        self.assertNotIn("?", paused["prompt"])
        self.assertEqual(paused["prompt"], paused["stand"]["prompt"])
        guide.command("resume", None)
        self.assertEqual(self.status()["calibration"]["prompt"], report["prompt"])
        self.assertEqual(self.stage(), "electrical")
        self.assertEqual(motors.FILE.read_bytes(), before)
        self.read.assert_not_called()

    def test_already_paired_draft_and_incomplete_arm_record(self):
        with guide.edit() as state:
            state.update(todo=["cables", "front"])
            state["saved"]["arm"] = {"method": "visual"}
        report = self.status()["calibration"]
        self.assertEqual(report["stage"], "motors")
        self.assertEqual(report["parts"]["arm"], "recheck")
        self.assertIsNone(report["stand"])
        guide.command("begin", "needed")
        self.assertEqual(self.status()["calibration"]["step"], "pose")
        guide.command("match", None)
        self.assertEqual(self.stage(), "electrical")

    def test_order_migrates_front_draft_and_rechecks_review_for_every_scan(self):
        with guide.edit() as state:
            state.update(
                todo=["front"], work={"samples": [1]}, run="obsolete", paused=True
            )
            state["saved"].pop("front")
        self.assertTrue(self.status()["calibration"]["paused"])
        guide.command("resume", None)
        self.assertEqual(self.status()["calibration"]["stage"], "motors")
        self.assertEqual(self.stage(), "electrical")
        self.assertIsNone(guide.load()["run"])
        self.sign("electrical")
        with patch("subprocess.run") as launch:
            for target in q.TARGETS:
                for command in ("begin", "scan"):
                    with self.assertRaises(ValueError):
                        guide.command(command, "front")
                self.take(target)
            with self.assertRaises(ValueError):
                guide.command("scan", "front")
            launch.assert_not_called()
            self.sign("review")
            ready = self.status()["calibration"]
            self.assertEqual(
                (ready["stage"], ready["step"], ready["needs"]),
                ("cameras", "paper", ["front", "wrist"]),
            )
            guide.command("scan", "front")
            launch.assert_called_once()
            self.assertEqual(self.status()["calibration"]["step"], "scanning")
            self.assertNotEqual(
                guide.report({"front": "front", "wrist": "changed"})["step"], "scanning"
            )
            state = motors.load()
            state.pop("review")
            motors.save(state)
            self.assertEqual(self.status()["calibration"]["step"], "stand")
            self.assertEqual(self.stage(), "review")

    def test_automatic_preflight_fails_closed_and_recovers_without_erasing_progress(
        self,
    ):
        self.sign("electrical")
        self.take("arm")
        for sources in ({"front": "front"}, {"wrist": "wrist"}, {}):
            report = guide.report(sources)
            self.assertEqual((report["stage"], report["step"]), ("robot", "preflight"))
            self.assertNotIn("600 mm", report["prompt"])
        self.power.return_value = False
        self.assertFalse(self.status()["calibration"]["preflight"]["power_clear"])
        with self.assertRaises(ValueError):
            feedback.require_idle()
        with self.assertRaises(ValueError):
            guide.command("begin", "arm")
        self.power.return_value = True
        self.assertEqual(self.stage(), "ranges")
        self.assertEqual(self.status()["calibration"]["stand"]["verified"], ["arm"])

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
        self.assertEqual(
            result["alignment"], {"tags": 65, "withheld": 9, "check_px": 1.2}
        )
        self.assertEqual(
            guide.report({"front": "replacement", "wrist": "wrist"})["step"], "paper"
        )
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

    def test_auto_offer_camera_after_arm_only_draft_without_losing_review(self):
        with guide.edit() as state:
            state["saved"]["front"] = {"source": "front"}
        self.sign("electrical")
        for target in q.TARGETS:
            self.take(target)
        self.sign("review")
        self.assertFalse(guide.load()["todo"])
        status = self.status()["calibration"]
        self.assertEqual(
            (status["step"], status["parts"]["front"]), ("paper", "recheck")
        )
        with patch("subprocess.run") as launch:
            guide.command("scan", "front")
            launch.assert_called_once()
            with self.assertRaises(ValueError):
                guide.command("scan", "front")
            guide.command("pause", None)
            guide.command("resume", None)
            self.assertEqual(self.status()["calibration"]["step"], "paper")
            self.assertEqual(self.stage(), "reviewed")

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

    def start_visual_batch(self):
        guide.command("begin", "arm")
        guide.command("match", None)
        self.sign("electrical")
        self.assertEqual(self.status()["calibration"]["stand"]["session"], "ready")

    def test_visual_session_publishes_only_progress_and_commits_both_or_neither(self):
        self.start_visual_batch()

        def read(state, target):
            self.assertEqual(target, "arm")
            self.assertEqual(
                self.status()["calibration"]["stand"]["session"], "reference"
            )
            state["checks"]["arm"].update(
                observed=["gripper", "unexpected"], start=[2123] * 5
            )
            motors.save(state)
            report = self.status()["calibration"]["stand"]
            self.assertEqual(report["session"], "recording")
            self.assertEqual(report["verified"], [])
            self.assertEqual(report["ranges"], ["gripper"])
            self.assertNotIn("2123", json.dumps(report))
            return dict(self.fake_read(state, "ranges"), start=[2123] * 4 + [2500])

        self.read.side_effect = read
        self.take("arm")
        self.read.assert_called_once()
        state = motors.load()
        self.assertEqual(self.stage(), "left")
        self.assertEqual(state["checks"]["arm"]["ticks"], [2123] * 4 + [2500])
        self.assertEqual(state["checks"]["ranges"]["center"], [2000] * 5)
        self.assertEqual(
            self.status()["calibration"]["stand"]["verified"], ["arm", "ranges"]
        )
        state["checks"]["arm"]["ticks"][0] += 1
        motors.save(state)
        self.assertEqual(self.stage(), "hold")
        state["checks"].pop("ranges")
        motors.save(state)
        self.assertEqual(self.stage(), "hold")

    def test_single_session_rejects_partial_signoff(self):
        self.start_visual_batch()
        self.read.side_effect = lambda state, target: dict(
            self.fake_read(state, "ranges"), start=[2123] * 4 + [2500]
        )
        with self.assertRaises(ValueError):
            self.take("arm", endpoints="no")
        checks = motors.load()["checks"]
        self.assertNotIn("ranges", checks)
        self.assertNotIn("ticks", checks["arm"])
        self.assertEqual(self.stage(), "hold")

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
