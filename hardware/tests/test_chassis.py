"""Chassis, caster socket, underside Pi fasteners and direct pack seat."""
import unittest
from _common import HAS_CAD, ROOT, manifest, robot_parts, brace_crown


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        custom = [p["id"] for p in manifest()["parts"] if p["source_frame"] == "robot"]
        cls.parts = robot_parts(*custom)

    def test_floor_down_ceilings(self):
        """Check the full caster seat minus its four holes, plus four counterbores."""
        import build123d as b
        from math import pi
        from cad_pi5 import PI_HOLES
        from cad_hat_mount import bottom_fixing
        for p in manifest()["parts"]:
            if p["id"] != "chassis":
                continue
            shape = b.import_step(ROOT / p["file"])
            seats = crowns = 0
            head_seats = {(x,y,bottom_fixing(x,y)[1]) for x,y in PI_HOLES}
            for face in shape.faces():
                c = face.center()
                if c.Z < .05:
                    continue
                nz = face.normal_at(c).Z
                if nz > -.72:
                    continue
                xyz = [v-row[3] for v,row in zip(c,p['bed_from_source'])]
                if face.geom_type==b.GeomType.PLANE and nz<-.99999:
                    if abs(xyz[2]-27)<1e-4:
                        self.assertEqual(len(face.inner_wires()),4)
                        self.assertAlmostEqual(face.area,pi*(17.6**2-3*1.25**2-2.7**2),places=3)
                        seats += 1
                    else:
                        head_seats.remove(tuple(round(v,4) for v in xyz))
                        self.assertEqual(len(face.inner_wires()),1)
                        self.assertAlmostEqual(face.area,pi*(2.7**2-1.45**2),places=3)
                else:
                    self.assertTrue(brace_crown(face,xyz),f"Unsupported face at {c}")
                    crowns += 1
            self.assertEqual(seats,1)
            self.assertFalse(head_seats)
            self.assertEqual(crowns,27)

    def test_purchased_parts_clear_every_printed_part(self):
        from cad_custom import caster_envelopes
        from cad_hatch import pack
        from validate_liners import collision
        hardware = caster_envelopes()
        hardware["pack"] = pack()
        for name, solid in hardware.items():
            for part, shape in self.parts.items():
                self.assertLess(collision(solid, shape), 1e-5, f"{name} / {part}")
        names = sorted(hardware)
        for i, a in enumerate(names):
            for c in names[i+1:]:
                self.assertLess(collision(hardware[a], hardware[c]), 1e-5, f"{a} / {c}")

    def test_bottom_screw_paths_and_caster_sequence(self):
        from cad_common import cyl
        from cad_custom import caster_envelopes
        from cad_hat_mount import hardware, bottom_fixing
        from cad_pi5 import PI_HOLES
        from validate_liners import collision
        caster=caster_envelopes()['rear_caster']
        bought=hardware()
        for i,(x,y) in enumerate(PI_HOLES,1):
            underside,z,length=bottom_fixing(x,y)
            self.assertEqual(length,6.)
            self.assertAlmostEqual(z-underside,7.9 if i==3 else 14.9)
            path=cyl(2.65,z+50,at=(x,y,-50))
            self.assertLess(collision(path,self.parts['chassis']),1e-5)
            self.assertEqual(collision(path,caster)>1.,i==3)
            screw=bought[f'pi_screw_{i}']
            self.assertLess(collision(screw,caster),1e-5)
            if i==3:
                self.assertAlmostEqual(screw.distance_to(caster),6.3,places=4)
                self.assertGreater(collision(screw.translate((0,0,-6.4)),caster),1.)

    def test_integral_caster_socket(self):
        from cad_common import cyl
        from cad_custom import caster_envelopes
        from validate_liners import collision
        self.assertNotIn('caster_mount',self.parts)
        floor=self.parts['chassis']
        self.assertEqual(len(floor.solids()),1)
        # A clear straight insertion from below and a continuous load path
        # all around the pocket, including along the clipped rear edge.
        self.assertLess(collision(floor,cyl(17.59,8,at=(0,-62,19))),1e-5)
        ring=cyl(18.95,9,at=(0,-62,20))-cyl(17.61,9,at=(0,-62,20))
        self.assertAlmostEqual(collision(floor,ring),ring.volume,places=3)
        caster=caster_envelopes()['rear_caster']
        self.assertGreater(collision(floor,caster.translate((0,0,.1))),80)

    def test_large_caster_tappers_and_unchanged_small_pattern(self):
        from cad_common import cyl
        from cad_fixings import caster_screws, caster_seats
        from datums import ANTITIP_HOLES, CASTER_PTS
        from validate_liners import collision
        floor=self.parts['chassis']
        self.assertEqual(ANTITIP_HOLES,[(-7.75,48.),(7.75,48.)])
        for x,y in ANTITIP_HOLES:
            self.assertLess(collision(cyl(1.24,5,at=(x,y,19)),floor),1e-5)
            self.assertGreater(collision(cyl(1.26,5,at=(x,y,19)),floor),.1)
        for (x,y),screw,seat in zip(CASTER_PTS,caster_screws(),caster_seats(),strict=True):
            self.assertAlmostEqual(screw.bounding_box().size.Z,8.)
            self.assertAlmostEqual(screw.bounding_box().max.Z,31.4)
            self.assertLess(collision(seat,screw),1e-5)
            self.assertGreater(collision(seat,screw.translate((0,0,.1))),1.)
            self.assertLess(collision(cyl(1.24,4.8,at=(x,y,27)),floor),1e-5)
            self.assertGreater(collision(cyl(1.26,4.8,at=(x,y,27)),floor),.1)

    def test_casters_meet_their_mount_faces(self):
        from cad_custom import caster_envelopes
        from params import CASTER_MOUNT_Z, CASTER_H, ANTITIP_MOUNT_Z, ANTITIP_H, GROUND, FLOOR_Z0
        c = caster_envelopes()
        self.assertAlmostEqual(c["rear_caster"].distance_to(self.parts["chassis"]), 0, places=5)
        self.assertAlmostEqual(c["front_caster"].distance_to(self.parts["chassis"]), 0, places=5)
        self.assertAlmostEqual(CASTER_MOUNT_Z - CASTER_H, GROUND)
        self.assertEqual(ANTITIP_MOUNT_Z, FLOOR_Z0)
        self.assertAlmostEqual(ANTITIP_MOUNT_Z - ANTITIP_H - GROUND, 1.1)

    def test_pack_support_and_independent_rear_exit(self):
        from cad_hatch import pack,pack_sweep,keeper
        from cad_hat_mount import hardware
        from validate_liners import collision
        self.assertAlmostEqual(pack().distance_to(self.parts['chassis']),0.)
        for name,part in {**self.parts,**hardware()}.items():
            self.assertLess(collision(keeper(),part),1e-5,name)
            if name!='body_front_panel':
                self.assertLess(collision(pack_sweep(),part),1e-5,name)
        self.assertGreater(collision(pack_sweep(),self.parts['body_front_panel']),10.)

if __name__ == "__main__":
    unittest.main()
