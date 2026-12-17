"""Rear wall: control tabs and notches, exhaust slots, unbroken roof."""
import unittest
from _common import HAS_CAD, manifest, validation, robot_parts


class Evidence(unittest.TestCase):
    def test_rear_controls_validation_is_current(self):
        r=validation('hatch');self.assertEqual(r['step_sha256'],{p['id']:p['sha256'] for p in manifest()['parts']})
        self.assertTrue(r['passed_geometry']);self.assertFalse(r['physical_release'])
        self.assertEqual(r['opening_mm'][0],112.)
        self.assertAlmostEqual(r['opening_mm'][1],47.6272464,places=5)
        self.assertTrue(r['open_through_bottom'])
        self.assertEqual(r['hinge_axis'],'robot X')
        self.assertEqual(r['door_open_deg'],-94.)
        self.assertGreaterEqual(r['pivot_engagement_mm'],1.5)
        travel=dict(r['relaxed_snap_interference_by_angle_deg_mm3'])
        self.assertGreater(travel[-5],1.)
        self.assertEqual(travel[0],0.)
        self.assertTrue(all(v==0 for deg,v in travel.items() if deg<=-10))
        self.assertGreater(r['open_flap_to_pack_sweep_mm'],.35)
        self.assertTrue(all(c['ok'] for c in r['checks']));self.assertGreaterEqual(r['min_hatch_to_rocker_mm'],1.)
    def test_round_keyed_rocker_and_solid_left_wall(self):
        checks={c['check']:c['ok'] for c in validation('hatch')['checks']}
        for key in ('20.2 mm round rocker gauge through shell','six o’clock anti-rotation key passes',
                    'negative: 20.3 mm oversize gauge contacts shell',
                    'negative: key at twelve o’clock hits wall','negative: former square corners now solid',
                    'negative: offset rocker contacts jamb','continuous left rear wall'):
            self.assertTrue(checks[key],key)

@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shell = robot_parts("body_shell")["body_shell"]

    def test_open_rim_and_closed_door_negative(self):
        from cad_common import box
        import cad_hatch as H
        from validate_liners import collision
        door=robot_parts('battery_hatch')['battery_hatch'];self.assertGreater(collision(door,H.pack_sweep()),10.)
        # No pull holes or release slot, including at the lower edge.
        face=box(-53,53,H.DOOR_FACE,H.DOOR_IN,20.,H.DOOR_TOP)
        self.assertAlmostEqual(collision(door,face),face.volume,places=4)
        for angle in (0,-30,-60,H.OPEN_DEG):
            self.assertLess(collision(H.door_open(door,angle),self.shell),1e-5)
        self.assertLess(collision(box(-55.8,55.8,-87,-79,18,58.8),self.shell),1e-5)

    def test_common_hem_covers_the_floor_and_clears_the_nose_on_descent(self):
        from cad_common import box
        from release_step import bounds
        from validate_liners import collision
        parts=robot_parts('body_front_panel','battery_hatch','chassis')
        hem=bounds(parts['body_front_panel'])[0,2]
        self.assertAlmostEqual(hem,17.8727536,places=5)
        self.assertAlmostEqual(bounds(parts['battery_hatch'])[0,2],hem,places=5)
        self.assertAlmostEqual(bounds(self.shell)[0,2],hem,places=5)
        floor=parts['chassis']
        self.assertGreater(bounds(floor)[0,2]-hem,2.)
        for side in (-1,1):
            x=side*82.8
            strip=box(x-.8,x+.8,-55,34,hem+.01,23.)
            self.assertAlmostEqual(collision(strip,self.shell),strip.volume,places=3)
        # Isolate the rigid front corners from the flexible side locks.
        nose=self.shell & box(-86,86,40,78,hem-.1,23.)
        for dz in (0,1,2,3,4,4.5,5,5.15):
            self.assertLess(collision(nose.translate((0,0,dz)),floor),1e-5)

    def test_original_roof_plane_and_hidden_tower_returns(self):
        from cad_common import box
        from cad_shell import envelopes, shoulder_opening
        from params import roof_z
        from validate_liners import collision
        from release_step import bounds
        chassis=robot_parts('chassis')['chassis']
        self.assertAlmostEqual(bounds(chassis)[1,2],106.5,places=5)
        # The only addition is inside the original roof, not a recess or
        # raised collar. Check the complete original skin outside the exit.
        outer,inner,_=envelopes()
        region=box(-44,44,-16,42,93,135)
        original=((outer-inner)&region)-shoulder_opening()
        actual=self.shell&region
        self.assertAlmostEqual(collision(original,actual),original.volume,places=3)
        self.assertAlmostEqual(collision(actual,outer),actual.volume,places=3)
        for x,y,dx,dy in [(21.3,14.,1,0),(-20.4,24.,-1,0),(0,29.7,0,1),(0,-1.7,0,-1)]:
            for dz,offset,material in [(-.1,.41,False),(-.1,.49,True),(.1,.49,False)]:
                a,b=x+dx*offset,y+dy*offset
                top=roof_z(b)
                probe=box(a-.02,a+.02,b-.02,b+.02,top+dz-.04,top+dz+.04)
                self.assertAlmostEqual(collision(probe,self.shell)/probe.volume,float(material),places=4)
                if dz<0:
                    low=probe.translate((0,0,106.-top))
                    self.assertAlmostEqual(collision(low,self.shell)/low.volume,float(material),places=4)
        self.assertLess(collision(box(-24.8,-20.5,4,15,110,118),self.shell),1e-5)
        for x,y in [(27.,14.),(-28.,14.)]:
            pad=box(x-1,x+1,y-1,y+1,roof_z(y)-2,roof_z(y)-.3)
            self.assertAlmostEqual(collision(pad,self.shell),pad.volume,places=4)

    def test_upper_arm_forward_sweep_to_ninety_degrees(self):
        import math
        import datums
        from cad_shoulder import placed_vendor
        from validate_liners import collision
        # Contact screen only. validate_step.py still requires >1 mm at
        # the operational poses and reports the shortfall independently.
        for angle in range(0,91,5):
            pose=datums.U.fk({'shoulder_lift':math.radians(angle)},base=datums.BASE)
            arm=placed_vendor('Upper_arm_SO101','upper_arm_so101_v1','upper_arm_link',pose)
            with self.subTest(degrees=angle):
                self.assertLess(collision(arm,self.shell),1e-5)
                self.assertGreater(arm.distance_to(self.shell),0.)

    def test_exhaust_slots_are_in_the_rear_wall_and_the_roof_is_unbroken(self):
        from cad_common import box, cyl, xf
        from datums import P2R
        from validate_liners import collision
        from validate_step import overlap
        for x in (-10.5, -3.5, 3.5, 10.5):
            self.assertLess(collision(cyl(2, 8, "y", (x, -88, 93)), self.shell), 1e-5)
        for x in (-7, 0, 7):   # 2 mm webs between the slots
            web = box(x-.9, x+.9, -83.9, -81.7, 81, 105)
            self.assertLess(abs(web.volume-overlap(web, self.shell)), 1e-5)
        roof = xf(box(-14, 14, 31, 59, .1, 2.3), P2R())
        self.assertLess(abs(roof.volume-overlap(roof, self.shell)), 1e-5)


if __name__ == "__main__":
    unittest.main()
