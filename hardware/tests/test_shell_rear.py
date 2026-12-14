"""Rear wall: control tabs and notches, exhaust slots, unbroken roof."""
import unittest
from _common import HAS_CAD, manifest, validation, robot_parts


class Evidence(unittest.TestCase):
    def test_rear_controls_validation_is_current(self):
        r=validation('hatch');self.assertEqual(r['step_sha256'],{p['id']:p['sha256'] for p in manifest()['parts']})
        self.assertTrue(r['passed_geometry']);self.assertFalse(r['physical_release']);self.assertEqual(r['opening_mm'],[112.,43.5]);self.assertTrue(r['open_through_bottom'])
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
