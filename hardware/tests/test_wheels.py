"""DDSM210 wheel, mounting plane, wire exit, ground and side enclosure."""
import unittest
from _common import HAS_CAD, manifest, validation

if HAS_CAD:
    import numpy as np
    import cad_wheels as w
    from cad_common import cyl
    from release_step import orient, placement_ok
    from validate_liners import collision
    from validate_wheels import nominal_ground


class Evidence(unittest.TestCase):
    def test_wheel_and_enclosure_reports_match_release(self):
        m=manifest()['parts'];r=validation('wheels');e=validation('liners')
        self.assertEqual(r['step_sha256'],{p['id']:p['sha256'] for p in m})
        self.assertEqual(e['step_sha256'],{p['id']:p['sha256'] for p in m if p['source_frame']=='robot'})
        self.assertTrue(r['passed_geometry'] and e['passed'])
        self.assertGreater(len(r['holds']),0)
        self.assertEqual(sum(i['check'].startswith('shell covers ') for i in e['checks']),50)
        self.assertEqual(sum(i['check'].startswith('vendor 6mm pilot ') for i in r['checks']),6)
        self.assertEqual(sum('to fixed flat' in i['check'] for i in r['checks']),4)
        self.assertEqual(sum('vertical bearing probe' in i['check'] for i in r['checks']),4)
        for label,expected in [('KA2.5 entry',5.),('KA2.5 bottom',1.),('KA2.5 straight',2.)]:
            readings=[i['value'] for i in r['checks'] if i['check'].startswith(label)]
            self.assertEqual(len(readings),6)
            for v in readings: self.assertAlmostEqual(v,expected,places=4)
        self.assertEqual([i['value'] for i in r['checks'] if i['check'].startswith('wheel ')
                          and 'beyond nut' in i['check']], [2.]*4)


@unittest.skipUnless(HAS_CAD,'needs the CAD environment')
class Geometry(unittest.TestCase):
    def test_both_upper_flats_seat_under_vertical_load(self):
        self.assertEqual(max(w.MOUNT_YZ, key=lambda p:p[1]),(w.AXLE_Y,w.AXLE_Z+9.))
        for side in ('left','right'):
            hub=w.purchased_wheel(side,'stationary').solids()[0]
            for d in (-1,1):
                rib=w.handed(w.hub_stop(d),side)
                self.assertLess(collision(rib,hub),1e-5)
                self.assertGreater(collision(rib.translate((0,0,-.02)),hub),.17)
                self.assertGreater(rib.translate((0,0,.2)).distance_to(hub),.09)

    def test_countersunk_heads_stop_at_recess_not_on_bore(self):
        for side,sign in [('left',-1),('right',1)]:
            m=w.wheel_mount(side)
            for y,z in w.MOUNT_YZ:
                screw=w.handed(w.hub_screw(y,z),side)
                self.assertAlmostEqual(screw.bounding_box().size.X,12.,places=5)
                self.assertLess(collision(screw,m),1e-5)
                self.assertGreater(collision(screw.translate((sign*.1,0,0)),m),.1)
                blunt=w.handed(cyl(2.5,8,'x',(w.KA_TOP_X-8,y,z)),side)
                self.assertGreater(collision(blunt,m),.01)
                # A straight Ø3.68 head cannot pass the cone.
                plug=w.handed(cyl(1.84,6,'x',(41,y,z)),side)
                self.assertGreater(collision(plug,m),.1)

    def test_vendor_mount_face_and_pilot_negative_control(self):
        for side in ('left','right'):
            t=w.robot_from_vendor(side)
            self.assertAlmostEqual(np.linalg.det(t[:3,:3]),1.)
            fixed=w.purchased_wheel(side,'stationary')
            for y,z in w.MOUNT_YZ:
                pilot=w.handed(cyl(1.14,5.9,'x',(w.WHEEL_MOUNT_X+.05,y,z)),side)
                self.assertLess(collision(pilot,fixed),1e-5)
                self.assertGreater(collision(pilot.translate((0,.8,0)),fixed),1.)
            self.assertTrue(w.purchased_wheel(side,'rotor').is_valid)

    def test_mount_bed_and_dressed_wire_clearance(self):
        for side in ('left','right'):
            mount=w.wheel_mount(side);oriented,_=orient('wheel_mount_'+side,mount)
            self.assertTrue(placement_ok(oriented) and mount.is_valid)
            self.assertEqual(len(mount.solids()),1)
            self.assertLess(collision(w.dressed_lead(side),mount),1e-5)
            self.assertLess(collision(w.rotation_reservation(side),mount),1e-5)
            self.assertAlmostEqual(oriented.bounding_box().size.Z,14.)
            # Neither direction can turn freely once the stop gap closes.
            import build123d as b
            hub=w.purchased_wheel(side,'stationary').solids()[0]
            for angle in (-2.,2.):
                turned=hub.rotate(b.Axis((0,w.AXLE_Y,w.AXLE_Z),(1,0,0)),angle)
                self.assertGreater(collision(turned,mount),.01)

    def test_caster_mount_faces_set_ground_contact(self):
        self.assertEqual(nominal_ground(),dict(ground_z=-2,rear_contact_error_mm=0,anti_tip_gap_mm=1.1,floor_clearance_mm=22))
        wrong=nominal_ground(rear_mount_z=29,front_mount_z=22.9)
        self.assertEqual((wrong['rear_contact_error_mm'],wrong['anti_tip_gap_mm']),(2,4))

    def test_upper_contact_on_both_sides_of_each_cable(self):
        import build123d as b
        from cad_common import box
        from _common import robot_parts
        parts=robot_parts('chassis',*w.PRINTABLE_IDS)
        floor=parts['chassis']
        for side,sign in [('right',1),('left',-1)]:
            mount=parts['wheel_mount_'+side]
            axis=b.Axis((sign*w.BACK_X,w.AXLE_Y,23),(0,1,0))
            for y in (25.,43.):
                # Each land has to resist an inward tilt at the upper
                # edge, not merely touch the mount down at the foot.
                land=w.handed(box(40.,41.,y-3,y+3,34.5,47.75),side)
                # The 6 mm face narrows to 5.75 mm one mm behind it.
                self.assertAlmostEqual(collision(floor,land),13.25*(6+5.75)/2,places=4)
                face,=[f for f in floor.faces() if abs(f.center().X-sign*41)<1e-5
                       and abs(f.center().Y-y)<1e-5]
                self.assertAlmostEqual(face.area,79.5,places=4)
                self.assertLess(collision(land,mount),1e-5)
                self.assertGreater(collision(land,mount.rotate(axis,-sign*.5)),12.)
                self.assertLess(collision(land,mount.rotate(axis,sign*.5)),1e-5)
            lane=w.handed(box(32,41,28,40,24.6,62),side)
            self.assertLess(collision(floor,lane),1e-5)
            self.assertGreater(w.dressed_lead(side).solids()[-1].distance_to(floor),1.)

    def test_each_wall_continues_to_the_tower_and_floor(self):
        from _common import robot_parts
        from cad_common import box
        from cad_wheel_braces import wheel_braces
        from cad_shoulder import shoulder_tower_features
        floor=robot_parts('chassis')['chassis']
        tower,cuts=shoulder_tower_features()
        tower=tower.cut(*cuts)
        walls=list(wheel_braces())
        self.assertEqual(len(walls),4)
        for wall in walls:
            core=wall & box(-42,42,0,47,27,47)
            self.assertGreater(collision(core,tower),100.)
            # Trim the intended vaulted void before comparing with STEP.
            solid=core.cut(cuts[0])
            self.assertAlmostEqual(collision(solid,floor),solid.volume,delta=.01)
            # The foot intersects the same vault above Z23. The remaining
            # material must be continuous through the floor along the run.
            foot=(wall & box(-42,42,0,47,22.91,23.25)).cut(cuts[0])
            self.assertEqual(len(foot.solids()),1)
            self.assertAlmostEqual(collision(foot,floor),foot.volume,delta=.01)

    def test_axle_battery_and_connector_bay(self):
        from cad_hatch import pack, keeper, input_connector, balance_connector
        from params import LIFT_Y, CASTER_Y, ANTITIP_Y
        from _common import robot_parts
        from release_step import bounds
        self.assertEqual(w.AXLE_Y-LIFT_Y,30)
        self.assertEqual(w.AXLE_Y-CASTER_Y,96)
        self.assertEqual(ANTITIP_Y-w.AXLE_Y,14)
        battery=pack()
        np.testing.assert_allclose(tuple(battery.center()),(0.,65.5,46.),atol=1e-6)
        self.assertGreater(w.AXLE_Y+w.WHEEL_RADIUS-bounds(battery)[0,1],16.)
        parts=robot_parts('chassis','body_shell','wheel_mount_left','wheel_mount_right')
        for side in ('left','right'):
            reserve=w.rotation_reservation(side)
            self.assertGreater(reserve.distance_to(parts['body_shell']),.8)
            self.assertGreater(battery.distance_to(reserve),5.)
            self.assertAlmostEqual(battery.distance_to(parts['wheel_mount_'+side]),1.,places=4)
            self.assertLess(bounds(w.dressed_lead(side))[1,1],bounds(battery)[0,1])
        for allowance in (input_connector,balance_connector):
            self.assertLess(bounds(allowance())[1,1],bounds(battery)[0,1])
            for solid in (battery,keeper(),*parts.values()):
                self.assertLess(collision(allowance(True),solid),1e-5)
        # A straight pull at the stowed height would go through the pack.
        self.assertGreater(collision(input_connector().translate((0,25,0)),battery),1.)


if __name__=='__main__': unittest.main()
