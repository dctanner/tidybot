"""Side-standing tail bay, shell seating and roof."""
import unittest
from _common import HAS_CAD, manifest, validation, robot_parts


class Evidence(unittest.TestCase):
    def test_switch_fit_and_clearances(self):
        r = validation('rear_controls')
        self.assertEqual(r['step_sha256'], {p['id']:p['sha256'] for p in manifest()['parts']})
        self.assertTrue(r['passed'], r['failures'])

    def test_pack_service_validation_is_current(self):
        r = validation('hatch')
        self.assertEqual(r['step_sha256'], {p['id']:p['sha256'] for p in manifest()['parts']})
        self.assertTrue(r['passed_geometry'])
        self.assertFalse(r['physical_release'])
        self.assertEqual(r['withdrawal'], '+Y')
        self.assertEqual(r['service_cover'], 'body_front_panel')
        self.assertGreater(r['withdrawal_to_shell_mm'], .25)
        checks = {c['check']:c['ok'] for c in r['checks']}
        for name in ('wrapped pack withdrawal/chassis', 'wrapped pack withdrawal/body_shell',
                     'XT60 withdrawal/body_shell', 'balance withdrawal/body_shell',
                     'vertical shell descent/input', 'connectors ahead of battery',
                     'battery centre between tyres',
                     'input clears pack against -X fence', 'closed panel blocks pack withdrawal',
                     'panel pads stop outward motion', 'hatch retains inboard pack',
                     'continuous bare floor under entire pack'):
            self.assertTrue(checks[name], name)


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shell = robot_parts("body_shell")["body_shell"]

    def test_tail_cradle_and_straight_service(self):
        from cad_hatch import pack, keeper, pack_sweep, caster_fastener_allowance
        from release_step import bounds
        from validate_liners import collision
        parts = robot_parts('body_front_panel', 'chassis')
        floor = parts['chassis']
        cover = parts['body_front_panel']
        cell = pack()
        self.assertEqual(tuple(round(v,3) for v in cell.bounding_box().size), (100.,21.,46.))
        self.assertGreaterEqual(bounds(cell)[0,1], 49.5)
        self.assertAlmostEqual(cell.distance_to(floor), 0., places=5)
        travel = pack_sweep()
        for obstruction in (floor, self.shell, *caster_fastener_allowance()):
            self.assertLess(collision(obstruction, travel), 1e-5)
        self.assertGreater(collision(cover, travel), 10.)
        self.assertLess(collision(keeper(), cell), 1e-5)
        self.assertLess(collision(cell, floor), 1e-5)
        for delta in ((-1,0,0), (1,0,0), (0,-1,0), (0,0,-.1)):
            self.assertGreater(collision(cell.translate(delta), floor), 1.)
        self.assertGreater(collision(cell.translate((0,0,2.5)), cover), 1.)
        self.assertGreater(collision(cell.translate((0,1.2,0)), cover), 1.)

    def test_common_hem_covers_the_floor_and_clears_the_nose_on_descent(self):
        from cad_common import box
        from release_step import bounds
        from validate_liners import collision
        parts=robot_parts('body_front_panel','chassis')
        hem=bounds(parts['body_front_panel'])[0,2]
        self.assertAlmostEqual(hem,17.8727536,places=5)
        self.assertAlmostEqual(bounds(self.shell)[0,2],hem,places=5)
        floor=parts['chassis']
        self.assertGreater(bounds(floor)[0,2]-hem,2.)
        for side in (-1,1):
            x=side*82.8
            strip=box(x-.8,x+.8,-55,34,hem+.01,23.)
            self.assertAlmostEqual(collision(strip,self.shell),strip.volume,places=3)
        # Isolate the rigid front corners from the flexible side locks.
        nose=self.shell & box(-86,86,40,84,hem-.1,23.)
        for dz in (0,1,2,3,4,4.5,5,5.15):
            self.assertLess(collision(nose.translate((0,0,dz)),floor),1e-5)

    def test_lowered_roof_meets_fixed_tower(self):
        from cad_common import box
        from cad_shell import envelopes, shoulder_opening
        from params import roof_z
        from validate_liners import collision
        from release_step import bounds
        chassis=robot_parts('chassis')['chassis']
        self.assertAlmostEqual(bounds(chassis)[1,2],121.95,places=5)
        self.assertAlmostEqual(bounds(self.shell)[1,2],122.5,places=5)
        # The roof itself surrounds the tower without a collar or recess.
        outer,inner,_=envelopes()
        region=box(-44,44,-16,42,93,135)
        original=((outer-inner)&region)-shoulder_opening()
        actual=self.shell&region
        self.assertAlmostEqual(collision(original,actual),original.volume,places=3)
        self.assertAlmostEqual(collision(actual,outer),actual.volume,places=3)
        for x,y,dx,dy in [(21.3,14.,1,0),(-20.4,23.,-1,0),(0,29.7,0,1),(0,-1.7,0,-1)]:
            for dz,offset,material in [(-.1,.41,False),(-.1,.49,True),(.1,.49,False)]:
                a,b=-x-dx*offset,18-y-dy*offset
                top=roof_z(b)
                probe=box(a-.02,a+.02,b-.02,b+.02,top+dz-.04,top+dz+.04)
                self.assertAlmostEqual(collision(probe,self.shell)/probe.volume,float(material),places=4)
                if dz<0:
                    low=probe.translate((0,0,121.5-top))
                    self.assertAlmostEqual(collision(low,self.shell)/low.volume,float(material),places=4)
        self.assertLess(collision(box(20.5,24.8,3,14,118,130),self.shell),1e-5)
        for x,y in [(29.,4.),(-29.,4.),(37.,4.),(-38.,4.)]:
            pad=box(x-1,x+1,y-1,y+1,roof_z(y)-2,roof_z(y)-.3)
            self.assertAlmostEqual(collision(pad,self.shell),pad.volume,places=4)

    def test_upper_arm_operational_clearance_at_lowered_seat(self):
        import math
        import datums
        from cad_shoulder import placed_vendor
        from validate_liners import collision
        # Only the physical working range is requested; do not exercise the
        # servo outside its configured limits.
        for angle in range(-25,46,5):
            pose=datums.U.fk({'shoulder_lift':math.radians(angle)},base=datums.BASE)
            arm=placed_vendor('Upper_arm_SO101','upper_arm_so101_v1','upper_arm_link',pose)
            with self.subTest(degrees=angle):
                self.assertLess(collision(arm,self.shell),1e-5)
                self.assertGreater(arm.distance_to(self.shell),1.)

    def test_level_camera_and_clear_aperture(self):
        import numpy as np
        from cad_common import box
        from cad_custom import camera_envelope
        from datums import CAMT
        from release_step import bounds
        from validate_liners import collision
        np.testing.assert_allclose(CAMT[:3,2],[0,-1,0],atol=1e-10)
        np.testing.assert_allclose(CAMT[:3,3],[0,-79.5,99.7])
        camera = camera_envelope()
        np.testing.assert_allclose(bounds(camera)[:,2],[87.2,112.2],atol=1e-5)
        self.assertLess(collision(box(-45,45,-86,-79.5,87.2,112.2),self.shell),1e-5)
        self.assertLess(collision(camera,self.shell),1e-5)
        self.assertAlmostEqual(bounds(self.shell)[1,2]-2.4-bounds(camera)[1,2],7.9,places=4)

    def test_camera_wall_and_roof_are_unvented(self):
        from cad_common import box, cyl, xf
        from datums import P2R
        from validate_liners import collision
        from validate_step import overlap
        web = box(-60,60,-83.9,-81.7,20,81)
        self.assertLess(abs(web.volume-overlap(web, self.shell)), 1e-5)
        roof = xf(box(-14, 14, 31, 59, .1, 2.3), P2R())
        self.assertLess(abs(roof.volume-overlap(roof, self.shell)), 1e-5)


if __name__ == "__main__":
    unittest.main()
