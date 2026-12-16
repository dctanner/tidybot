"""Electronics deck Pi mounting, and the planning budget arithmetic."""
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
        self.assertTrue(r["passed_deck_mounting"])


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    def test_pi_holes_and_negative_cases(self):
        from cad_pi5 import PI_HOLES
        from cad_common import cyl
        from params import DECK_Z
        from validate_pi5 import pin_fits, seating_fraction
        deck = robot_parts("electronics_deck")["electronics_deck"]
        self.assertEqual(PI_HOLES, ((-51., -72.9), (-51., -23.9), (7., -72.9), (7., -23.9)))
        for x, y in PI_HOLES:
            self.assertTrue(pin_fits(deck, x, y))
            self.assertGreater(seating_fraction(deck, x, y), .99)
            self.assertFalse(pin_fits(deck, x+2, y))
            self.assertFalse(pin_fits(deck + cyl(1.41, 3, "z", (x, y, DECK_Z+5)), x, y))
            self.assertLess(seating_fraction(deck - cyl(3, 8, "z", (x, y, DECK_Z-1)), x, y), .01)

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
