"""Chassis-integrated shoulder tower (built from source)."""
import unittest
from _common import HAS_CAD, brace_crown

if HAS_CAD:
    import numpy as np
    import datums
    from cad_common import box, cyl, rrect_prism, xf
    from cad_custom import build_chassis
    from cad_shell import envelopes, build_shell_parts
    from cad_shoulder import placed_vendor, servo_screw_axes, POCKET_X
    from cad_vendor import load_source
    from params import FLOOR_TOP, SERVO_FLOOR_Z, SERVO_LAND_T, STEM_Y, TOWER_BELT_Z
    from validate_liners import collision
    from validate_step import arm_chassis_gap


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chassis = build_chassis(envelopes())

    def test_chassis_is_one_valid_solid(self):
        self.assertTrue(self.chassis.is_valid)
        self.assertEqual(len(self.chassis.solids()), 1)

    def test_hollow_stem_and_blended_foot(self):
        # The R4 root blends into a 2 mm wall below the lower opening.
        for sign in (-1, 1):
            for x, z, solid in [(19.9,28,False),(20.1,28,True),(21.9,28,True),
                                (22.1,28,False),(23.,24,True),(23.5,24,False),
                                (27.,24,False)]:
                self.assertEqual(self.chassis.is_inside((sign*x,14,z)),solid)
        # The rear caster socket is part of the same print, but not the tower.
        tower=self.chassis & box(-36,36,-15,52,FLOOR_TOP,130)
        self.assertLess(tower.volume,42500)

    def test_servo_frame_ends_at_case(self):
        for x in (-7,7):
            self.assertLess(collision(box(x-2,x+2,-6,33,98,100),self.chassis),1e-5)
        # Full lower seat and central bridge. No side extensions at the roof.
        for y in (-1.,27.):
            for x0,x1,z0,z1 in [(-11,11,92,94),(-1.,1.,94,106)]:
                strip=box(x0,x1,y,y+2.,z0,z1)
                self.assertAlmostEqual(collision(strip,self.chassis),strip.volume,places=4)
        rib=box(18.31,21.29,7,21,92,106)
        self.assertAlmostEqual(collision(rib,self.chassis),rib.volume,places=4)
        for x0,x1 in [(-36,-20.41),(21.31,36)]:
            self.assertLess(collision(box(x0,x1,-8,34,91.45,118),self.chassis),1e-5)

    def test_cross_braces_and_unperforated_servo_seat(self):
        # Check both tiers, with independent front and rear windows.
        for y,z in [(14,32),(7,43),(21,43),(14,54),(7,70),(21,70),(14,79)]:
            self.assertLess(collision(self.chassis,box(-25,25,y-.8,y+.8,z-.8,z+.8)),1e-5)
        for x,z in [(0,32),(-7,42),(7,42),(0,56),(-7,70),(7,70)]:
            self.assertLess(collision(self.chassis,box(x-.4,x+.4,-12,6,z-.4,z+.4)),1e-5)
        for x,z in [(0,32),(-7,39.5),(7,39.5)]:
            self.assertLess(collision(self.chassis,box(x-.4,x+.4,26,49,z-.4,z+.4)),1e-5)
        for sign in (-1,1):
            for z in (36,40,43,46,50):
                x=sign*(21.-(z-31)*3.45/32)
                for direction in (-1,1):
                    self.assertTrue(self.chassis.is_inside((x,14+direction*(z-43)*.82,z)))
        seat=box(-15,16,2,26,89.,SERVO_FLOOR_Z-.01)
        self.assertAlmostEqual(collision(seat,self.chassis),seat.volume,places=3)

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
            self.assertGreater(arm_chassis_gap(arm,chassis), 2.4)

    def test_shell_lowers_cleanly_over_chassis_and_servo(self):
        chassis = self.chassis
        shell = build_shell_parts()["body_shell"]
        origin = next(o for o, f in datums.U.links["shoulder_link"] if f.endswith("sts3215_03a_v1.stl"))
        servo = xf(load_source("STS3215_03a"), datums.T_ZERO["shoulder_link"] @ origin)
        for h in range(0, 66, 5):
            lifted = shell.translate((0, 0, h))
            self.assertLess(collision(lifted, chassis), 1e-5)
            self.assertLess(collision(lifted, servo), 1e-5)

    def test_side_loading_notch_and_hollow_stem(self):
        chassis = self.chassis
        self.assertLess(collision(box(-38,-17.,10.95,17.05,102.51,120),chassis),1e-5)
        self.assertLess(collision(box(-24,-15,4.7,23.3,106.51,120),chassis),1e-5)
        for y in [10.8,17.2]:
            self.assertTrue(chassis.is_inside((-19.5,y,105)))
        self.assertTrue(chassis.is_inside((-19.5,14,102.49)))
        stem_cav = rrect_prism(-12.5, 12.5, STEM_Y[0] + 4.0, STEM_Y[1] - 4.0, 3.0, FLOOR_TOP + 1.0, TOWER_BELT_Z - .5)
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
            if normal.Z < -0.75 and not brace_crown(face,c):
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
