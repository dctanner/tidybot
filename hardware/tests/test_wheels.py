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


if __name__=='__main__': unittest.main()
