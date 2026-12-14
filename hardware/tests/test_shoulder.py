"""Chassis-integrated shoulder tower (built from source)."""
import unittest
from _common import HAS_CAD

if HAS_CAD:
    import numpy as np
    import datums
    from cad_common import box, cyl, rrect_prism, xf
    from cad_custom import build_chassis
    from cad_shell import envelopes, shell_bosses, bracket_bosses, shell_boss_keepout, build_shell_parts
    from cad_shoulder import placed_vendor, servo_screw_axes, POCKET_X, CHUTE_Z0, REAR_ARCH_Z0
    from cad_vendor import load_source
    from params import FLOOR_TOP, SERVO_FLOOR_Z, SERVO_LAND_T, CABLE_BAY_X, CABLE_BAY_Y, STEM_Y
    from validate_liners import collision


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chassis = build_chassis(shell_bosses()[2], envelopes(), bracket_bosses(), shell_boss_keepout())

    def test_chassis_is_one_valid_solid(self):
        self.assertTrue(self.chassis.is_valid)
        self.assertEqual(len(self.chassis.solids()), 1)

    def test_servo_pocket_has_015_mm_clearance_on_each_side(self):
        servo = placed_vendor("STS3215_03a", "sts3215_03a_v1", "shoulder_link", datums.T_ZERO)
        # Bracket first contact with the actual case, not the pocket parameters.
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            with self.subTest(direction=(dx, dy)):
                self.assertLess(collision(self.chassis, servo.translate((.14 * dx, .14 * dy, 0))), 1e-5)
                self.assertGreater(collision(self.chassis, servo.translate((.16 * dx, .16 * dy, 0))), 1e-5)

    def test_shoulder_tower_clears_servo_and_upper_arm(self):
        chassis = self.chassis
        origin = next(o for o, f in datums.U.links["shoulder_link"] if f.endswith("sts3215_03a_v1.stl"))
        servo = xf(load_source("STS3215_03a"), datums.T_ZERO["shoulder_link"] @ origin)
        self.assertLess(collision(chassis, servo), 1e-5)
        for lift in (1, 4, 10, 20, 30):
            self.assertLess(collision(chassis, servo.translate((0, 0, lift))), 1e-5)
        for angle in np.linspace(*datums.LIFT_RANGE, 5):
            pose = datums.U.fk({"shoulder_lift": angle}, base=datums.BASE)
            arm = placed_vendor("Upper_arm_SO101", "upper_arm_so101_v1", "upper_arm_link", pose)
            self.assertLess(collision(arm, chassis), 1e-5)
            self.assertGreater(arm.distance_to(chassis), 2.4)

    def test_shell_lowers_cleanly_over_chassis_and_servo(self):
        chassis = self.chassis
        shell = build_shell_parts()["body_shell"]
        origin = next(o for o, f in datums.U.links["shoulder_link"] if f.endswith("sts3215_03a_v1.stl"))
        servo = xf(load_source("STS3215_03a"), datums.T_ZERO["shoulder_link"] @ origin)
        for h in range(0, 66, 5):
            lifted = shell.translate((0, 0, h))
            self.assertLess(collision(lifted, chassis), 1e-5)
            self.assertLess(collision(lifted, servo), 1e-5)

    def test_cable_path_is_open_from_connector_bay_to_rear_arch(self):
        chassis = self.chassis
        bx0, bx1 = CABLE_BAY_X
        by0, by1 = CABLE_BAY_Y
        bay = rrect_prism(bx0 + .2, bx1 - .2, by0 + .2, by1 - .2, 2.0, SERVO_FLOOR_Z, 120)
        self.assertLess(collision(bay, chassis), 1e-5)
        arch = box(-10.0, 10.0, STEM_Y[0] - 1.0, STEM_Y[0] + 6.0, REAR_ARCH_Z0 + .5, REAR_ARCH_Z0 + 11.5)
        self.assertLess(collision(arch, chassis), 1e-5)
        stem_cav = rrect_prism(-12.5, 12.5, STEM_Y[0] + 4.0, STEM_Y[1] - 4.0, 3.0, FLOOR_TOP + 1.0, CHUTE_Z0 - .5)
        self.assertLess(collision(stem_cav, chassis), 1e-5)

    def test_internal_cavity_has_no_flat_ceiling(self):
        chassis = self.chassis
        flat = 0.0
        for face in chassis.faces():
            c = face.center()
            if not (FLOOR_TOP + 0.5 < c.Z < SERVO_FLOOR_Z - 0.1 and abs(c.X) < 30 and -5 < c.Y < 34):
                continue
            try:
                normal = face.normal_at(c)
            except Exception:
                continue
            if normal.Z < -0.75:
                flat += face.area
        self.assertLess(flat, 1e-3)

    def test_servo_screws_are_reachable_with_stock_clamp_lands(self):
        chassis = self.chassis
        origin = next(o for o, f in datums.U.links["shoulder_link"] if f.endswith("sts3215_03a_v1.stl"))
        servo = xf(load_source("STS3215_03a"), datums.T_ZERO["shoulder_link"] @ origin)
        x0, x1 = datums.INSERT_PLAN[:2]
        axes = servo_screw_axes()
        self.assertEqual(len(axes), 4)
        for side, y, z in axes:
            with self.subTest(side=side, y=round(y, 1)):
                a_land = POCKET_X[0] - SERVO_LAND_T + .05 if side < 0 else POCKET_X[1] + .05
                land = cyl(1.9, SERVO_LAND_T - .1, "x", (a_land, y, z)) - cyl(1.15, SERVO_LAND_T - .1, "x", (a_land, y, z))
                self.assertGreater(collision(land, chassis), land.volume * 0.85)
                a_shank = POCKET_X[0] - SERVO_LAND_T - .5 if side < 0 else POCKET_X[1] - .5
                self.assertLess(collision(cyl(1.0, SERVO_LAND_T + 1.0, "x", (a_shank, y, z)), chassis), 1e-5)
                a_drv, b_drv = (x0 - 2.0, POCKET_X[0] - SERVO_LAND_T - .05) if side < 0 else (POCKET_X[1] + SERVO_LAND_T + .05, x1 + 2.0)
                self.assertLess(collision(cyl(2.0, b_drv - a_drv, "x", (a_drv, y, z)), chassis), 1e-5)
                probe = cyl(.6, 1.0, "x", ((-15.0 if side < 0 else 15.4), y, z))
                self.assertLess(collision(probe, servo), .05)

if __name__ == "__main__":
    unittest.main()
