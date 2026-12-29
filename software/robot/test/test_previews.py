import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import camera
from read_status import status, telemetry


class PreviewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.runtime = Path(tmp.name)
        self.robot = self.runtime / "robot.json"
        self.front = self.runtime / "tidybot-front/preview.json"
        self.wrist = self.runtime / "tidybot-wrist/preview.json"
        self.now = time.time()

    def put(self, file, age, **fields):
        telemetry.publish(
            file, dict(version=1, timestamp=self.now - age, seq=1, **fields)
        )

    def test_preview_age_and_separation(self):
        self.put(
            self.front, 0.4, front="/9j/", depth="/9j/", ticks=[1] * 5, calibrated=True
        )
        self.put(self.wrist, 0.1, wrist="/9j/")
        feed = status(self.robot, self.runtime)
        self.assertEqual(feed["timestamp"], self.now - 0.4)
        self.assertTrue(feed["front"] and feed["wrist"] and feed["depth"])
        self.assertNotIn("calibrated", feed)
        self.assertNotIn("ticks", feed)
        self.put(self.front, 1.2, front="/9j/", depth="/9j/")
        feed = status(self.robot, self.runtime)
        self.assertIn("wrist", feed)
        self.assertNotIn("depth", feed)
        self.assertNotIn("front", feed)
        self.wrist.unlink()
        self.assertEqual(status(self.robot, self.runtime)["state"], "idle")

    def test_no_substitution_for_arm_or_invalid_data(self):
        self.put(self.front, 0.1, front="/9j/")
        self.put(self.robot, 0.2, ticks=[2048] * 5)
        self.assertNotIn("front", status(self.robot, self.runtime))
        self.put(self.robot, 0.1, ticks=[-1] * 5)
        self.assertEqual(status(self.robot, self.runtime)["state"], "invalid")
        self.put(self.robot, 4, ticks=[2048] * 5)
        feed = status(self.robot, self.runtime)
        self.assertIn("front", feed)
        self.assertNotIn("ticks", feed)

    def test_clock_step_discards_one_frame_without_stopping_capture(self):
        frame = Mock(shape=(480, 640, 3))
        with (
            patch.dict("os.environ", RUNTIME_DIRECTORY=str(self.wrist.parent)),
            patch.object(camera.watch, "image", return_value="/9j/"),
            patch.object(camera.time, "time", return_value=self.now),
        ):
            for offset in (-600, 600, -0.5):
                self.assertFalse(camera.publish("wrist", self.now + offset, frame))
                self.assertFalse(self.wrist.exists())
            self.assertTrue(camera.publish("wrist", self.now, frame))
            self.assertEqual(status(self.robot, self.runtime)["wrist"], "/9j/")
