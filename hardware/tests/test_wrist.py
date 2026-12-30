"""IMX335-B nominal gauges on the exported holder, not a physical fit test."""
import unittest
from _common import HAS_CAD, manifest, robot_parts


@unittest.skipUnless(HAS_CAD, 'needs .venv-cad')
class Wrist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np
        from cad_common import xf
        from datums import MOUNT_FROM_BOARD
        name = manifest()['selected_wrist_mount']['id']
        cls.mount = robot_parts(name)[name]  # source here is the ElRobot idler face
        cls.plate = xf(cls.mount, np.linalg.inv(MOUNT_FROM_BOARD))

    def test_slim_neck_and_unchanged_camera_end(self):
        import numpy as np
        from cad_common import box
        from datums import GRIPPER_FROM_WRIST_CAMERA
        # Mechanical PCB datum in the gripper frame, not a lens calibration.
        np.testing.assert_allclose(GRIPPER_FROM_WRIST_CAMERA[:3, 3], [0,-66.25,-11.125], atol=1e-6)
        np.testing.assert_allclose(GRIPPER_FROM_WRIST_CAMERA[:3, 2], [0,.629320391,-.777145961], atol=1e-6)
        # Independent properties of the X <= -40 camera end of the TidyBot
        # reference STEP (ed010868). These also cover the rails and edge round.
        seat = self.mount & box(-70,-40,-45,10,-18,18)
        self.assertAlmostEqual(seat.volume, 2214.753613, places=3)
        self.assertAlmostEqual(seat.area, 2026.866424, places=3)
        self.assertLess(self.mount.volume, 4800)
        for x in (-15, -20, -27):
            web = self.mount & box(x-.05,x+.05,-30,5,-15,15)
            self.assertAlmostEqual(web.bounding_box().size.Z,10,places=4)
            self.assertGreater(web.volume/.1,32)

    def test_normacore_foot(self):
        import build123d as b
        import numpy as np
        from cad_common import box, xf
        from cad_elrobot import ASSEMBLY
        from datums import GRIPPER_FROM_EL, WRIST_MOUNT_JOINT
        from release_step import same_geometry
        original = b.import_step(ASSEMBLY).solids()[6]
        region = box(-4.5,1,-22,8,-15,15)
        foot = self.mount & region
        donor = xf(original, np.linalg.inv(WRIST_MOUNT_JOINT) @ GRIPPER_FROM_EL) & region
        self.assertAlmostEqual(donor.volume, 656.245725, places=3)
        # The coincident trims are ill-conditioned for a direct common.
        # Use the same round-trip comparison as the release gate and check
        # the two Ø3.5 clearance bores independently.
        self.assertTrue(same_geometry(foot,donor))
        self.assertAlmostEqual(foot.volume,donor.volume,places=4)
        bores = [f for f in foot.faces() if f.geom_type == b.GeomType.CYLINDER]
        self.assertEqual(len(bores), 2)
        for hole in bores:
            self.assertAlmostEqual(hole.radius, 1.75, places=5)
            self.assertAlmostEqual(abs(hole.bounding_box().center().Z), 7, places=4)

    def test_board_and_cable_exit(self):
        from cad_common import box, cyl
        from params import WRIST_PCB, WRIST_TOP_TO_AXIS, WRIST_PLATE
        from validate_step import overlap
        w, h, t = WRIST_PCB
        self.assertEqual((w, h, t, WRIST_TOP_TO_AXIS, WRIST_PLATE), (25, 24, 1.6, 8.25, 7))
        # Rear face at Z=0. Bound the complete lens by its largest diameter.
        pcb = box(-w/2, w/2, -WRIST_TOP_TO_AXIS, h-WRIST_TOP_TO_AXIS, 0, t)
        self.assertAlmostEqual(self.plate.distance_to(pcb), 0, places=4)
        self.assertAlmostEqual(overlap(self.plate,pcb), 0, places=5)
        # Lens begins at the front of the PCB. The flat rails touch its rear.
        self.assertGreater(self.plate.distance_to(cyl(8.5,17,at=(0,0,t))), 2)
        # Approximate rear connector and first straight length of lead. The
        # vendor does not dimension the mated plug or cable bend radius.
        self.assertGreater(self.plate.distance_to(box(-12, 12, 10.5, 28, -5, 0)), .9)
        self.assertLess(self.mount.volume, 8000)
        self.assertLessEqual(self.mount.bounding_box().size.Z, 26.01)

    def test_component_window_and_recess(self):
        from cad_common import box
        from validate_step import overlap
        # Independent visual-envelope gauges, not measured component heights.
        # Central chips and the two rear lens fasteners have open air behind.
        for gauge in (box(-11.49,11.49,-4.74,4.74,-8,0), box(-4.1,8.4,-9.8,9.4,-3.99,0),
                      box(-5,5,-8,8,-2.99,0), box(-7,7,-8.8,8.8,-1.25,0)):
            self.assertAlmostEqual(overlap(self.plate,gauge),0,places=5)
        # Continuous full-depth rails, not four separate raised contacts.
        for x in (-12.25,12.25):
            rail = box(x-.55,x+.55,-9.8,8.95,-6.99,0)
            self.assertAlmostEqual(overlap(self.plate,rail),rail.volume,places=4)

    def test_four_pilots_in_flat_frame(self):
        import build123d as b
        from cad_common import cyl
        from validate_step import overlap
        # Independently gauge drawing rows 1.5 and 15 mm from the short lip.
        for x in (-10.5, 10.5):
            for y in (1.5 - 8.25, 15 - 8.25):
                with self.subTest(x=x, y=y):
                    pilot = cyl(.54, 7.2, at=(x, y, -7.1))
                    self.assertEqual(overlap(self.plate, pilot), 0)
                    # Full engagement from the flat face, not a recessed seat.
                    depth = 8 - 1.6
                    start = (x, y, -depth)
                    land = cyl(2, depth, at=start) - cyl(1.1, depth, at=start)
                    self.assertAlmostEqual(overlap(self.plate, land), land.volume, places=4)
                    # Measure the screw-tip margin beside the pilot on the
                    # exported solid, not just the nominal depth constants.
                    hits = self.plate.find_intersection_points(b.Axis((x+1.2,y,0),(0,0,-1)))
                    self.assertAlmostEqual(1.6 - 8 - min(p.Z for p,_ in hits), .6, places=4)
                    # Check the head and straight driver against web and lens.
                    access = cyl(1.9, 32, at=(x, y, 1.6))
                    self.assertGreater(self.plate.distance_to(access), 1)
                    self.assertGreater(cyl(8.5, 17).distance_to(access), 1)

    def test_elrobot_idler_interface(self):
        import numpy as np
        import datums as d
        from cad_common import cyl, xf
        from cad_fixings import wrist_screws
        from validate_step import overlap
        base = xf(robot_parts('ElRobot_Base')['ElRobot_Base'], np.linalg.inv(d.WRIST_MOUNT_JOINT))
        self.assertLess(overlap(self.mount, base), 1e-5)
        self.assertLess(self.mount.distance_to(base), .01)
        for dx in (1,2,4,8,12,18,24,32):
            self.assertLess(overlap(self.mount.translate((-dx,0,0)),base),1e-5)
        for z,screw in zip((-7,7),wrist_screws()):
            self.assertAlmostEqual(screw.bounding_box().max.X,3.5)
            self.assertLess(overlap(self.mount,screw),1e-5)
            self.assertGreater(screw.distance_to(base),.2)
            self.assertGreater(self.mount.distance_to(cyl(2.5,80,'x',(-83,0,z))),.4)

    def test_servo_tip_reserve(self):
        """Keep the >4 mm servo reserve gate on both idler screw lengths."""
        import numpy as np
        import datums as d
        from cad_fixings import wrist_screws
        from cad_common import xf
        from cad_elrobot import ASSEMBLY
        import build123d as b
        servo = xf(b.import_step(ASSEMBLY).solids()[31],np.linalg.inv(d.WRIST_MOUNT_JOINT) @ d.GRIPPER_FROM_EL)
        self.assertGreater(self.mount.distance_to(servo),.4)
        for length in (6.,6.2):
            with self.subTest(length=length):
                self.assertGreater(min(s.distance_to(servo) for s in wrist_screws(length)),4.)
