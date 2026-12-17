"""Chassis, caster mount, Pi deck and fixed hatch shelf."""
import unittest
from _common import HAS_CAD, ROOT, manifest, robot_parts, brace_crown


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        custom = [p["id"] for p in manifest()["parts"] if p["source_frame"] == "robot"]
        cls.parts = robot_parts(*custom)

    def test_only_rear_caster_seat_needs_bed_support(self):
        """One deliberately supported flat ceiling and the short lattice crowns."""
        import build123d as b
        for p in manifest()["parts"]:
            if p["id"] != "chassis":
                continue
            shape = b.import_step(ROOT / p["file"])
            seats = crowns = 0
            for face in shape.faces():
                c = face.center()
                if c.Z < .05:
                    continue
                nz = face.normal_at(c).Z
                if nz > -.72:
                    continue
                xyz = [v-row[3] for v,row in zip(c,p['bed_from_source'])]
                if face.geom_type==b.GeomType.PLANE and nz<-.99999:
                    for v,expected in zip(xyz,(0,-62,27)):
                        self.assertAlmostEqual(v,expected,places=4)
                    self.assertEqual(len(face.inner_wires()),3)
                    self.assertAlmostEqual(face.area,3.14159265359*(17.6**2-3*1.4**2),places=3)
                    seats += 1
                else:
                    self.assertTrue(brace_crown(face,xyz),f"Unsupported face at {c}")
                    crowns += 1
            self.assertEqual(seats,1)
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

    def test_slide_keys_drop_then_lock(self):
        from cad_common import box,cyl
        from datums import DECK_POSTS, UPPER_POSTS
        from validate_liners import collision
        for base,plate,axes,z,h in [('chassis','battery_deck',DECK_POSTS,33,10),
                                   ('battery_deck','electronics_deck',UPPER_POSTS,64,28)]:
            fixed=self.parts[base]; moving=self.parts[plate]
            self.assertEqual(len(set(axes)),4)
            for x,y in axes:
                column=cyl(4,h,at=(x,y,z-h))
                self.assertAlmostEqual(collision(column,fixed),column.volume,places=4)
                key=fixed & box(x-3.1,x+3.1,y-2,y+2,z,z+6)
                self.assertGreater(collision(key,moving.translate((0,0,2))),1.)
                if y > -50:
                    # Only the outboard tooth can obstruct the sliding stem.
                    self.assertGreater(collision(key,moving.translate((0,-2,0))),.5)
                    tooth=box(*sorted((x,x+(4 if x>0 else -4))),y+1.6,y+3.11,z,z+1.91)
                    moving=moving-tooth
            for dz in (0,1,3,5,8):
                self.assertLess(collision(moving.translate((0,-5,dz)),fixed),1e-5)
            for dy in range(6):
                self.assertLess(collision(moving.translate((0,-dy,0)),fixed),1e-5)

    def test_integral_caster_socket(self):
        from cad_common import cyl
        from cad_custom import caster_envelopes
        from cad_hatch import keeper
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
        self.assertGreaterEqual(keeper().distance_to(floor),.499)

    def test_stop_indexes_outside_the_pack(self):
        from cad_hatch import STOP_ROWS
        from cad_common import box
        from validate_liners import collision
        for row in STOP_ROWS:
            bar=self.parts['battery_stop'].translate((0,row-STOP_ROWS[0],0))
            self.assertLess(collision(bar,self.parts['battery_deck']),1e-5)
            self.assertGreater(collision(bar.translate((0,-1,0)),self.parts['battery_deck']),1)
            self.assertGreater(collision(bar.translate((0,0,3)),self.parts['electronics_deck']),1)
            self.assertLess(collision(bar,box(-50,50,-62,row-.5,36,57)),1e-5)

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
        from cad_hatch import pack,pack_sweep,door_open
        from cad_pi5 import PI_HOLES
        from params import DECK_Z
        from cad_common import cyl
        from validate_liners import collision
        p=pack();self.assertEqual(tuple(round(i,3) for i in p.bounding_box().size),(100.,46.,21.));self.assertAlmostEqual(p.distance_to(self.parts['battery_deck']),0.)
        for n,s in self.parts.items():
            self.assertLess(collision(pack_sweep(),door_open(s) if n=='battery_hatch' else s),1e-5,n)
        self.assertGreater(collision(pack_sweep(),self.parts['battery_hatch']),10.)
        for x,y in PI_HOLES:self.assertGreater(p.distance_to(cyl(2.25,2.5,at=(x,y,DECK_Z-2.5))),4.)

    def test_push_fit_pivots_stay_attached_and_keeper(self):
        from cad_hatch import door_open, keeper, pack_sweep, pivot, ear, SPREAD
        from validate_liners import collision
        cover, tray = self.parts['battery_hatch'], self.parts['battery_deck']
        for side in (-1,1):
            peg = pivot(side)
            self.assertAlmostEqual(collision(peg,tray),peg.volume,places=5)
            self.assertGreater(collision(ear(side,SPREAD),self.parts['body_shell']),1.)
            for angle in (0,-25,-60,-94):
                flap = door_open(cover,angle)
                self.assertLess(collision(flap,tray),1e-5)
                self.assertGreater(collision(flap.translate((0,-2,0)),peg),1.)
        self.assertGreater(door_open(cover).distance_to(pack_sweep()),.35)
        self.assertGreater(keeper().distance_to(pack_sweep()), .19)

if __name__ == "__main__":
    unittest.main()
