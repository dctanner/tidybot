"""Chassis-integrated shoulder tower (built from source)."""
import unittest
from _common import HAS_CAD, brace_crown

if HAS_CAD:
    import numpy as np
    import datums
    from cad_common import box, cyl, rrect_prism
    from cad_custom import build_chassis
    from cad_shell import envelopes, build_shell_parts
    from cad_shoulder import placed_vendor, servo_screw_axes, POCKET_X, POCKET_Y, tower_to_robot, shoulder_tower_features
    from params import FLOOR_TOP, SERVO_FLOOR_Z, SERVO_LAND_T, STEM_Y, TOWER_BELT_Z
    from validate_liners import collision
    from validate_step import arm_chassis_gap


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chassis = build_chassis(envelopes())
        cls.shell = build_shell_parts()["body_shell"]
        cls.servo = placed_vendor("STS3215_03a", "sts3215_03a_v1", "shoulder_link", datums.T_ZERO)

    def test_axis_height_and_forward_direction(self):
        self.assertAlmostEqual(datums.LIFT[1], 4.)
        self.assertAlmostEqual(datums.LIFT[2], 139.2, places=3)
        self.assertLess(datums.T_ZERO["gripper_link"][1, 3], 0.)
        tower, _ = shoulder_tower_features()
        self.assertAlmostEqual(tower.bounding_box().min.Y, -14.5, places=4)

    def test_chassis_is_one_valid_solid(self):
        self.assertTrue(self.chassis.is_valid)
        self.assertEqual(len(self.chassis.solids()), 1)

    def test_hollow_stem_and_blended_foot(self):
        # The R4 root blends into a 2 mm wall below the lower opening.
        for sign in (-1, 1):
            for x, z, solid in [(19.9,28,False),(20.1,28,True),(21.9,28,True),
                                (22.1,28,False),(23.,24,True),(23.5,24,False),
                                (27.,24,False)]:
                self.assertEqual(self.chassis.is_inside((sign*x,4,z)),solid)
        # Isolate the original tower including its R4 blend, not the four
        # reinforcing webs which now also cross this measurement box.
        from unittest.mock import patch
        with patch('cad_custom.wheel_braces',return_value=()):
            bare=build_chassis(envelopes())
        tower=bare & box(-27,27,-19,28.5,FLOOR_TOP,130)
        self.assertLess(tower.volume,42500)
        self.assertGreater(self.chassis.volume-bare.volume,10000)

    def test_servo_frame_ends_at_case(self):
        for x in (-7,7):
            self.assertLess(collision(box(x-2,x+2,-16,23,110.45,112.45),self.chassis),1e-5)
        # Full lower seat and central bridge. No side extensions at the roof.
        for y in (-11.,17.):
            for x0,x1,z0,z1 in [(-11,11,104.45,106.45),(-1.,1.,106.45,118.45)]:
                strip=box(x0,x1,y,y+2.,z0,z1)
                self.assertAlmostEqual(collision(strip,self.chassis),strip.volume,places=4)
        rib=box(-21.29,-18.31,-3,11,104.45,118.45)
        self.assertAlmostEqual(collision(rib,self.chassis),rib.volume,places=4)
        for x0,x1 in [(-36,-21.31),(20.41,36)]:
            self.assertLess(collision(box(x0,x1,-18,24,SERVO_FLOOR_Z,118),self.chassis),1e-5)

    def test_cross_braces_and_unperforated_servo_seat(self):
        # Check both tiers, with independent front and rear windows.
        for y,z in [(4,32),(-3,43),(11,43),(4,54),(-3,70),(11,70),(4,79)]:
            self.assertLess(collision(self.chassis,box(-25,25,y-.8,y+.8,z-.8,z+.8)),1e-5)
        for x,z in [(0,32),(-7,42),(7,42),(0,56),(-7,70),(7,70)]:
            self.assertLess(collision(self.chassis,box(x-.4,x+.4,12,28,z-.4,z+.4)),1e-5)
        for x,z in [(0,32),(-7,39.5),(7,39.5)]:
            self.assertLess(collision(self.chassis,box(x-.4,x+.4,-18,-8,z-.4,z+.4)),1e-5)
        for sign in (-1,1):
            for z in (36,40,43,46,50):
                x=sign*(21.-(z-31)*3.45/32)
                for direction in (-1,1):
                    self.assertTrue(self.chassis.is_inside((x,4+direction*(z-43)*.82,z)))
        seat=box(-16,15,-8,16,SERVO_FLOOR_Z-2.45,SERVO_FLOOR_Z-.01)
        self.assertAlmostEqual(collision(seat,self.chassis),seat.volume,places=3)

    def test_lowered_pocket_dimensions(self):
        self.assertAlmostEqual(SERVO_FLOOR_Z, 103.9)
        self.assertAlmostEqual(datums.HOUSING_Z[1] - SERVO_FLOOR_Z, 18.05)
        self.assertAlmostEqual(POCKET_X[1] - POCKET_X[0], 31.6)
        self.assertAlmostEqual(POCKET_Y[1] - POCKET_Y[0], 24.6)
        gauge = tower_to_robot(box(*POCKET_X, *POCKET_Y, 103.9, 118.95))
        self.assertLess(collision(self.chassis,gauge),1e-5)
        for shift in ((.02,0,0),(-.02,0,0),(0,.02,0),(0,-.02,0),(0,0,-.02)):
            self.assertGreater(collision(self.chassis, gauge.translate(shift)), .1)

    def test_servo_interference_only_at_four_pocket_walls(self):
        # The tight seat is intentionally NOT a slip fit. Limit interference
        # to the 0.10 mm wall band plus 1 micron for vendor STEP alignment.
        servo = self.servo
        self.assertAlmostEqual(servo.bounding_box().min.Z - SERVO_FLOOR_Z, .10, places=2)
        band = tower_to_robot(box(-15.161,16.641,1.599,26.401,103.9,121.951)
                              - box(*POCKET_X,*POCKET_Y,103.,123.))
        previous = float('inf')
        for lift in (0, 1, 4, 10):
            overlap = self.chassis & servo.translate((0, 0, lift))
            self.assertGreater(overlap.volume, 0.)
            self.assertLess(overlap.volume, previous)
            self.assertAlmostEqual(collision(overlap,band),overlap.volume,places=4)
            if lift==0:
                bb=overlap.bounding_box()
                for actual,target in zip((bb.min.X,bb.max.X,bb.min.Y,bb.max.Y),(-16.64,15.16,-8.4,16.4)):
                    self.assertAlmostEqual(actual,target,delta=.001)
            previous=overlap.volume
        for lift in (20, 30):
            self.assertLess(collision(self.chassis,servo.translate((0,0,lift))),1e-5)

    def test_shoulder_tower_clears_upper_arm(self):
        chassis = self.chassis
        for angle in np.linspace(*datums.LIFT_RANGE, 7):
            pose = datums.U.fk({"shoulder_lift": angle}, base=datums.BASE)
            arm = placed_vendor("Upper_arm_SO101", "upper_arm_so101_v1", "upper_arm_link", pose)
            self.assertLess(collision(arm, chassis), 1e-5)
            self.assertGreater(arm_chassis_gap(arm,chassis), 2.4)
            self.assertLess(collision(arm, self.shell), 1e-5)
            self.assertGreater(arm.distance_to(self.shell), 1.)

    def test_shell_lowers_cleanly_over_chassis_and_servo(self):
        chassis = self.chassis
        shell = self.shell
        servo = self.servo
        for h in range(0, 66, 5):
            lifted = shell.translate((0, 0, h))
            self.assertLess(collision(lifted, chassis), 1e-5)
            self.assertLess(collision(lifted, servo), 1e-5)

    def test_side_loading_notch_and_hollow_stem(self):
        chassis = self.chassis
        self.assertLess(collision(box(17.,38,.95,7.05,114.96,130),chassis),1e-5)
        self.assertLess(collision(box(15,24,-5.3,13.3,121.96,130),chassis),1e-5)
        self.assertLess(collision(box(20.5,24.8,3,14,118,130),self.shell),1e-5)
        for y in [.8,7.2]:
            self.assertTrue(chassis.is_inside((19.5,y,117.45)))
        self.assertTrue(chassis.is_inside((19.5,4,114.94)))
        stem_cav = tower_to_robot(rrect_prism(-12.5, 12.5, STEM_Y[0] + 4.0, STEM_Y[1] - 4.0, 3.0, FLOOR_TOP + 1.0, TOWER_BELT_Z - .5))
        self.assertLess(collision(stem_cav, chassis), 1e-5)

    def test_internal_cavity_has_no_flat_ceiling(self):
        chassis = self.chassis
        flat = 0.0
        for face in chassis.faces():
            c = face.center()
            if not (FLOOR_TOP + 0.5 < c.Z < SERVO_FLOOR_Z - 0.1 and abs(c.X) < 27 and -19 < c.Y < 28.5):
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
        servo = self.servo
        axes = servo_screw_axes()
        self.assertEqual(len(axes), 4)
        for side, y, z in axes:
            with self.subTest(side=side, y=round(y, 1)):
                a_land = POCKET_X[0] - SERVO_LAND_T + .05 if side < 0 else POCKET_X[1] + .05
                land = cyl(1.9, SERVO_LAND_T - .1, "x", (a_land, y, z)) - cyl(1.15, SERVO_LAND_T - .1, "x", (a_land, y, z))
                self.assertGreater(collision(tower_to_robot(land), chassis), land.volume * 0.85)
                a_shank = POCKET_X[0] - SERVO_LAND_T - .5 if side < 0 else POCKET_X[1] - .5
                shank = cyl(1.0, SERVO_LAND_T + 1.0, "x", (a_shank, y, z))
                self.assertLess(collision(tower_to_robot(shank), chassis), 1e-5)
                # Check a straight driver path from outside the bare chassis to each land.
                a_drv, b_drv = (-90., POCKET_X[0] - SERVO_LAND_T - .05) if side < 0 else (POCKET_X[1] + SERVO_LAND_T + .05, 90.)
                driver = cyl(2.0, b_drv - a_drv, "x", (a_drv, y, z))
                self.assertLess(collision(tower_to_robot(driver), chassis), 1e-5)
                probe = cyl(.6, 1.0, "x", ((-15.0 if side < 0 else 15.4), y, z))
                self.assertLess(collision(tower_to_robot(probe), servo), .05)

if __name__ == "__main__":
    unittest.main()
