"""Independent geometry checks on the assembled STEP exports, not on display meshes."""
import sys,unittest,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'tools'))
from validate_ups import load
from service_params import *
from cad_cowl import nose_y
from cad_frame import wheel_wall,guard,rear_wall,carrier_tower
from cad_controls import keepouts
from cad_fixings import self_tapper
from cad_locks import SIDE_X, SIDE_THROW, SIDE_BOSS_Y
from cad_wheels import rotation_reservation
from cad_socket import wheel_mount,joints,FOOT_X,FOOT_Y,NUT_Z
from cad_leads import dressed_lead
from cad_pi5 import PI_SEAT
from cad_tier import stack_fasteners,board_poses,cable_gauges
from cad_pi5 import stack_transforms
from release_step import bounds
from validate_step import overlap


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parts=load();cls.shell=parts['body_shell'];cls.floor=parts['chassis'];cls.plate=parts['ups_adapter']
        cls.house=parts['camera_house'];cls.cradle=parts['camera_base']
        cls.mounts={side:parts['wheel_mount_'+side] for side in ('left','right')}

    def test_main_post_pattern(self):
        self.assertEqual(PI_HOLES,((49.,-14.95),(49.,-63.95),(-9.,-14.95),(-9.,-63.95)))
        self.assertEqual(PI_SEAT,36.5)
        for x,y in PI_HOLES:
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
        self.assertAlmostEqual(UPS_Z,61.)
        # Keep the entire kit footprint flat even with the outboard fences.
        deck=self.plate & box(-46.5,46.5,23.1,83.1,51,82)
        self.assertAlmostEqual(bounds(deck)[1,2],55.,places=5)
        self.assertLess(overlap(box(-34.,34.,29.,75.,50.,62.),self.plate),1e-5)
        self.assertLess(deck.volume,7500.)
        for x,y in UPS_HOLES:
            seat=cyl(3.2,.1,at=(x,y,PLATE_TOP-.1))-cyl(1.5,.3,at=(x,y,PLATE_TOP-.2))
            self.assertAlmostEqual(overlap(self.plate,seat),seat.volume,places=4)
            self.assertLess(overlap(self.plate,cyl(1.44,4,at=(x,y,SEAT_Z-.5))),1e-5)
            self.assertGreater(overlap(self.plate,cyl(1.5,4,at=(x,y,SEAT_Z-.5))),.4)
            self.assertLess(overlap(self.plate,cyl(3.,40.,at=(x,y,SEAT_Z-40.01))),1e-5)
            bolt=kit_screw(x,y)
            self.assertAlmostEqual(bounds(bolt)[0,2],52.1,places=4)
            self.assertLess(overlap(bolt,self.plate),1e-5)
            self.assertGreater(overlap(bolt.translate((0,0,.15)),self.plate),.3)
            self.assertGreater(bolt.distance_to(wheel_mount('left' if x<0 else 'right')),3.)

    def test_kit_base_panel_stack(self):
        layers=lower_panels()
        self.assertEqual(len(layers),3)
        for i,s in enumerate(layers):
            self.assertAlmostEqual(bounds(s)[0,2],55+2*i,places=4)
            self.assertTrue(s.is_inside((0.,UPS_Y,56+2*i))==(i==0))
            for x,y in UPS_HOLES:self.assertLess(overlap(kit_screw(x,y),s),1e-5)
        for gauge in keepouts().values():
            self.assertGreater(layers[0].distance_to(gauge),3.9)

    def test_wire_fences_follow_tyre_and_leave_tool_access(self):
        for x,y in REAR_POINTS:
            sign=1 if x>0 else -1
            side='right' if x>0 else 'left'
            fence=self.plate & box(*sorted((51*sign,54*sign)),26.,62.,55.01,77.)
            self.assertEqual(len(fence.solids()),1)
            self.assertAlmostEqual(bounds(fence)[1,0]-bounds(fence)[0,0],1.4,places=4)
            self.assertGreater(fence.distance_to(rotation_reservation(side)),2.4)
            self.assertGreater(fence.distance_to(cyl(4,90,at=(x,y,PLATE_TOP))),.49)
            corridor=box(*sorted((46.6*sign,51.9*sign)),27.,61.,55.1,80.)
            self.assertLess(overlap(self.plate,corridor),1e-5)
            for v in (28.,34.,45.,53.,59.,60.):
                sweep_z=35.25+math.sqrt(37.75**2-(v-34.)**2)
                self.assertTrue(self.plate.is_inside((52.7*sign,v,sweep_z+1)))
                self.assertFalse(self.plate.is_inside((52.7*sign,v,77.)))

    def test_guard_mounts(self):
        self.assertEqual(len(REAR_POINTS),2)
        for x,y in REAR_POINTS:
            tap=self_tapper(x,y,PLATE_TOP,up=False)
            self.assertLess(overlap(self.plate,tap),1e-5)
            self.assertGreater(overlap(self.plate,tap.translate((0,0,-.1))),.5)
            self.assertAlmostEqual(overlap(tap,self.floor),math.pi*(1.5**2-1.25**2)*5.,places=4)
            self.assertTrue(self.floor.is_inside((x,y+3.25,50)))
            self.assertFalse(self.floor.is_inside((x,y+3.4,50)))

    def test_tower_anchor_and_release(self):
        self.assertGreater(overlap(self.plate.translate((0,-1.5,0)),self.floor),2.)
        self.assertGreater(overlap(self.plate.translate((0,0,1)),self.floor),1.)
        for y,z in [(0,0),(.1,0),(1,0),(2,0),(3,0),(4,0),(4,1),(4,5),(4,20),(4,55)]:
            self.assertLess(overlap(self.plate.translate((0,y,z)),self.floor),1e-5)
        sweep=box(-46.5,46.5,23.1,83.1,55.,150.)
        self.assertLess(overlap(sweep,self.plate),1e-5)
        self.assertLess(overlap(sweep,self.floor),1e-5)
        self.assertGreater(sweep.distance_to(ups_screw()),.79)

    def test_ups_horizontal_anchor(self):
        screw=ups_screw()
        self.assertEqual(UPS_AXIS_Z-bounds(self.plate)[0,2],18.)
        np.testing.assert_allclose(bounds(screw),[[-2.75,14.3,67.25],[2.75,22.3,72.75]],atol=1e-5)
        self.assertLess(overlap(screw,self.plate),1e-5)
        self.assertGreater(overlap(screw.translate((0,-.1,0)),self.plate),.5)
        self.assertAlmostEqual(overlap(screw,self.floor),math.pi*(1.5**2-1.25**2)*5.2,places=4)
        for gauge,part in [(box(-5.4,5.4,19.5,22.5,52.,66.),self.plate),
                           (box(-5.4,5.4,17.5,19.5,53.,64.),self.floor)]:
            self.assertAlmostEqual(overlap(part,gauge),gauge.volume,places=4)
        driver=cyl(4.,90.,'y',(0.,22.5,70.))
        for item in [self.floor,self.plate,*[kit_screw(*p) for p in UPS_HOLES]]:
            self.assertLess(overlap(driver,item),1e-5)

    def test_tied_walls_and_open_connector_guards(self):
        rib=box(-41.,41.,24.8,27.8,23.,33.)
        self.assertAlmostEqual(overlap(self.floor,rib),rib.volume,places=4)
        self.assertGreater(overlap(wheel_wall(),carrier_tower()),180.)
        for gauge in (box(-15.,15.,22.7,27.7,23.,33.),box(-50.,50.,62.,64.2,23.,31.8)):
            self.assertAlmostEqual(overlap(self.floor,gauge),gauge.volume,places=4)
        for control in keepouts().values():self.assertGreater(rear_wall().distance_to(control),1.)
        for side,sign in [('left',-1),('right',1)]:
            channel=guard() if sign>0 else guard().mirror(b.Plane.YZ)
            self.assertGreater(overlap(channel,rib),1.)
            self.assertGreater(overlap(channel,rear_wall()),30.)
            self.assertEqual(len(channel.solids()),1)
            self.assertGreater(channel.distance_to(dressed_lead(side)),1.)
            self.assertGreater(rotation_reservation(side).distance_to(self.plate),1.)
        self.assertGreater(wheel_wall().distance_to(self.plate),2.)

    def test_square_brace_at_each_rear_foot(self):
        for side,sign in [('left',-1),('right',1)]:
            def patch(x0,x1,y0,y1,z0,z1):
                return box(*sorted((sign*x0,sign*x1)),y0,y1,z0,z1)
            # Solid transverse span, square end and flat top, no ramp
            # continuing down the inboard side of the exposed rear nut.
            web=patch(25.75,41.,44.,47.,23.,28.)
            self.assertAlmostEqual(overlap(self.floor,web),web.volume,places=4)
            self.assertLess(overlap(self.floor,patch(25.81,41.,44.,47.,28.01,34.)),1e-5)
            self.assertLess(overlap(self.floor,patch(38.6,41.,47.01,61.99,23.01,34.)),1e-5)
            end=patch(41.,41.05,44.,47.,23.,28.)
            self.assertAlmostEqual(overlap(self.mounts[side],end),end.volume,places=4)
            self.assertGreater(web.distance_to(dressed_lead(side)),1.15)
            socket=cyl(5.5,80.,at=(sign*47.,55.,28.))
            self.assertAlmostEqual(socket.distance_to(self.floor),1.5,places=4)

    def test_adapter_print_land(self):
        bed=b.import_step(ROOT/'cad/step/ups_adapter.step')
        lands=[f.area for f in bed.faces() if abs(f.center().Z)<1e-5 and f.normal_at().Z<-.999]
        self.assertGreater(sum(lands),2100.)
        self.assertAlmostEqual(bounds(bed)[1,2],24.,places=4)
        self.assertAlmostEqual(bounds(self.plate)[0,2],SEAT_Z,places=4)
        self.assertEqual(len(bed.solids()),1)

    def test_exposed_nuts_and_socket_path(self):
        self.assertEqual((FOOT_X,FOOT_Y,NUT_Z),(47.,(13.,55.),28.))
        for (x,y),(bolt,nut) in joints().items():
            side='right' if x>0 else 'left'
            mount=self.mounts[side]
            gauge=cyl(5.5,80.,at=(x,y,28.))
            for part in (self.floor,mount,dressed_lead(side),rotation_reservation(side)):
                self.assertLess(overlap(gauge,part),1e-5)
                self.assertLess(overlap(bolt,part),1e-5)
                self.assertLess(overlap(nut,part),1e-5)
            self.assertAlmostEqual(bounds(bolt)[1,2],32.,places=5)
            self.assertAlmostEqual(bounds(nut)[1,2],32.,places=5)
            land=cyl(3.,5.,at=(x,y,23.))-cyl(2.41,5.,at=(x,y,23.))
            self.assertAlmostEqual(overlap(mount,land),land.volume,places=4)
            self.assertGreater(overlap(nut.translate((0,0,-.1)),mount),.2)
            self.assertGreater(overlap(bolt.translate((0,0,.1)),self.floor),.2)
            self.assertGreater(overlap(gauge.translate((0,0,-.1)),mount),1.)

    def test_hub_seating_and_driver_order(self):
        for side,sign in [('left',-1),('right',1)]:
            mount=self.mounts[side]
            self.assertLess(overlap(self.floor,mount),1e-5)
            self.assertGreater(overlap(self.floor,mount.translate((-.1*sign,0,0))),1.)
            # The revised R14 bend retains the flattened hub fanout.
            lead=dressed_lead(side)
            self.assertGreater(wheel_wall().distance_to(lead),2.95)
            self.assertGreater(self.floor.distance_to(lead.solids()[1]),1.)
            gap,chassis_point,wire_point=self.floor.distance_to_with_closest_points(lead)
            self.assertAlmostEqual(chassis_point.Z,23.,places=4)
            self.assertAlmostEqual(gap,wire_point.Z-23.,places=5)
            self.assertAlmostEqual(gap,.70047,places=4)
            self.assertGreater(self.plate.distance_to(mount),1.)
            self.assertGreater((self.plate & box(-50,50,29,82,52.,62)).distance_to(mount),3.)
            self.assertGreater(self.plate.distance_to(lead),8.)

    def test_roof_and_nose(self):
        self.assertAlmostEqual(math.degrees(PITCH),10.28656,places=4)
        self.assertEqual((SIDE_R,FRONT_R,REAR_R),(18.,16.,30.))
        # The complete face is straight from the tangent to the floor.
        for d in (15,25,35,45,55,65):
            self.assertAlmostEqual(nose_y(d+4)-nose_y(d),4*S,places=6)
        faces=[f for f in self.shell.faces() if f.geom_type==b.GeomType.PLANE
               and f.center().Y < -70 and f.area>6400.]
        outer,inner=sorted(faces,key=lambda f:f.center().Y)
        np.testing.assert_allclose(tuple(outer.normal_at()),[0,-C,-S],atol=1e-6)
        np.testing.assert_allclose(tuple(inner.normal_at()),[0,C,S],atol=1e-6)
        self.assertAlmostEqual(outer.distance_to(inner),2.4,places=4)
        crown=self.floor & box(-26,26,-17,24,75,125)
        self.assertAlmostEqual(bounds(xf(crown,np.linalg.inv(move(z=MID)@PITCH_ROT)))[1,2],0.,places=4)
        header=box(-5.744,45.556,-18.198,-11.597,76.076,81.176)
        self.assertGreater(self.house.distance_to(header),4.)
        self.assertGreater(self.cradle.distance_to(header),.4)

    def test_snug_pitched_servo_seat(self):
        from cad_shoulder import servo_screw_axes
        frame=TILT@ref.ROBOT_FROM_TOWER
        gauge=box(-15.06,16.54,1.7,26.3,103.9,121.95)
        self.assertLess(overlap(self.floor,xf(gauge,frame)),1e-5)
        for delta in ((.02,0,0),(-.02,0,0),(0,.02,0),(0,-.02,0),(0,0,-.02)):
            self.assertGreater(overlap(self.floor,xf(gauge.translate(delta),frame)),.1)
        for side,y,z in servo_screw_axes():
            x=-15.06-2.2 if side<0 else 16.54
            bore=cyl(1.09,2.2,'x',(x,y,z))
            ring=cyl(1.8,2.2,'x',(x,y,z))-cyl(1.57,2.2,'x',(x,y,z))
            self.assertLess(overlap(self.floor,xf(bore,frame)),1e-5)
            self.assertAlmostEqual(overlap(self.floor,xf(ring,frame)),ring.volume,places=4)

    def test_shoulder_lead_notch_is_only_in_chassis(self):
        from cad_shoulder import cable_notch,tower_to_robot
        # In tower coordinates the straight cable-side edge is X−20.95.
        # The former relief took a further 4.95 mm out of the roof here.
        def placed(shape):
            return xf(tower_to_robot(shape),TILT)
        strip=placed(box(-25.85,-21.,2.,16.,TOWER_RIM_Z-WALL+.01,TOWER_RIM_Z-.01))
        self.assertAlmostEqual(overlap(strip,self.shell),strip.volume,places=4)
        gap=placed(box(-20.94,-20.41,2.,16.,TOWER_RIM_Z-3.,TOWER_RIM_Z+1.))
        self.assertLess(overlap(gap,self.shell),1e-5)
        self.assertLess(overlap(placed(cable_notch()),self.floor),1e-5)

    def test_whole_stack_turn_and_tier_heights(self):
        poses=board_poses()
        for name,original in stack_transforms().items():
            expected=move(-2.,-87.85,-5. if name=='ddsm_hat' else 0.)@np.diag([-1.,-1.,1.,1.])@original
            np.testing.assert_allclose(poses[name],expected)
        np.testing.assert_allclose(poses['pi5'][:3,:3]@[0,-1,0],[0,1,0])
        boot,lead=cable_gauges()['Pi USB-C power']
        self.assertAlmostEqual(bounds(boot)[0,1],-10.25,places=4)
        self.assertGreater(bounds(boot)[1,1],0.)
        for part in (boot,lead):
            for fixed in (self.floor,wheel_mount('right'),rotation_reservation('right')):
                self.assertGreater(part.distance_to(fixed),.5)
        fast=stack_fasteners()
        for i in range(1,5):
            lo,hi=bounds(fast[f'brass_lower_{i}'])
            self.assertAlmostEqual(hi[2]-lo[2],20.,places=4)
            lo,hi=bounds(fast[f'brass_upper_{i}'])
            self.assertAlmostEqual(hi[2]-SERVO_TOP,15.,places=4)
            self.assertAlmostEqual(SERVO_TOP-lo[2],5.,places=4)
        self.assertAlmostEqual(BEARING,76.176)
        self.assertAlmostEqual(CAM_Z,102.)
        self.assertAlmostEqual(MID,99.2)
        self.assertAlmostEqual(LIFT[2],116.71716,places=4)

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

    def test_v2_saddle_surfaces(self):
        for x in (-26.5,26.5):
            pad,=[f for f in self.cradle.faces() if abs(f.center().X-x)<.01
                  and abs(f.center().Y+53.375)<.1 and f.normal_at().Z>.99]
            lo,hi=bounds(pad)
            self.assertAlmostEqual(hi[0]-lo[0],4.,places=4)
            self.assertAlmostEqual(max(abs(lo[0]),abs(hi[0])),28.5,places=4)
            self.assertAlmostEqual(hi[1]-lo[1],15.75,places=4)
            self.assertAlmostEqual(hi[2]-lo[2],.82549,places=4)
            self.assertNotEqual(pad.geom_type,b.GeomType.PLANE)
            for y,z in [(-61.,90.320),(-58.,90.061),(-54.,89.824),(-49.,89.627),(-46.,89.539)]:
                self.assertTrue(self.cradle.is_inside((x,y,z-.01)))
                self.assertFalse(self.cradle.is_inside((x,y,z+.01)))

    def test_full_bed_back_and_pitched_openings(self):
        # Continuous flat band behind all three vent banks, right on Z0
        # after export. The tool path must not depend on a sacrificial bridge.
        strip=box(-45.,45.,-36.54,-33.96,BEARING,BEARING+1.95)
        self.assertAlmostEqual(overlap(strip,self.cradle),strip.volume,places=4)
        self.assertLess(self.cradle.volume,14000.)
        # The shifted -X PCB rail crosses the edge of the driver opening.
        # Preserve that rail and verify the rest of each opening is clear.
        rail=box(-11.8,-6.2,-37.,-33.,BEARING,TOP)
        for x in (-16.25,0.,11.75):
            opening=box(x-4.7,x+4.7,-36.6,-33.9,78.2,88.)
            self.assertLess(overlap(self.cradle,opening-rail),1e-5)
            self.assertAlmostEqual(overlap(self.cradle,opening),overlap(rail,opening),places=5)
            for offset in (-3.,0.,3.):
                ceiling=93.05-abs(offset)*5/4.75
                self.assertFalse(self.cradle.is_inside((x+offset,-35.,ceiling-.05)))
                self.assertTrue(self.cradle.is_inside((x+offset,-35.,ceiling+.05)))
        for x in (-40.,-35.25,-30.5,30.5,35.25,40.):
            self.assertLess(overlap(self.cradle,box(x-1.4,x+1.4,-36.6,-33.9,81.4,95.)),1e-5)

    def test_stack_mount_and_recessed_buttons(self):
        self.assertGreater(self.house.distance_to(self.shell),.5)
        self.assertAlmostEqual(self.house.distance_to(self.cradle),0.,places=5)
        self.assertLess(overlap(self.house,self.cradle),1e-5)
        self.assertGreater(self.house.distance_to(self.floor),1.)
        self.assertGreater(self.cradle.distance_to(self.shell),.5)
        self.assertEqual(len(self.cradle.solids()),1)
        self.assertAlmostEqual(self.cradle.distance_to(camera()),0.,places=5)
        fix=stack_fasteners()
        for i,(x,y) in enumerate(PI_HOLES,1):
            clamp=fix[f'stack_screw_{i}']
            self.assertLess(overlap(self.cradle,clamp),1e-5)
            self.assertGreater(overlap(self.cradle,clamp.translate((0,0,-.1))),.5)
            self.assertLess(overlap(self.cradle,cyl(2.4,60,at=(x,y,HAT_SEAT))),1e-5)
            self.assertAlmostEqual(bounds(self.cradle)[0,2],BEARING,places=5)
        for x in CAM_SCREWS:
            tap=camera_button(x)
            self.assertLess(overlap(tap,self.house),1e-5)
            self.assertLess(overlap(tap,self.shell),1e-5)
            self.assertLess(overlap(tap,self.cradle),1e-5)
            self.assertGreater(overlap(tap.translate((0,-.1,0)),self.cradle),1.)
            self.assertAlmostEqual(POST_BACK-bounds(tap)[1,1],.2,places=5)
            self.assertAlmostEqual(BACK-bounds(tap)[0,1],2.8,places=5)
            self.assertLess(overlap(self.cradle,cyl(3.19,2.,'y',(x,BACK+3.2,CAM_Z))),1e-5)
            self.assertGreater(overlap(self.cradle,cyl(3.3,2.,'y',(x,BACK+3.2,CAM_Z))),1.)

    def test_front_tower_anchor(self):
        x,z=GEM_AXIS
        screw=tower_screw()
        self.assertLess(overlap(screw,self.cradle),1e-5)
        self.assertAlmostEqual(overlap(screw,self.floor),math.pi*(1.5**2-1.25**2)*4.5,places=4)
        self.assertGreater(overlap(screw.translate((0,.1,0)),self.cradle),.5)
        self.assertLess(overlap(cyl(1.24,6.39,'y',(x,GEM_FACE,z)),self.floor),1e-5)
        self.assertGreater(overlap(cyl(1.24,6.6,'y',(x,GEM_FACE,z)),self.floor),.8)
        driver=cyl(4.,90.,'y',(x,GEM_FACE-GEM_GRIP-90.,z))
        self.assertGreater(driver.distance_to(self.floor),1.)
        self.assertLess(overlap(self.cradle,driver),1e-5)
        self.assertLess(overlap(self.cradle,cyl(2.4,55.,at=(-9.,-14.95,HAT_SEAT))),1e-5)
        self.assertLess(overlap(self.shell,screw),1e-5)
        # Measured rim interference for the new off-centre anchor.
        self.assertAlmostEqual(overlap(self.cradle.translate((0,0,20)),self.floor),.273734,places=4)
        self.assertLess(overlap(self.cradle.translate((0,-4,20)),self.floor),1e-5)

    def test_flush_backplate_and_perimeter_seam(self):
        # Compare the actual STEP rear faces, not the assembly datums.
        def rear_face(part):
            return max((f for f in part.faces() if f.geom_type==b.GeomType.PLANE
                        and f.normal_at().Y>.9999 and f.center().Y>-35.),key=lambda f:f.area)
        panel,rim=map(rear_face,(self.cradle,self.house))
        self.assertAlmostEqual(panel.center().Y,rim.center().Y,places=5)
        self.assertAlmostEqual(panel.center().Y,POST_BACK,places=5)
        self.assertAlmostEqual(panel.distance_to(rim),.4,places=4)
        # The upper corners share the surround's arc centre. Sample the
        # curved reveal, including the tangent onto the vertical sides.
        for sign in (-1,1):
            for theta in np.linspace(0,math.pi/3,9):
                for radius,occupied in ((9.,(True,False)),(9.25,(False,False)),(9.5,(False,True))):
                    q=(sign*(36+radius*math.cos(theta)),POST_BACK-.3,CAM_Z+3.05+radius*math.sin(theta))
                    self.assertEqual((self.cradle.is_inside(q),self.house.is_inside(q)),occupied)

    def test_through_vents_and_fin_webs(self):
        # Pass a real gauge from outside into the camera air gap. Check
        # full-depth material next to each slot, not just the surface.
        centres=sorted(VENT_X)
        self.assertEqual(len(centres),13)
        for x in centres:
            clear=box(x-1.4,x+1.4,BACK+.05,POST_BACK+1,VENT_Z-6.9,VENT_Z+6.9)
            self.assertLess(overlap(self.cradle,clear),1e-5)
            for z in (VENT_Z-7.05,VENT_Z+7.05):
                self.assertLess(overlap(self.cradle,cyl(1.44,6,'y',(x,BACK+.05,z))),1e-5)
        for a,c in zip(centres,centres[1:]):
            if c-a>5:continue  # solid screw islands between the three banks
            x=(a+c)/2
            web=box(x-.9,x+.9,POST_BACK-2.6,POST_BACK,VENT_Z-6.9,VENT_Z+6.9)
            self.assertAlmostEqual(overlap(web,self.cradle),web.volume,places=4)
        gap=box(-16.,16.,BACK+.01,POST_BACK-2.61,99.-DROP,116.-DROP)
        self.assertLess(overlap(gap,self.cradle),1e-5)

    def test_camera_wrap_and_right_angle_exit(self):
        # Both the brow and rounded ends grow with the V2 body.
        self.assertAlmostEqual(CAM_FACE-POD_NOSE,1.3,places=4)
        for y,h in [(-69.,10.46),(-66.,11.04),(-62.,11.61),(-57.,12.05),(-52.,12.30),(-49.,12.40)]:
            for offset,material in [(.40,False),(.50,True),(2.45,True),(2.55,False)]:
                self.assertEqual(self.house.is_inside((0.,y,CAM_Z+h+offset)),material)
                for sign in (-1,1):
                    for theta in ([0.,.65,-.65] if y<-61.5 else [0.,.65]):
                        radius=h-.45+offset
                        # The inner arc wraps low down; the outside stays
                        # square at the bottom where it lands on the roof.
                        expected=material or (theta<0 and offset>2.5)
                        self.assertEqual(self.house.is_inside((sign*(32.84+radius*math.cos(theta)),
                            y,CAM_Z+radius*math.sin(theta))),expected)
        for d in (PORT_DEPTH-.15,PORT_DEPTH,PORT_DEPTH+.15):
            self.assertLess(overlap(self.shell,elbow(d)),1e-5)
            self.assertLess(overlap(self.house,elbow(d)),1e-5)
        self.assertLess(overlap(camera(),elbow()),1e-5)
        self.assertGreater(overlap(self.house,elbow().translate((-4.,0,0))),1.)

    def test_no_wings_and_lower_corners_square(self):
        self.assertAlmostEqual(self.shell.distance_to(self.house),.55,places=4)
        lo,hi=bounds(self.house)
        self.assertAlmostEqual(hi[0]-lo[0],95.,places=4)
        for sign in (-1,1):
            self.assertTrue(self.house.is_inside((sign*47.45,POD_NOSE+.1,TRIM_BOTTOM+.05)))
            self.assertFalse(self.house.is_inside((sign*47.45,POD_NOSE+.1,CROWN_Z-.05)))
            for u,v in [(48.1,-62.),(55.,-62.),(57.,-49.),(59.5,-62.)]:
                self.assertTrue(self.shell.is_inside((sign*u,v,roof(v)-.6)))
                self.assertFalse(self.house.is_inside((sign*u,v,roof(v)-.6)))

    def test_open_bottom_no_usb_aperture(self):
        self.assertLess(overlap(self.house,box(-43,43,-43,-32,90.-DROP,116.-DROP)),1e-5)
        for u in (-46.,46.):
            skin=box(u-.2,u+.2,-48,-34.1,93.-DROP,112.-DROP)
            self.assertAlmostEqual(overlap(self.house,skin),skin.volume,places=4)
        self.assertLess(overlap(cyl(2.9,23.,at=(CORD_X,PORT_Y,80.-DROP)),self.cradle),1e-5)
        self.assertGreater(elbow().distance_to(self.cradle),.7)

    def test_last_on_trim_and_concealed_cams(self):
        # Only the lower cams and rear detents may need outward motion.
        for d in (40,36,29,20,16,14,10,6,5,4.8,3,1,.1,0):
            trim=self.house.translate((0,-d,0))
            self.assertGreater(trim.distance_to(self.shell),.5,d)
            self.assertGreater(trim.distance_to(elbow()),1.,d)
            self.assertGreater(trim.distance_to(camera()),.4,d)
            hit=trim & self.cradle
            if d==0 or d>=16:
                self.assertLess(overlap(trim,self.cradle),1e-5)
            else:
                self.assertEqual(len(hit.solids()),4 if d<4.83 else 2)
                for s in hit.solids():
                    lo,hi=bounds(s)
                    x0,x1=sorted((abs(lo[0]),abs(hi[0])))
                    if lo[2]>93:
                        self.assertTrue(44.719<=x0<x1<=45.051)
                        self.assertLess(hi[2],98.19)
                    else:
                        self.assertTrue(28.049<=x0<x1<=28.501)
                        self.assertLess(hi[2],CAM_BOTTOM)
        # Positive stop against the two saddle toes on over-insertion.
        self.assertGreater(overlap(self.house.translate((0,.6,0)),self.cradle),1.)

    def test_four_cam_seats_and_stops(self):
        for sign in (-1,1):
            beam=self.house & box(*sorted((sign*27.,sign*32.)),-57.,-52.,86.,89.1)
            self.assertAlmostEqual(np.ptp(bounds(beam)[:,0]),2.25,places=4)
            for x0,x1,y0,y1,z0,z1 in [(27.,32.,-50.,-44.,86.9,89.1),
                                      (44.,48.,-40.,-34.,92.,99.)]:
                gauge=box(*sorted((x0*sign,x1*sign)),y0,y1,z0,z1)
                tip=self.house & gauge
                mate=self.cradle & gauge
                self.assertAlmostEqual(tip.distance_to(mate),0.,places=5)
                self.assertLess(overlap(tip,mate),1e-5)
                for delta in [(0,.01,0),(0,-.01,0),(-sign*.01,0,0),(0,0,.01),(0,0,-.01)]:
                    self.assertGreater(overlap(tip.translate(delta),mate),1e-4)
            # The 0.33 mm pocket is a recess, not a wall thickness.
            back=box(*sorted((sign*42.5,sign*44.71)),-38.6,-35.1,93.,98.2)
            self.assertAlmostEqual(overlap(self.cradle,back),back.volume,places=4)

    def test_no_front_service_opening(self):
        # The raked surface should intersect a forward ray across the old
        # battery opening. It is one uninterrupted wall up to the new cowl.
        for x in (-36,0,36):
            for z in (28,48,68):
                self.assertGreater(overlap(self.shell,box(x-1,x+1,-92,-64,z-1,z+1)),8.)

    def test_camera_insertion_without_cable(self):
        # Fit the camera from above, then slide the tapered surround over
        # the stationary camera. The opposite order should now be blocked.
        cam=camera()
        for lift in (0,.2,1,3,7,15,25,35):
            self.assertLess(overlap(cam.translate((0,0,lift)),self.cradle),1e-5,lift)
        for offset in (0,.2,1,2,4,5,7,10,15,20,25,30,32,34,36,40):
            self.assertLess(overlap(self.house.translate((0,-offset,0)),cam),1e-5,offset)
        self.assertGreater(overlap(self.house,cam.translate((0,-4.,0))),1.)

    def test_two_plain_panel_bores(self):
        self.assertEqual(BUTTON,(-9.,42.,11.8))
        self.assertEqual(BARREL,(9.,42.,7.55))
        for x,d in [(-9.,11.8),(9.,7.55)]:
            def plug(r):return cyl(r,2.4,'y',(x,83.6,42.))
            self.assertLess(overlap(plug(d/2),self.shell),1e-5)
            land=plug(d/2+2.)-plug(d/2)
            self.assertFalse(land-self.shell)
            self.assertAlmostEqual(overlap(land,self.shell),land.volume,places=4)
            # Each wall is a circle, not a slot or a polygonal approximation.
            bores=[f for f in self.shell.faces() if f.geom_type==b.GeomType.CYLINDER
                   and abs(f.radius-d/2)<1e-5 and abs(f.axis_of_rotation.direction.Y)>.9999
                   and abs(f.axis_of_rotation.position.X-x)<1e-5
                   and abs(f.axis_of_rotation.position.Z-42.)<1e-5]
            self.assertAlmostEqual(sum(f.area for f in bores),math.pi*d*2.4,places=4)
        self.assertTrue(self.shell.is_inside((0,85,52.5)))
        self.assertTrue(self.shell.is_inside((0.,85,42.)))

    def test_case_descent_controls_removed(self):
        # Neither rear accessory can travel through the UPS. Both boxes
        # enclose the whole vertical translation, not just the final position.
        tail=box(-46.5,46.5,UPS_Y-30,UPS_Y+30,HEM-.5,LID_Z+ACRYLIC)
        front=box(-31.56,56.96,-68.47,-9.81,HEM-.5,81.18)
        self.assertLess(overlap(tail,self.shell),1e-5)
        self.assertLess(overlap(front,self.shell),1e-5)
        for gauge in keepouts().values():
            self.assertGreater(overlap(tail,gauge),1.)

    def test_shell_lifts_past_fixed_housing(self):
        fixed=b.Compound(children=[self.house,self.cradle,camera(),elbow(),
            *(camera_button(x) for x in CAM_SCREWS)])
        for z in (0,.5,1,2,3,5,7,10,13,15,17,21,25,29,32,36,40):
            self.assertGreater(self.shell.translate((0,0,z)).distance_to(fixed),.5,z)
        # Negative control: lateral misalignment at the front lip.
        self.assertGreater(overlap(self.shell.translate((1.,0.,15)),self.house),.1)

    def test_two_rear_locks_and_release_pockets(self):
        for sign in (-1,1):
            def zone(x0,x1,y0,y1,z0,z1):
                return box(*sorted((sign*x0,sign*x1)),y0,y1,z0,z1)
            # Independent gauges on the exported parts, in robot coordinates.
            tooth=zone(56.5,61.05,76.3,76.95,19.05,19.9)
            self.assertAlmostEqual(overlap(tooth,self.shell),tooth.volume,places=5)
            beam=zone(42.,61.05,76.3,78.15,20.,23.)
            self.assertAlmostEqual(overlap(beam,self.floor),beam.volume,places=5)
            self.assertAlmostEqual(tooth.distance_to(beam),.10,places=5)
            # The pad must rest on the fixed floor, not just the moving tongue.
            pad=zone(56.,62.,79.7,80.9,22.9,23.)
            self.assertAlmostEqual(overlap(pad,self.floor),pad.volume,places=5)
            self.assertAlmostEqual(overlap(pad.translate((0,0,.1)),self.shell),pad.volume,places=5)
            # Clearance gauge: move the working end rearward, not the hook.
            # This models available space, not a predicted loaded shape.
            end=zone(53.,61.05,76.3,78.15,20.,23.)
            released=end.translate((0,.85,0))
            stationary=self.floor-end
            self.assertLess(overlap(released,stationary),1e-5)
            for lift in (.25,1,2,3,4):
                raised=self.shell.translate((0,0,lift))
                self.assertGreater(overlap(raised,end),.05)
                self.assertLess(overlap(raised,released),1e-5)

    def test_rear_seats_limit_shift_and_lift(self):
        # The teeth stop lifting, the pad stops compression and the fixed
        # edges of the slots take up horizontal play. No front hooks remain.
        for sign in (-1,1):
            x=sign*59
            clip=self.shell & box(x-3.2,x+3.2,72.,84.,17.,30.)
            self.assertLess(overlap(clip,self.floor),1e-5)
            self.assertLess(overlap(clip.translate((0,0,.08)),self.floor),1e-5)
            for delta in [(0,0,.15),(0,0,-.05),(.25,0,0),(-.25,0,0),(0,.25,0),(0,-.25,0)]:
                self.assertGreater(overlap(clip.translate(delta),self.floor),.05,delta)
            self.assertLess(overlap(self.shell,box(x-4,x+4,-67,-56,17.,24.)),1e-5)

    def test_short_receiver_spans(self):
        for sign in (-1,1):
            for x,y in [(71.,-62.),(74.4,-60.),(38.,75.6),(41.,78.8)]:
                self.assertTrue(self.floor.is_inside((x*sign,y,21.5)))
            for x,y in [(71.,-59.4),(74.35,-59.4),(42.1,75.6),(42.1,78.825)]:
                self.assertFalse(self.floor.is_inside((x*sign,y,21.5)))
            # Slot ends and free ends, independent of the generator constants.
            self.assertTrue(self.floor.is_inside((sign*73.,-44.51,21.5)))
            self.assertFalse(self.floor.is_inside((sign*73.,-44.49,21.5)))
            self.assertTrue(self.floor.is_inside((sign*61.04,77.,21.5)))
            self.assertFalse(self.floor.is_inside((sign*61.06,77.,21.5)))

    def test_short_receiver_release_gauges(self):
        # Curved clearance gauges, not stiffness or load predictions. Compare
        # the moving spans with the actual stationary rim and swept teeth.
        for rear in (False,True):
            root,tip,travel=(42.7,61.05,1.16) if rear else (-58.6,-44.5,1.4)
            def span(stroke):
                def edges(d):
                    u=(d-root)/(tip-root)
                    shift=stroke*u*u*(3-u)/2
                    if rear:return [(d,y+shift,20.) for y in (76.3,78.15)]
                    bearing=73.7+.35*min(1.,max(0.,(d+50.5)/3.))
                    return [(x-shift,d,20.) for x in (71.9,bearing)]
                points=[edges(d) for d in sorted({*np.linspace(root,tip,15),
                    *([56.5,59.] if rear else [-50.5,-47.5])})]
                a,c=zip(*points)
                wire=b.Wire.make_polygon([*a,*reversed(c)])
                return b.Solid.extrude(b.Face(wire),(0,0,3.))
            rest,flex=span(0),span(travel)
            for sign in (-1,1):
                def hand(part):return part if sign==1 else part.mirror(b.Plane.YZ)
                self.assertAlmostEqual(overlap(self.floor,hand(rest)),rest.volume,places=4)
                self.assertLess(overlap(self.floor-hand(rest),hand(flex)),1e-5)
                for lift in (0.,.5,1.,2.,3.,4.):
                    raised=self.shell.translate((0,0,lift))
                    self.assertLess(overlap(raised,hand(flex)),1e-5)

    def test_only_snap_ramps_interfere_during_release(self):
        # Bound all four intentional contacts: 5 mm rear and 6 mm side cams.
        for lift in (0,1,2,3,4,5,10,20,45,75,95):
            hit=self.shell.translate((0,0,lift)) & self.floor
            solids=[] if not hit else [s for s in hit.solids() if s.volume>1e-6]
            if not 0<lift<5:
                self.assertFalse(solids,lift)
                continue
            self.assertEqual(len(solids),4,lift)
            self.assertEqual({(np.sign(s.center().X),s.center().Y>70) for s in solids},
                             {(sign,rear) for sign in (-1,1) for rear in (True,False)})
            for solid in solids:
                lo,hi=bounds(solid)
                left,right=sorted([abs(lo[0]),abs(hi[0])])
                if solid.center().Y>70:
                    self.assertGreaterEqual(left,CLIP_X-CLIP_HALF-.001)
                    self.assertLessEqual(right,CLIP_X+CLIP_HALF+.001)
                    self.assertGreaterEqual(lo[1],BEAM_Y-.001)
                    self.assertLessEqual(hi[1],BEAM_Y+CAM_THROW+.001)
                else:
                    self.assertGreaterEqual(left,SIDE_X-1.95-SIDE_THROW-.001)
                    self.assertLessEqual(right,SIDE_X-1.95+.001)
                    self.assertGreaterEqual(lo[1],SIDE_BOSS_Y-3.001)
                    self.assertLessEqual(hi[1],SIDE_BOSS_Y+3.001)
                self.assertGreaterEqual(lo[2],HEM-.001)
                self.assertLessEqual(hi[2],HEM+3.001)

if __name__=='__main__':unittest.main()
