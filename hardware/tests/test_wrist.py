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
        cls.mount = robot_parts(name)[name]  # source here is the SO-101 attachment frame
        cls.plate = xf(cls.mount, np.linalg.inv(MOUNT_FROM_BOARD))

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

    def test_so101_interface_and_travel_samples(self):
        import numpy as np
        import datums as d
        from cad_common import cyl, xf
        from cad_shoulder import placed_vendor
        from validate_step import overlap

        local = {}

        def relative(name, stem, link, angles):
            if name not in local:
                local[name] = placed_vendor(name, stem, link, {link: np.eye(4)})
            pose = d.U.fk(angles, base=d.BASE)
            return xf(local[name], np.linalg.inv(pose['gripper_link'] @ d.WRIST_MOUNT_JOINT) @ pose[link])

        follower = relative('Wrist_Roll_Follower_SO101', 'wrist_roll_follower_so101_v1', 'gripper_link', {})
        self.assertEqual(overlap(self.mount, follower), 0)
        self.assertLess(self.mount.distance_to(follower), .01)
        from cad_fixings import wrist_screws
        from params import WRIST_ARM_Y
        servo = relative('STS3215_03a','sts3215_03a_v1','gripper_link',{})
        self.assertGreater(self.mount.distance_to(servo),.4)
        # Ease in from the open end of the fixed flange with screws out.
        for dy in (1,2,4,8,12,18,24,32):
            moved=self.mount.translate((0,dy,0))
            self.assertLess(overlap(moved,follower),1e-5)
            self.assertGreater(moved.distance_to(servo),.4)
        self.assertGreater(overlap(self.mount.translate((-.55,0,0)),follower),.5)
        for z,screw,longest in zip((10,18.1),wrist_screws(),wrist_screws(6.2)):
            self.assertGreater(longest.distance_to(follower),.08)
            self.assertAlmostEqual(screw.bounding_box().max.X,3.)
            head = cyl(2.85, 1.8, 'x', (-4.8, WRIST_ARM_Y, z))
            self.assertEqual(overlap(self.mount, head), 0)
            pilot=cyl(1.39,4,'x',(-4,WRIST_ARM_Y,z))
            self.assertEqual(overlap(self.mount,pilot),0)
            self.assertGreater(overlap(self.mount,cyl(1.41,3,'x',(-3,WRIST_ARM_Y,z))),0)
            self.assertAlmostEqual(overlap(self.mount,screw),2.26677,places=4)
            self.assertEqual(overlap(follower,screw),0)
            self.assertEqual(longest.translate((0,.5,0)).distance_to(follower),0)
            self.assertAlmostEqual(self.mount.distance_to(head), 0, places=4)
        for joint, name, stem, link in [
            ('gripper', 'Moving_Jaw_SO101', 'moving_jaw_so101_v1', 'moving_jaw_so101_v1_link'),
            ('wrist_roll', 'Wrist_Roll_Pitch_SO101', 'wrist_roll_pitch_so101_v2', 'wrist_link')]:
            for angle in np.linspace(*d.U.joints[joint]['limit'], 17):
                with self.subTest(joint=joint, radians=angle):
                    other = relative(name, stem, link, {joint: angle})
                    self.assertGreater(self.mount.distance_to(other), 1)
                    for screw in wrist_screws():
                        self.assertGreater(screw.distance_to(other),1)

    def test_servo_tip_reserve(self):
        """Keep the original >4 mm gate independent of the reported 7 mm physical depth."""
        import numpy as np
        import datums as d
        from cad_fixings import wrist_screws
        from cad_common import xf
        from cad_shoulder import placed_vendor
        servo = placed_vendor('STS3215_03a','sts3215_03a_v1','gripper_link',{'gripper_link':np.eye(4)})
        servo = xf(servo,np.linalg.inv(d.WRIST_MOUNT_JOINT))
        for length in (6.,6.2):
            with self.subTest(length=length):
                self.assertGreater(min(s.distance_to(servo) for s in wrist_screws(length)),4.)
