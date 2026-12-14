"""Screwless front panel joint and Gemini arms."""
import json
import unittest
from _common import ROOT, HAS_CAD, manifest, validation, robot_parts


class Evidence(unittest.TestCase):
    def test_front_panel_validation_is_current(self):
        r = validation("front_panel")
        self.assertEqual(r["step_sha256"], {p["id"]: p["sha256"] for p in manifest()["parts"]})
        self.assertTrue(r["passed_joint"])
        self.assertEqual(r["failed"], 0)
        self.assertFalse(r["passed"])            # never a release
        self.assertEqual(r["visible_front_fasteners"], 0)
        names = [c["check"] for c in r["checks"]]
        self.assertEqual(sum(n.startswith("panel swing ") for n in names), 50)
        self.assertIn("negative hooked tongue: 0.6mm straight outward pull", names)
        self.assertIn("negative control: keyless panel is NOT held against downward slide", names)
        self.assertGreater(r["usb_plug_failures"], 0)   # full-size plug does not clear; kept visible

    def test_gemini_validation_is_current(self):
        r = validation("gemini")
        self.assertEqual(r["step_sha256"], {p["id"]: p["sha256"] for p in manifest()["parts"]})
        self.assertTrue(r["passed_arms_and_hardware"])
        self.assertFalse(r["passed"])
        failed = [c for c in r["checks"] if not c["passed"]]
        self.assertEqual(len(failed), r["usb_plug_failures"])
        self.assertTrue(all(c["check"].startswith("usb_plug") for c in failed))
        self.assertEqual(len(r["head_clearances"]), 2)
        for entry in r["head_clearances"]:
            self.assertGreater(entry["chassis_reference_probe_mm"], 5.0)
            self.assertGreater(entry["minimum_insert_clearance_mm"], 3.8)

    def test_gemini_arms_have_no_print_findings(self):
        for side in ("left", "right"):
            record = json.loads((ROOT / f"cad/generated/print-check/gemini_bracket_{side}.json").read_text())
            self.assertEqual(record["returncode"], 0)
            self.assertEqual(record["report"]["results"][0]["findings"], [])
        panel = json.loads((ROOT / "cad/generated/print-check/body_front_panel.json").read_text())
        self.assertEqual(panel["report"]["results"][0]["findings"], [])


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = robot_parts("body_shell", "body_front_panel")
        cls.m = manifest()

    def test_front_panel_bosses_are_boxes_with_direct_m3_pilots(self):
        import datums
        from cad_shell import _boss
        from params import SHELL_ZB, front_y
        from release_step import bounds
        for x, z, height in ((sx * x, z, height)
                             for sx in (-1, 1)
                             for x, z, height in ((40., SHELL_ZB, 14.),
                                                  (datums.BRACKET_BOSS_X, datums.BRACKET_BOSS_Z, 10.))):
            with self.subTest(x=x, z=z):
                boss, bore, point = _boss('y', x, -1, z, h=height)
                self.assertAlmostEqual(boss.volume, 10 * 21 * height, places=5)
                self.assertEqual(len(boss.faces()), 6)
                self.assertAlmostEqual(bounds(boss)[1, 2], z + height)
                self.assertEqual(point, (x, front_y(SHELL_ZB) - 8))
                self.assertAlmostEqual(bounds(bore)[0, 2], z - .1)
                self.assertAlmostEqual(bounds(bore)[1, 2], z + 8.9)
                self.assertAlmostEqual(bounds(bore)[1, 0] - x, 1.25)

    def test_side_shell_bosses_keep_roof_down_ramps(self):
        import datums
        from cad_shell import _boss
        from params import SHELL_ZB
        from release_step import bounds
        for inward in (-1, 1):
            boss, _, _ = _boss('x', datums.SIDE_BOSS_Y, inward, SHELL_ZB)
            self.assertAlmostEqual(bounds(boss)[1, 2], SHELL_ZB + 14 + 18)
            self.assertAlmostEqual(boss.volume, 13 * 10 * (14 + 18 / 2), places=5)

    def test_exterior_face_is_on_the_bed(self):
        import numpy as np
        import datums
        from cad_front_panel import robot, OUTER, INNER
        from cad_common import xf, box
        from release_step import bounds
        t = np.array(next(p for p in self.m["parts"] if p["id"] == "body_front_panel")["bed_from_source"])
        exterior = xf(robot(box(-5, 5, 18, 20, OUTER-.01, OUTER)), t)
        inside = xf(robot(box(-5, 5, 18, 20, INNER, INNER+.01)), t)
        self.assertAlmostEqual(bounds(exterior)[0, 2], 0, places=5)
        self.assertGreater(bounds(inside)[0, 2], 2.38)
        self.assertLess((t[:3, :3] @ datums.CAMT[:3, 2])[2], -.999)

    def test_hook_holds_the_closed_panel_and_the_swing_releases_it(self):
        import numpy as np
        import datums
        from cad_front_panel import robot, local, swing, HALF_WIDTH, TOP, OUTER, SWING_DEG
        from cad_common import box
        from validate_liners import collision
        main, panel = self.parts["body_shell"], self.parts["body_front_panel"]
        self.assertLess(collision(main, panel), 1e-5)
        cam = np.array(datums.CAMT)
        for vector in (cam[:3, 2]*.6, -cam[:3, 2]*.3, cam[:3, 1]*.6, -cam[:3, 1]*.6, cam[:3, 0]*.6, -cam[:3, 0]*.6):
            self.assertGreater(collision(panel.translate(tuple(vector)), main), 1e-5)
        for angle in (1., 5., 12., SWING_DEG):
            self.assertLess(collision(robot(swing(local(panel), angle)), main), 1e-5)
        # No shell material beside the panel, and no hole through its upper show band.
        self.assertLess(collision(main, robot(box(-HALF_WIDTH-.2, HALF_WIDTH+.2, -60, 14, -12, 6))), 1e-5)
        band = robot(box(-HALF_WIDTH+.5, HALF_WIDTH-.5, 15, TOP-.2, OUTER-.6, OUTER-.3))
        self.assertAlmostEqual(collision(band, panel), band.volume, places=4)

    def test_keys_locate_and_shifted_keys_clash(self):
        from cad_front_panel import key_shapes, robot
        from validate_liners import collision
        for key in key_shapes():
            self.assertLess(collision(robot(key), self.parts["body_shell"]), 1e-5)
            self.assertGreater(collision(robot(key.translate((.7, 0, 0))), self.parts["body_shell"]), 1e-5)

    def test_camera_window_is_open(self):
        from cad_front_panel import robot
        from cad_common import box
        from validate_liners import collision
        self.assertLess(collision(self.parts["body_front_panel"], robot(box(-30, 30, -10, 10, .81, 3.19))), 1e-5)

    def test_camera_screw_entry_stays_within_the_orbbec_limit(self):
        import numpy as np
        from cad_gemini import CAMERA_HOLE_X, camera_screw, camera_frame
        from cad_common import xf
        from release_step import bounds
        inverse = np.linalg.inv(camera_frame())
        for x in CAMERA_HOLE_X:
            self.assertAlmostEqual(bounds(xf(camera_screw(x), inverse))[1, 2], 2.4, places=5)
            self.assertAlmostEqual(bounds(xf(camera_screw(x, 2.7, 6.2), inverse))[1, 2], 2.6, places=5)
            self.assertGreater(bounds(xf(camera_screw(x, 3., 7.), inverse))[1, 2], 3.)   # too long is caught


if __name__ == "__main__":
    unittest.main()
