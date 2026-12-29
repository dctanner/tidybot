"""Check the selected ElRobot solids and driven frames, not servo calibration."""
import unittest
from _common import HAS_CAD, ROOT, robot_parts


@unittest.skipUnless(HAS_CAD, 'needs .venv-cad')
class ElRobot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from cad_elrobot import COMPONENTS
        from cad_common import xf
        from datums import WRIST_MOUNT_JOINT
        from textcad_catalog import read_catalogue
        cls.parts = robot_parts(*COMPONENTS, 'wrist_camera_mount')
        cls.base = cls.parts['ElRobot_Base']
        cls.holder = xf(cls.parts['wrist_camera_mount'], WRIST_MOUNT_JOINT)
        cls.catalogue = read_catalogue()

    def test_horn_and_roll_stops(self):
        import numpy as np
        from cad_common import cyl, xf
        from cad_shoulder import placed_vendor
        from datums import U
        from validate_step import overlap
        # All four wrist holes, not merely a matching outside diameter.
        for x,y in [(7,0),(-7,0),(0,7),(0,-7)]:
            self.assertEqual(overlap(self.base,cyl(1.5,6,at=(x,y,-5))),0)
            self.assertGreater(overlap(self.base,cyl(2,2,at=(x,y,-2))),1)
        wrist = placed_vendor('Wrist_Roll_Pitch_SO101', 'wrist_roll_pitch_so101_v2',
                              'wrist_link', {'wrist_link':np.eye(4)})
        for angle in np.linspace(*U.joints['wrist_roll']['limit'],17):
            pose = U.fk({'wrist_roll':angle},root='wrist_link')
            moving = xf(wrist,np.linalg.inv(pose['gripper_link']))
            with self.subTest(roll=angle):
                self.assertGreater(self.base.distance_to(moving),0)
                self.assertGreater(self.holder.distance_to(moving),1)

    def test_diagonal_print_lands(self):
        """Check actual bed faces after STEP round-trip, not the requested angle."""
        import build123d as b
        import numpy as np
        for row in self.catalogue['parts']:
            name = row['id']
            if name not in ('ElRobot_Base', 'ElRobot_Jaw_A', 'ElRobot_Jaw_B'):
                continue
            with self.subTest(part=name):
                part = b.import_step(ROOT / row['selected']['file'])
                pads = [f for f in part.faces() if f.bounding_box().max.Z < 1e-4]
                if name == 'ElRobot_Base':
                    self.assertEqual(len(pads), 1)
                    self.assertGreater(pads[0].area, 220)
                    self.assertAlmostEqual(pads[0].bounding_box().size.Y, 80, places=3)
                else:
                    self.assertEqual(len(pads), 3)
                    self.assertGreater(min(f.area for f in pads), 16)
                    # The rack end and tip are both above the heel.
                    t = np.asarray(row['bed_from_source'])
                    for vertex in self.parts[name].vertices():
                        if vertex.Z < -103 or abs(vertex.X) > 34:
                            self.assertGreater(t[2] @ [*vertex, 1], 25)

    def test_opposed_racks_and_gear_clearance(self):
        import numpy as np
        from cad_common import xf
        from datums import U
        from textcad_catalog import link_poses
        from validate_step import overlap
        # Sample the stroke and the terminal teeth, including the original
        # assembly pose. Check both the analytic FK and the exported graph.
        for mm in [*np.linspace(0,27,17),25,26]:
            q = {'gripper':mm * np.pi * 2 / (18 * 4.15)}
            poses = link_poses(self.catalogue,q)
            local = U.fk(q,root='gripper_link')
            for link in ('jaw_a','jaw_b','pinion'):
                np.testing.assert_allclose(poses[link], poses['gripper_link'] @ local[link], atol=1e-7)
            gear = xf(self.parts['ElRobot_Gear'],local['pinion'])
            jaws = []
            for letter,sign in [('A',-1),('B',1)]:
                jaw = xf(self.parts['ElRobot_Jaw_'+letter],local['jaw_'+letter.lower()])
                jaws.append(jaw)
                tip = [v for v in jaw.vertices() if v.Z < -103.44]
                with self.subTest(jaw=letter, travel=mm):
                    self.assertAlmostEqual(min(sign*v.X for v in tip), mm, places=4)
                    self.assertGreater(gear.distance_to(jaw),0)
                    self.assertGreater(self.holder.distance_to(jaw),1)
                    self.assertLess(overlap(self.base,jaw),1e-5)
            self.assertLess(overlap(*jaws),1e-5)
        for invalid in ({'jaw_a_slide':1}, {'gripper':-.01}, {'gripper':2.28}):
            with self.assertRaises(ValueError):
                link_poses(self.catalogue,invalid)
