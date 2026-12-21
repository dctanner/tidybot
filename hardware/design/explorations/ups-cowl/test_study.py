"""Independent geometry checks on the assembled STEP exports, not on display meshes."""
import sys,unittest,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'tools'))
from validate_ups import load
from service_params import *
from cad_cowl import nose_y
from cad_frame import backstop
from cad_fixings import self_tapper
from cad_locks import SIDE_X, SIDE_THROW, SIDE_BOSS_Y
from cad_wheels import wheel_mount,dressed_lead
from cad_pi5 import PI_HOLES,PI_SEAT
from cad_hat_mount import hardware,BEARING,HAT_SEAT
from release_step import bounds
from validate_step import overlap


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parts=load();cls.shell=parts['body_shell'];cls.floor=parts['chassis'];cls.plate=parts['ups_adapter']
        cls.house=parts['camera_house'];cls.cradle=parts['camera_base']

    def test_main_post_pattern(self):
        self.assertEqual(PI_HOLES,((-51.,-72.9),(-51.,-23.9),(7.,-72.9),(7.,-23.9)))
        self.assertEqual(PI_SEAT,36.5)
        for x,y in PI_HOLES:
            y+=STACK_SHIFT
            land=cyl(2.45,.1,at=(x,y,36.4))-cyl(1.46,.3,at=(x,y,36.3))
            self.assertAlmostEqual(overlap(self.floor,land),land.volume,places=5)
            self.assertLess(overlap(self.floor,cyl(2.6,15.8,at=(x,y,19.))),1e-5)
        caster=cyl(17.3,29.,at=(CASTER_X,CASTER_Y,-2.))
        self.assertLess(overlap(caster,self.floor),1e-5)
        self.assertGreater(overlap(caster.translate((0,0,.1)),self.floor),1.)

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
        self.assertEqual((SIDE_R,FRONT_R,REAR_R),(18.,16.,30.))
        # The complete face is straight from the tangent to the floor.
        for d in (15,25,35,45,55,65):
            self.assertAlmostEqual(nose_y(d+4)-nose_y(d),4*S,places=6)
        faces=[f for f in self.shell.faces() if f.geom_type==b.GeomType.PLANE
               and f.center().Y < -70 and f.area>6500.]
        outer,inner=sorted(faces,key=lambda f:f.center().Y)
        np.testing.assert_allclose(tuple(outer.normal_at()),[0,-C,-S],atol=1e-6)
        np.testing.assert_allclose(tuple(inner.normal_at()),[0,C,S],atol=1e-6)
        self.assertAlmostEqual(outer.distance_to(inner),2.4,places=4)
        crown=self.floor & box(-26,26,-17,24,75,125)
        self.assertAlmostEqual(bounds(xf(crown,np.linalg.inv(move(z=MID)@PITCH_ROT)))[1,2],0.,places=4)
        self.assertGreater(self.house.distance_to(box(-47.556,3.744,-76.253+STACK_SHIFT,
                                                      -69.653+STACK_SHIFT,81.076,86.176)),4.)

    def test_one_piece_full_roof_on_bed(self):
        manifest=json.loads((ROOT/'cad/generated/step-manifest.json').read_text())
        shell=next(p for p in manifest['parts'] if p['id']=='body_shell')
        t=np.array(shell['bed_from_source'])
        np.testing.assert_allclose(t[:3,:3]@[0,-S,C],[0,0,-1],atol=1e-8)
        raw=b.import_step(ROOT/shell['file'])
        lo,hi=bounds(raw)
        self.assertTrue(np.all(lo[:2]>=4.999))
        self.assertTrue(np.all(hi[:2]<=175.001))
        self.assertEqual(len(raw.solids()),1)
        self.assertLess(hi[2],100.)
        lands=[f for f in raw.faces() if abs(f.center().Z)<1e-5 and f.normal_at().Z<-.999]
        self.assertGreater(max(f.area for f in lands),18000.)

    def test_stack_mount_and_internal_screws(self):
        self.assertGreater(self.house.distance_to(self.shell),.5)
        self.assertAlmostEqual(self.house.distance_to(self.cradle),0.,places=5)
        self.assertGreater(self.house.distance_to(self.floor),1.)
        self.assertGreater(self.cradle.distance_to(self.shell),6.)
        fix=hardware()
        for i,(x,y) in enumerate(PI_HOLES,1):
            y+=STACK_SHIFT
            clamp=fix[f'stack_screw_{i}'].translate((0,STACK_SHIFT,0))
            self.assertLess(overlap(self.cradle,clamp),1e-5)
            self.assertGreater(overlap(self.cradle,clamp.translate((0,0,-.1))),.5)
            self.assertLess(overlap(self.cradle,cyl(2.4,60,at=(x,y,HAT_SEAT))),1e-5)
            self.assertAlmostEqual(bounds(self.cradle)[0,2],BEARING,places=5)
        for x,y in CAM_POSTS:
            tap=self_tapper(x,y,FOOT_Z+FOOT_H,up=False)
            self.assertLess(overlap(tap,self.house),1e-5)
            self.assertLess(overlap(tap,self.shell),1e-5)
            self.assertGreater(overlap(tap,self.cradle),10.)
            self.assertAlmostEqual(tap.distance_to(camera()),.6,places=4)
            self.assertGreater(overlap(self.house.translate((0,0,-.1)),
                                       cyl(4.,1,at=(x,y,FOOT_Z-1))),1.)
            # The front opening is the only route for the driver.
            self.assertGreater(overlap(self.house,cyl(3.,50,at=(x,y,FOOT_Z+FOOT_H))),1.)
            self.assertLess(overlap(self.house,box(x-7,x+7,-90,y+7,99.,110.)),1e-5)

    def test_camera_wrap_and_right_angle_exit(self):
        # Sample on a full cross-section forward of the port, clear of the roof.
        y=-68.
        high=self.house & box(-65,65,y-.05,y+.05,CAM_Z-5,CAM_Z+17)
        lo,hi=bounds(high)
        self.assertAlmostEqual(hi[0]-lo[0],95.,places=4)
        self.assertAlmostEqual(hi[2]-CAM_Z,15.,places=4)
        self.assertAlmostEqual(CAM_FACE-POD_NOSE,1.3,places=4)
        for point in ((45.,0.),(0.,12.5),(40.,7.5)):
            x,z=point
            direction=np.array((1.,0.)) if x==45 else np.array((0.,1.)) if x==0 else np.ones(2)/math.sqrt(2)
            for offset,material in [(.40,False),(.50,True),(2.45,True),(2.55,False)]:
                a,h=np.array(point)+direction*(offset+(5 if x==40 else 0))
                self.assertEqual(self.house.is_inside((a,y,CAM_Z+h)),material)
        for d in (PORT_DEPTH-.15,PORT_DEPTH,PORT_DEPTH+.15):
            self.assertLess(overlap(self.shell,elbow(d)),1e-5)
            self.assertLess(overlap(self.house,elbow(d)),1e-5)
        self.assertLess(overlap(camera(),elbow()),1e-5)
        self.assertGreater(overlap(self.house,elbow().translate((-2.,0,0))),1.)

    def test_no_wings_and_lower_corners_square(self):
        self.assertAlmostEqual(self.shell.distance_to(self.house),.55,places=4)
        lo,hi=bounds(self.house)
        self.assertAlmostEqual(hi[0]-lo[0],95.,places=4)
        for sign in (-1,1):
            # Former crescent gap: the outer corner extends below the roof.
            self.assertTrue(self.house.is_inside((sign*47.45,POD_NOSE+.1,90.95)))
            self.assertFalse(self.house.is_inside((sign*47.45,POD_NOSE+.1,120.85)))
            for u,v in [(48.1,-62.),(55.,-62.),(57.,-49.),(59.5,-62.)]:
                self.assertTrue(self.shell.is_inside((sign*u,v,roof(v)-.6)))
                self.assertFalse(self.house.is_inside((sign*u,v,roof(v)-.6)))

    def test_cable_notch_open_at_rear(self):
        # Rear entry into a round seat; the plug passes above the throat.
        for v,r in [(PORT_Y,NOTCH_R),(BACK,THROAT/2),(BACK+2.9,THROAT/2)]:
            for off,material in [(-.04,False),(.04,True)]:
                self.assertEqual(self.house.is_inside((CORD_X+r+off,v,92.)),material)
        for u in (-46.,46.):
            self.assertTrue(self.house.is_inside((u,PORT_Y,CAM_Z)))
        self.assertFalse(self.house.is_inside((CORD_X,BACK+1,CAM_Z)))
        self.assertGreater(elbow().distance_to(self.cradle),.7)

    def test_no_front_service_opening(self):
        # The raked surface should intersect a forward ray across the old
        # battery opening. It is one uninterrupted wall up to the new cowl.
        for x in (-36,0,36):
            for z in (28,48,68):
                self.assertGreater(overlap(self.shell,box(x-1,x+1,-92,-64,z-1,z+1)),8.)

    def test_camera_insertion_without_cable(self):
        # Pull the housing straight forward from the two rear screw seats.
        for offset in (0,.2,1,2,4,5,7,10,15,20,25,30,32,34,36,40):
            self.assertLess(overlap(self.house,camera().translate((0,-offset,0))),1e-5,offset)

    def test_case_descent_switch_removed(self):
        # The rear rocker must not be fitted for this operation. Both boxes
        # enclose the whole vertical translation, not just the final position.
        tail=box(-46.5,46.5,UPS_Y-30,UPS_Y+30,HEM-.5,LID_Z+ACRYLIC)
        front=box(-54.51,30.51,-77.41+STACK_SHIFT,-19.39+STACK_SHIFT,HEM-.5,86.18)
        self.assertLess(overlap(tail,self.shell),1e-5)
        self.assertLess(overlap(front,self.shell),1e-5)
        self.assertGreater(overlap(tail,box(-11.5,11.5,44,83.5,30.5,53.5)),1.)

    def test_shell_lifts_past_fixed_housing(self):
        # A fixed camera and two seated screws remain on the chassis. Include
        # the back screw heads: they sit aft of the nominal housing footprint.
        fixed=b.Compound(children=[self.house, camera(), elbow(),
            *(self_tapper(x,y,FOOT_Z+FOOT_H,up=False) for x,y in CAM_POSTS),
            *(cyl(2.85,1.8,'y',(x,BACK+CAM_GRIP,CAM_Z)) for x in CAM_SCREWS)])
        for z in (0,.5,1,2,3,5,7,10,13,15,17,21,25,29,32,36,40):
            self.assertGreater(self.shell.translate((0,0,z)).distance_to(fixed),.5,z)
        # Negative control: lateral misalignment at the front lip.
        self.assertGreater(overlap(self.shell.translate((1.,0.,15)),self.house),.1)

    def test_only_snap_ramps_interfere_during_release(self):
        # Rigid CAD cannot flex the cantilevers. Bound the two intentional
        # intersections to their 6 mm wide cams during partial engagement.
        for lift in (0,1,2,3,4,5,10,20,45,75,95):
            hit=self.shell.translate((0,0,lift)) & self.floor
            solids=[] if not hit else [s for s in hit.solids() if s.volume>1e-6]
            if not 0<lift<5:
                self.assertFalse(solids,lift)
                continue
            self.assertEqual(len(solids),2,lift)
            self.assertEqual({np.sign(s.center().X) for s in solids},{-1,1})
            for solid in solids:
                lo,hi=bounds(solid)
                left,right=sorted([abs(lo[0]),abs(hi[0])])
                self.assertGreaterEqual(left,SIDE_X-1.95-SIDE_THROW-.001)
                self.assertLessEqual(right,SIDE_X-1.95+.001)
                self.assertGreaterEqual(lo[1],SIDE_BOSS_Y-3.001)
                self.assertLessEqual(hi[1],SIDE_BOSS_Y+3.001)
                self.assertGreaterEqual(lo[2],HEM-.001)
                self.assertLessEqual(hi[2],HEM+3.001)

if __name__=='__main__':unittest.main()
