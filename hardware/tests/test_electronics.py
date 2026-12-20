"""Direct Pi mounting and planning budget arithmetic."""
import unittest
from _common import HAS_CAD, validation, robot_parts
from budget import MASS_G, PACK_WH, SCENARIOS, power_budget, report


class Budget(unittest.TestCase):
    def test_energy_and_runtime(self):
        self.assertAlmostEqual(PACK_WH, 24.42)
        result = power_budget(SCENARIOS["planning"])
        self.assertAlmostEqual(result["battery_W"], result["five_v_W"] / .9 + 13 + 1 + .5)
        self.assertEqual(MASS_G["two_ddsm210_hubs_with_tyres"][1], 2 * 260)
        self.assertEqual(report()["ddsm210_pair_locked_limit_at_14V4_A"], 6)
        self.assertAlmostEqual(result["runtime_min"], 60 * 24.42 * .85 / result["battery_W"])
        self.assertLess(power_budget(SCENARIOS["stress_allowance"])["runtime_min"], result["runtime_min"])

    def test_hub_adds_only_its_own_load(self):
        bare = power_budget(SCENARIOS["planning"])
        hub = power_budget(SCENARIOS["planning"], hub_w=1)
        self.assertAlmostEqual(hub["battery_W"] - bare["battery_W"], 1 / .9)

    def test_mass_bounds_and_usb_limit_are_visible(self):
        r = report()
        for low, planning, high in MASS_G.values():
            self.assertLessEqual(low, planning)
            self.assertLessEqual(planning, high)
        self.assertEqual(r["mass_g"]["planning"], sum(v[1] for v in MASS_G.values()))
        self.assertGreater(r["direct_USB_required_A"], r["pi5_USB_limit_A"])

    def test_print_mass_follows_the_current_cad_volume(self):
        import json
        from _common import MANIFEST
        from budget import CUSTOM_PRINT_VOLUME_CM3, PETG_G_PER_CM3
        volume = sum(p["volume_mm3"] for p in json.loads(MANIFEST.read_text())["parts"] if p["source_frame"] == "robot") / 1000
        self.assertAlmostEqual(volume, CUSTOM_PRINT_VOLUME_CM3, delta=.5)
        self.assertAlmostEqual(MASS_G["custom_prints"][2], volume * PETG_G_PER_CM3, delta=1.5)


class Evidence(unittest.TestCase):
    def test_stack_is_reported_not_verified(self):
        r = validation("pi5")
        self.assertFalse(r["passed"])
        self.assertEqual(r["stack_status"], "NOT VERIFIED")
        self.assertTrue(r["passed_bracket_mounting"])
        self.assertTrue(all(check["passed"] for check in r["checks"]))


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    def test_pi_holes_and_negative_cases(self):
        from cad_pi5 import PI_HOLES, PI_SEAT
        from cad_common import cyl
        from validate_liners import collision
        from cad_hat_mount import TIE, BEARING, TIE_DRILL, hardware, bottom_fixing
        floor = robot_parts("chassis")["chassis"]
        self.assertEqual(PI_HOLES, ((-51., -72.9), (-51., -23.9), (7., -72.9), (7., -23.9)))
        bought=hardware()
        self.assertFalse(any('insert' in k for k in bought))
        for i,(x,y) in enumerate((*PI_HOLES,TIE),1):
            if i==5:
                z,depth,r=BEARING,TIE_DRILL,1.25
            else:
                underside,seat,length=bottom_fixing(x,y)
                z,depth,r=PI_SEAT,PI_SEAT-seat,1.45
                bolt=bought[f'pi_screw_{i}']
                self.assertEqual(length,6.)
                self.assertAlmostEqual(seat,PI_SEAT-1.6,places=5)
                self.assertAlmostEqual(bolt.bounding_box().min.Z-underside,6.3 if i==3 else 13.3,places=5)
                self.assertLess(collision(floor,bolt),1e-5)
                self.assertGreater(collision(floor,bolt.translate((0,0,.1))),.5)
                post=bought[f'brass_lower_{i}']
                self.assertAlmostEqual(post.bounding_box().size.Z,20.)
                for end in (0.,14.):
                    probe=cyl(1.24,6.,at=(x,y,post.bounding_box().min.Z+end))
                    self.assertLess(collision(post,probe),1e-5)
            bore = cyl(r-.01,depth,at=(x,y,z-depth))
            self.assertLess(collision(floor,bore),1e-5)
            self.assertGreater(collision(floor,bore.translate((.2,0,0))),.5)
            if i==5:
                # The 0.1 mm probe must encounter solid stock over its full area.
                from math import pi
                self.assertAlmostEqual(collision(floor,bore.translate((0,0,-.1))),pi*(r-.01)**2*.1,places=4)
            thickness=4. if i==5 else 1.6
            land = cyl(2.49,thickness,at=(x,y,z-thickness))-cyl(r+.01,thickness,at=(x,y,z-thickness))
            self.assertAlmostEqual(collision(floor,land),land.volume,places=4)

    def test_stack_transforms_need_measured_heights(self):
        import numpy as np
        from cad_pi5 import normal_stack_transforms, stack_transforms, PI_HOLES
        with self.assertRaises(ValueError):
            normal_stack_transforms()
        with self.assertRaises(ValueError):
            normal_stack_transforms(pi_seating_z=100, kit_gap=float("nan"))
        pi, hat = normal_stack_transforms(pi_seating_z=100, kit_gap=30)   # arbitrary numbers, not a kit dimension
        for t in (pi, hat):
            np.testing.assert_allclose(t[:3, :3].T @ t[:3, :3], np.eye(3))
            self.assertAlmostEqual(np.linalg.det(t[:3, :3]), 1)
        for x, y in ((3.5, 3.5), (3.5, 52.5), (61.5, 3.5), (61.5, 52.5)):
            self.assertIn(tuple((stack_transforms()['pi5'] @ np.array([x, y, 0, 1]))[:2].round(6)), PI_HOLES)


if __name__ == "__main__":
    unittest.main()
