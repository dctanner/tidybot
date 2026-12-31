import importlib.util
import time
import unittest
from unittest.mock import Mock, patch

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
    def test_one_session_in_any_order_with_open_gripper_and_noncentral_reference(self):
        start = [1801, 1902, 2103, 2204, 2505]
        r = jr.Recorder(start, from_pose=True)
        for index in (4, 2, 3, 0, 1):
            for offset in (-150, -150, 0, 0, 79, 79, 0, 0):
                sample = start.copy()
                sample[index] += min(0, offset) if index == 4 else offset
                r.add(sample)
            if index != 1:
                self.assertFalse(jr.complete(r.row))
        self.assertEqual(r.row["start"], start)
        self.assertEqual(r.row["low"], [1651, 1752, 1953, 2054, 2355])
        self.assertEqual(r.row["high"], [1880, 1981, 2182, 2283, 2505])
        self.assertEqual(r.row["center"], [1765, 1866, 2067, 2168, 2430])
        self.assertTrue(jr.complete(r.row))
        self.assertFalse(jr.complete(dict(r.row, center=start)))
        self.assertFalse(jr.complete(dict(r.row, start=[4095] * 5)))
        r.add([v + 220 for v in start])
        r.add(start)
        r.add(start)
        self.assertEqual(r.row["high"][-1], start[-1])
        with self.assertRaises(ValueError):
            r.add([1] * 5)

    @unittest.skipUnless(
        importlib.util.find_spec("lerobot"), "optional LeRobot workstation"
    )
    def test_clean_single_session_matches_lerobot_record_ranges_of_motion(self):
        from lerobot.motors import SerialMotorsBus

        # Mock only the bus and Enter key. Run the pinned range loop itself,
        # not record_calibration (which configures and writes to devices).
        frames = [[v, v + 55, 4095 - v, v - 250, min(v, 2000)] for v, *_ in trace()]
        bus = Mock(spec=SerialMotorsBus)
        bus._get_motors_list.return_value = list(motors.ARM)
        bus.sync_read.side_effect = [
            dict(zip(motors.ARM, row, strict=True)) for row in frames
        ]
        with (
            patch(
                "lerobot.motors.motors_bus.enter_pressed",
                side_effect=[False] * (len(frames) - 2) + [True],
            ),
            patch("time.sleep"),
        ):
            lo, hi = SerialMotorsBus.record_ranges_of_motion(bus, display_values=False)
        bus.write.assert_not_called()
        bus.connect.assert_not_called()
        recorder = jr.Recorder(frames[0], from_pose=True)
        for row in frames[1:]:
            recorder.add(row)
        self.assertTrue(jr.complete(recorder.row))
        self.assertEqual(recorder.row["low"], [lo[key] for key in motors.ARM])
        self.assertEqual(recorder.row["high"], [hi[key] for key in motors.ARM])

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

    def test_combined_capture_uses_one_connection_and_keeps_first_reading(self):
        from astra_amp import servo_feedback

        data = list(trace())
        for row in data:
            row[4] = min(row[4], 2000)
        start = [2123] * 4 + [2000]
        state = {
            "electrical": {"single_session": True},
            "arm": "A",
            "checks": {"arm": {}},
        }
        with (
            patch.dict("sys.modules", {"serial": object()}),
            patch.object(servo_feedback, "open_bus") as bus,
            patch("os.fstat") as stat,
            patch.object(
                fb, "arm_feedback", side_effect=[{"ticks": start}, {"ticks": data[-1]}]
            ),
            patch.object(fb, "require_bound", return_value={"A": 1, "B": 2}),
            patch.object(fb, "require_idle"),
            patch.object(motors, "power_clear", return_value=True),
            patch.object(motors, "save"),
            patch("builtins.print"),
            patch(
                "select.select",
                side_effect=[([], [], [])] * (len(data) - 1) + [([1], [], [])],
            ),
            patch("sys.stdin.readline", return_value="DONE\n"),
            patch.object(servo_feedback, "read_ticks", side_effect=data),
        ):
            stat.return_value.st_rdev = 1
            row = fb.read_once(state, "arm")
            bus.assert_called_once()
            self.assertTrue(jr.complete(row))
            self.assertEqual(row["start"], start)
            self.assertEqual(row["center"], [2000] * 4 + [1850])
            self.assertEqual(row["high"], [2300] * 4 + [2000])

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
            "saved": {
                "arm": {"method": "visual", "at": 1, "reference": motors.ARM_REFERENCE}
            },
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
                    "reference": motors.ARM_REFERENCE,
                    "result": "checked",
                    "isolated": True,
                    "at": now,
                },
                "ranges": dict(
                    r.row,
                    reference=motors.ARM_REFERENCE,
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
            data["electrical"]["single_session"] = True
            data["checks"]["arm"]["ticks"] = [2000] * 4 + [2300]
            data["checks"]["ranges"]["start"] = [2000] * 4 + [2300]
            single = lerobot_plan.plan(data, profile, guide)
            self.assertEqual(
                single["observed_ticks_relative_to_reference"]["gripper"],
                {"low": -600, "high": 0},
            )
            self.assertNotEqual(
                single["reference_in_prior_units"][5],
                result["reference_in_prior_units"][5],
            )
            self.assertEqual(single["observed_candidate"], result["observed_candidate"])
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
