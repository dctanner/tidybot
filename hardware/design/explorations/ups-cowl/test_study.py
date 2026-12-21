"""Independent geometry checks on the assembled STEP exports, not on display meshes."""
import sys,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'tools'))
from validate_ups import load
from service_params import *
from cad_cowl import nose_y
from cad_frame import backstop
from cad_fixings import self_tapper
from cad_wheels import wheel_mount,dressed_lead
from cad_pi5 import PI_HOLES,PI_SEAT
from release_step import bounds
from validate_step import overlap


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parts=load();cls.shell=parts['body_shell'];cls.floor=parts['chassis'];cls.plate=parts['ups_adapter']

    def test_main_post_pattern(self):
        self.assertEqual(PI_HOLES,((-51.,-72.9),(-51.,-23.9),(7.,-72.9),(7.,-23.9)))
        self.assertEqual(PI_SEAT,36.5)
        for x,y in PI_HOLES:
            land=cyl(2.45,.1,at=(x,y,36.4))-cyl(1.46,.3,at=(x,y,36.3))
            self.assertAlmostEqual(overlap(self.floor,land),land.volume,places=5)

    def test_open_frame_and_upper_seats(self):
        self.assertEqual(UPS_HOLES,((-43.,30.1),(-43.,76.1),(43.,30.1),(43.,76.1)))
        np.testing.assert_allclose(UPS_POSE[:3,:3]@[0,0,-1],[0,0,1])
        self.assertAlmostEqual(np.linalg.det(UPS_POSE[:3,:3]),1.)
        self.assertLess(overlap(box(-34.,34.,29.,75.,60.,72.),self.plate),1e-5)
        self.assertLess(self.plate.volume,7000.)
        for x,y in UPS_HOLES:
            seat=cyl(3.2,.1,at=(x,y,70.9))-cyl(1.705,.3,at=(x,y,70.8))
            self.assertAlmostEqual(overlap(self.plate,seat),seat.volume,places=4)
            self.assertLess(overlap(self.plate,cyl(1.68,11,at=(x,y,61.))),1e-5)
            self.assertLess(overlap(self.plate,cyl(3.,40.,at=(x,y,21.49))),1e-5)

    def test_two_flush_top_fixings(self):
        self.assertEqual(len(REAR_POINTS),2)
        for x,y in REAR_POINTS:
            tap=self_tapper(x,y,PLATE_TOP,up=False)
            self.assertAlmostEqual(bounds(tap)[1,2],64.5,places=4)
            self.assertLess(overlap(tap,self.plate),1e-5)
            self.assertGreater(overlap(tap.translate((0,0,-.1)),self.plate),.1)
            self.assertLess(overlap(self.floor,cyl(1.24,6.3,at=(x,y,55.2))),1e-5)
            self.assertGreater(overlap(self.floor,cyl(1.28,6.3,at=(x,y,55.2))),.1)
            self.assertGreater(abs(x)-46.5,4.)

    def test_tower_anchor_and_release(self):
        self.assertGreater(overlap(self.plate.translate((0,0,.6)),self.floor),2.)
        self.assertGreater(overlap(self.plate.translate((.5,0,0)),self.floor),1.)
        for y,z in [(0,0),(4,0),(9,0),(9,10),(9,35),(9,60)]:
            self.assertLess(overlap(self.plate.translate((0,y,z)),self.floor),1e-5)

    def test_hub_seating_and_driver_order(self):
        for side,sign in [('left',-1),('right',1)]:
            mount=wheel_mount(side)
            self.assertLess(overlap(self.floor,mount),1e-5)
            self.assertGreater(overlap(self.floor,mount.translate((-.1*sign,0,0))),1.)
            # The unmodified motor bend descends to Z23.70047 over the
            # Z23 floor. Test the local guides and the lower bend separately.
            lead=dressed_lead(side)
            stop=backstop() if sign>0 else backstop().mirror(b.Plane.YZ)
            self.assertGreater(stop.distance_to(lead),1.)
            self.assertGreater(self.floor.distance_to(lead.solids()[1]),1.)
            gap,chassis_point,wire_point=self.floor.distance_to_with_closest_points(lead)
            self.assertAlmostEqual(chassis_point.Z,23.,places=4)
            self.assertAlmostEqual(gap,wire_point.Z-23.,places=5)
            self.assertAlmostEqual(gap,.70047,places=4)
            self.assertGreater(self.plate.distance_to(mount),10.)
            self.assertGreater(self.plate.distance_to(dressed_lead(side)),2.)

    def test_roof_and_nose(self):
        self.assertAlmostEqual(math.degrees(PITCH),10.28656,places=4)
        self.assertEqual(RADII,(18.,16.,30.))
        # Mid-nose in the linear portion, before the separate hem blend.
        self.assertAlmostEqual(nose_y(23)-nose_y(19),4*S,places=6)
        crown=self.floor & box(-26,26,-17,24,75,125)
        self.assertAlmostEqual(bounds(xf(crown,np.linalg.inv(move(z=MID)@PITCH_ROT)))[1,2],0.,places=4)
        nominal=roof(-76.253)-WALL/C-86.176
        self.assertGreater(nominal,1.)
        self.assertLess(nominal,2.)

    def test_no_front_service_opening(self):
        # The raked surface should intersect a forward ray across the old
        # battery opening. It is one uninterrupted wall up to the new cowl.
        for x in (-36,0,36):
            for z in (28,48,68):
                self.assertGreater(overlap(self.shell,box(x-1,x+1,-92,-73,z-1,z+1)),8.)

    def test_camera_insertion_without_cable(self):
        # Pull the housing straight forward from the two rear screw seats.
        for offset in (0,.2,1,2,4,5,7,10,15,20,25,30,32,34,36,40):
            self.assertLess(overlap(self.shell,camera().translate((0,-offset,0))),1e-5,offset)

    def test_case_descent_switch_removed(self):
        # The rear rocker must not be fitted for this operation. Both boxes
        # enclose the whole vertical translation, not just the final position.
        tail=box(-46.5,46.5,UPS_Y-30,UPS_Y+30,HEM-.5,LID_Z+ACRYLIC)
        front=box(-54.51,30.51,-77.41,-19.39,HEM-.5,86.18)
        self.assertLess(overlap(tail,self.shell),1e-5)
        self.assertLess(overlap(front,self.shell),1e-5)
        self.assertGreater(overlap(tail,box(-11.5,11.5,44,83.5,30.5,53.5)),1.)

if __name__=='__main__':unittest.main()
