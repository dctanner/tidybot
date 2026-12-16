"""Removable fascia, reaction stops and integral Gemini wall."""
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
        self.assertTrue(r["passed_wall_and_hardware"])
        self.assertFalse(r["passed"])
        failed = [c for c in r["checks"] if not c["passed"]]
        self.assertEqual(len(failed), r["usb_plug_failures"])
        self.assertTrue(all(c["check"].startswith("usb_plug") for c in failed))
        self.assertEqual(len(r["head_clearances"]), 2)
        for entry in r["head_clearances"]:
            self.assertGreater(entry['driver_min_mm'],1.)
            self.assertGreater(entry['head_edge_margin_mm'],2.)
        self.assertEqual(r['driver_angle_deg'],0)
        self.assertEqual(r['shelf_reach_mm'],4.)
        self.assertEqual(r['grip_mm'],3.)
        for label,count in [('flat bearing coverage',4),('shelf contact',2),
                            ('continuous head feed',2),('closed upper rim',2),
                            ('negative reject',4)]:
            self.assertEqual(sum(label in c['check'] for c in r['checks']),count)

    def test_camera_wall_on_chassis_and_panel_prints_cleanly(self):
        self.assertFalse(any(p['id'].startswith('gemini_bracket') for p in manifest()['parts']))
        record=json.loads((ROOT/'cad/generated/print-check/chassis.json').read_text())
        self.assertEqual(record['returncode'],0)
        # No warning in the wall region, even if the caster detent has one.
        for finding in record['report']['results'][0]['findings']:
            self.assertLess(finding['where'][1],120)
        panel = json.loads((ROOT / "cad/generated/print-check/body_front_panel.json").read_text())
        self.assertEqual(panel["report"]["results"][0]["findings"], [])


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = robot_parts("body_shell", "body_front_panel")
        cls.m = manifest()

    def test_front_clips_and_locator_seats(self):
        from cad_common import box
        from cad_locks import panel_tab,FRONT_THROW
        from validate_liners import collision
        panel = self.parts['body_front_panel']
        floor=robot_parts('chassis')['chassis']
        for sign in (-1,1):
            tab=panel_tab(sign)
            self.assertAlmostEqual(collision(panel,tab),tab.volume,places=4)
            self.assertLess(collision(tab,floor),1e-5)
            for delta in [(0,.05,0),(.05,0,0),(0,0,.05)]:
                self.assertGreater(collision(tab.translate(delta),floor),.01)
            self.assertLess(collision(panel_tab(sign,FRONT_THROW),floor),1e-5)
            stop=box(*sorted((sign*61,sign*68)),55,60,23,27)
            self.assertAlmostEqual(collision(stop,self.parts['body_shell']),stop.volume,places=4)
            self.assertGreater(collision(stop.translate((0,-.05,0)),floor),1)

    def test_side_shell_bosses_keep_roof_down_ramps(self):
        import datums
        from cad_shell import _boss
        from params import FLOOR_TOP
        from release_step import bounds
        for inward in (-1, 1):
            boss, _ = _boss('x', datums.SIDE_BOSS_Y, inward, FLOOR_TOP)
            self.assertAlmostEqual(bounds(boss)[1, 2], FLOOR_TOP + 14 + 18)
            self.assertAlmostEqual(boss.volume, 9.5 * 10 * (14 + 18 / 2), places=5)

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
            self.assertAlmostEqual(bounds(xf(camera_screw(x), inverse))[1, 2], 3., places=5)
            self.assertGreater(bounds(xf(camera_screw(x, 2.7, 6.2), inverse))[1, 2], 3.)
            self.assertGreater(bounds(xf(camera_screw(x, 3., 7.), inverse))[1, 2], 3.)   # too long is caught

    def test_separate_ears_lip_and_straight_tool_lanes(self):
        import numpy as np
        from cad_common import box, cyl, xf
        from cad_gemini import camera_frame
        from validate_liners import collision
        chassis=robot_parts('chassis')['chassis']
        t=camera_frame()
        for x in (-22.5,22.5):
            # The head passes beside the tower and stops on the rear plane.
            feed=xf(cyl(3.,100,at=(x,0,-103.05)),t)
            self.assertLess(collision(feed,chassis),1e-5)
            self.assertGreater(collision(feed.translate(tuple(t[:3,2]*.2)),chassis),1.)
            # A round bore must block motion in *all* four directions.
            for dx,dy in ((0,.4),(0,-.4),(.4,0),(-.4,0)):
                shank=xf(cyl(1.5,2.9,at=(x+dx,dy,-2.95)),t)
                self.assertGreater(collision(shank,chassis),.5)
        for half,reach in [(8,3.25),(2,3.95)]:
            shelf=xf(box(-half,half,-12.6,-12.5,.01,reach),t)
            self.assertAlmostEqual(collision(shelf,chassis),shelf.volume,places=4)
        self.assertLess(collision(xf(box(-29,29,-12.6,-12.51,4.02,12),t),chassis),1e-5)
        self.assertLess(collision(xf(box(-29,29,-23,-12.51,4.4,12),t),chassis),1e-5)
        centre=xf(box(-10,10,-10,5,-.4,0),t)
        self.assertLess(collision(centre,chassis),1e-5)
        # Two coplanar lands, one complete hole per ear.
        plate=xf(chassis,np.linalg.inv(t))
        contacts=[f for f in plate.faces() if abs(f.center().Z)<1e-5
                  and f.normal_at(f.center()).Z>.999 and f.area>100]
        self.assertEqual(len(contacts),2)
        for contact in contacts:
            self.assertAlmostEqual(contact.area,148.38,delta=.1)
            self.assertEqual(len(contact.inner_wires()),1)


if __name__ == "__main__":
    unittest.main()
