"""Chassis, caster mount, Pi deck and fixed hatch shelf."""
import unittest
from _common import HAS_CAD, ROOT, manifest, robot_parts


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        custom = [p["id"] for p in manifest()["parts"] if p["source_frame"] == "robot"]
        cls.parts = robot_parts(*custom)

    def test_no_face_looks_down_above_the_bed(self):
        """As exported, caster_mount stays within 12 degrees of vertical, and the merged
        chassis + integral shoulder tower has no downward-facing surface past 45 degrees
        (no bridges or flat ceilings anywhere above the bed)."""
        import build123d as b
        for p in manifest()["parts"]:
            if p["id"] not in ("chassis", "caster_mount"):
                continue
            limit = -.72 if p["id"] == "chassis" else -.21
            shape = b.import_step(ROOT / p["file"])
            for face in shape.faces():
                c = face.center()
                if c.Z < .05:
                    continue
                self.assertGreater(face.normal_at(c).Z, limit, f"{p['id']}: face at {c} faces down")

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

    def test_through_bolted_deck_stands_and_caster_pilots(self):
        from cad_common import box, cyl
        from cad_pi5 import PI_HOLES, PI_XY
        from datums import DECK_POSTS, CASTER_LEGS
        from cad_hatch import POSTS as BATT_POSTS,DECK_Z as SHELF_Z
        from params import FLOOR_TOP, FLOOR_Z0, DECK_Z, DECK_T
        from validate_liners import collision
        chassis = self.parts["chassis"]
        bdeck = self.parts["battery_deck"]
        edeck = self.parts["electronics_deck"]
        self.assertEqual(BATT_POSTS, DECK_POSTS)
        self.assertEqual(len(set(DECK_POSTS)), 4)
        top = DECK_Z + DECK_T
        tip = top - 50
        self.assertAlmostEqual(FLOOR_Z0 - 2.4 - tip, .6)
        for x, y in DECK_POSTS:
            def probe(r, z0, z1):
                return cyl(r, z1-z0, 'z', (x, y, z0))
            for solid in [probe(4.49, FLOOR_Z0, SHELF_Z)-probe(1.71, FLOOR_Z0, SHELF_Z),
                          probe(5.9, FLOOR_TOP, FLOOR_TOP+1)-probe(1.71,FLOOR_TOP,FLOOR_TOP+1)]:
                self.assertAlmostEqual(collision(chassis, solid), solid.volume, places=4)
            self.assertLess(collision(chassis, probe(1.69, tip, SHELF_Z+1)), 1e-5)
            self.assertGreater(collision(chassis, probe(1.5,tip,top).translate((1,0,0))),1.)
            # A 10 mm OD thin socket reaches the nut from underneath.
            for part in self.parts.values():
                self.assertLess(collision(part,probe(5.,-10,FLOOR_Z0)),1e-5)
            # Each column needs a continuous annular load path and a clear common bore.
            for deck, lo, hi in [(bdeck, SHELF_Z, DECK_Z), (edeck, DECK_Z, top)]:
                seat = probe(3.99, lo, hi) - probe(2.01, lo, hi)
                self.assertAlmostEqual(collision(deck, seat), seat.volume, places=4)
                self.assertLess(collision(deck, probe(1.69, tip, top)), 1e-5)
                self.assertGreater(collision(deck, probe(1.5, tip, top).translate((1,0,0))), 1.)
            access = probe(3.5, top, top+45)
            self.assertGreater(access.distance_to(box(*PI_XY[0], *PI_XY[1], top, top+45)), 1.6)
        # The unloaded tray, including the four pillars, lifts straight off the chassis.
        for h in range(1, 50, 3):
            self.assertLess(collision(bdeck.translate((0, 0, h)), chassis), 1e-5)
        # Pi mounting screw heads underneath electronics_deck clear the chassis.
        for px, py in PI_HOLES:
            head = cyl(2.25, 2.5, 'z', (px, py, DECK_Z - 2.5))
            self.assertGreater(head.distance_to(chassis), 1.25)
        for x, y in CASTER_LEGS:
            self.assertLess(collision(cyl(1.69, 3, "z", (x, y, FLOOR_Z0)), chassis), 1e-5)
            self.assertLess(collision(cyl(1.24, 5.6, "z", (x, y, FLOOR_TOP)), self.parts["caster_mount"]), 1e-5)
            self.assertGreater(collision(cyl(1.5, 5., "z", (x, y, FLOOR_TOP)), self.parts["caster_mount"]), 10)

    def test_casters_meet_their_mount_faces(self):
        from cad_custom import caster_envelopes
        from params import CASTER_MOUNT_Z, CASTER_H, ANTITIP_MOUNT_Z, ANTITIP_H, GROUND, FLOOR_Z0
        c = caster_envelopes()
        self.assertAlmostEqual(c["rear_caster"].distance_to(self.parts["caster_mount"]), 0, places=5)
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
