import importlib.util
import time
import unittest
from unittest.mock import patch

import joint_ranges as jr
import lerobot_plan
import motor_feedback as fb
import motor_setup as motors
import qualification as q


def trace():
    for value in [
        2000,
        1900,
        1800,
        1700,
        1700,
        1800,
        1900,
        2000,
        2100,
        2200,
        2300,
        2300,
        2200,
        2100,
        2000,
    ]:
        yield [value] * 5


class Ranges(unittest.TestCase):
    def test_missing_joint_wrap_noise_and_isolation(self):
        r = jr.Recorder([2000] * 5)
        for sample in trace():
            sample[3] = 2000
            r.add(sample)
        self.assertNotIn("wrist_roll", jr.coverage(r.row))
        self.assertFalse(jr.complete(r.row))
        with self.assertRaises(ValueError):
            r.add([4050] * 5)
        r = jr.Recorder([2000] * 5)
        for sample in trace():
            r.add(sample)
        self.assertEqual(jr.coverage(r.row), list(motors.ARM))
        self.assertFalse(q.valid_sample("ranges", dict(r.row, result="checked")))
        self.assertTrue(
            q.valid_sample(
                "ranges",
                dict(r.row, result="checked", isolated=True, endpoints_confirmed=True),
            )
        )

    def test_local_recording_only_reads_and_rejects_lost_torque_check(self):
        from astra_amp import servo_feedback

        data = list(trace())
        state = {"checks": {"ranges": {}}}
        with (
            patch.object(fb, "arm_feedback", return_value={"ticks": [2000] * 5}),
            patch.object(fb, "require_bound"),
            patch.object(fb, "require_idle"),
            patch.object(motors, "power_clear", return_value=True),
            patch.object(motors, "save"),
            patch("builtins.print"),
            patch(
                "select.select",
                side_effect=[([], [], [])] * (len(data) - 1) + [([1], [], [])],
            ),
            patch("sys.stdin.readline", return_value="DONE\n"),
            patch.object(servo_feedback, "read_ticks", side_effect=data) as read,
        ):
            self.assertTrue(jr.complete(fb.range_feedback(None, state)))
            read.side_effect = ValueError("torque enabled")
            with self.assertRaisesRegex(ValueError, "torque enabled"):
                fb.range_feedback(None, state)

    def test_stock_profile_rejected(self):
        with self.assertRaises(ValueError):
            lerobot_plan.plan({}, dict.fromkeys((*motors.ARM, "shoulder_pan")), {})

    @unittest.skipUnless(
        importlib.util.find_spec("lerobot"), "optional LeRobot workstation"
    )
    def test_le_robot_homing_no_device(self):
        from lerobot.motors import SerialMotorsBus

        r = jr.Recorder([2000] * 5)
        for sample in trace():
            r.add(sample)
        now = time.time()
        guide = {
            "version": 1,
            "robot": "robot",
            "saved": {"arm": {"method": "visual", "at": 1}},
        }
        data = {
            "version": 1,
            "step": "paired",
            "robot": "robot",
            "arm": "a",
            "wheels": "b",
            "candidates": ["b", "a"],
            "checks": {
                "arm": {
                    "ticks": [2000] * 5,
                    "result": "checked",
                    "isolated": True,
                    "at": now,
                },
                "ranges": dict(
                    r.row,
                    result="checked",
                    isolated=True,
                    endpoints_confirmed=True,
                    at=now,
                ),
            },
        }
        data["electrical"] = {
            "binding": q.binding(data, guide["saved"]["arm"]),
            "at": now,
            "reviewer": "reviewer",
            "reports": dict.fromkeys(q.ELECTRICAL, "reference"),
        }
        profile = {
            name: {
                "id": i,
                "drive_mode": 0,
                "homing_offset": 12,
                "range_min": 0,
                "range_max": 4095,
            }
            for i, name in enumerate(motors.ARM, 1)
        }
        with (
            patch.object(SerialMotorsBus, "connect", side_effect=AssertionError),
            patch.object(SerialMotorsBus, "write", side_effect=AssertionError),
        ):
            result = lerobot_plan.plan(data, profile, guide)
            with self.assertRaises(ValueError):
                lerobot_plan.plan(data, profile, dict(guide, robot="other"))
            with self.assertRaises(ValueError):
                lerobot_plan.plan(
                    data, dict(profile, gripper=dict(profile["gripper"], id=6)), guide
                )
            with self.assertRaises(ValueError):
                lerobot_plan.plan(
                    data,
                    dict(
                        profile,
                        wrist_roll=dict(profile["wrist_roll"], homing_offset=1900),
                    ),
                    guide,
                )
            guide["saved"]["arm"]["at"] = 2
            with self.assertRaises(ValueError):
                lerobot_plan.plan(data, profile, guide)
        self.assertFalse(result["hardware_written"])
        self.assertEqual(
            result["observed_candidate"]["wrist_roll"],
            {
                "id": 4,
                "drive_mode": 0,
                "homing_offset": -35,
                "range_min": 1747,
                "range_max": 2347,
            },
        )
