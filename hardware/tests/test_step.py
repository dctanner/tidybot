"""Manifest, STEP exports and print-check records agree. Not a print approval."""
import json
import math
import unittest
from _common import ROOT, HAS_CAD, sha, manifest, validation

CUSTOM = 7
STOCK = 6


class Inventory(unittest.TestCase):
    def setUp(self):
        self.m = manifest()
        self.parts = {p["id"]: p for p in self.m["parts"]}

    def test_inventory_and_files(self):
        custom = [p for p in self.m["parts"] if p["source_frame"] in ("robot", "wrist_mount")]
        stock = [p for p in self.m["parts"] if p["source_frame"] == "vendor_individual"]
        self.assertEqual((len(custom), len(stock)), (CUSTOM, STOCK))
        self.assertEqual(set(self.parts), {p["id"] for p in custom + stock})
        self.assertTrue({"Wrist_Roll_Follower_SO101", "Moving_Jaw_SO101"} <= self.parts.keys())
        self.assertEqual({ROOT / p["file"] for p in self.m["parts"]}, set((ROOT / "cad/step").rglob("*.step")))
        for p in self.m["parts"]:
            self.assertEqual(sha(ROOT / p["file"]), p["sha256"], p["id"])
            self.assertEqual(p["material"], "petg" if p in custom else "pla")
            self.assertLessEqual(max(p["bed_extents_xyz_mm"][:2]), 170.001)
            self.assertLessEqual(p["bed_extents_xyz_mm"][2], 175.001)
        for p in stock:
            self.assertTrue((ROOT / "cad/print/so101" / (p["id"] + ".stl")).is_file())

    def test_generator_sources_match(self):
        for path, digest in self.m["generator_sources_sha256"].items():
            self.assertEqual(sha(ROOT / path), digest, path)

    def test_wrist_mount_is_selected_custom_step(self):
        selection = json.loads((ROOT / self.m["selected_wrist_mount"]["selection"]).read_text())
        self.assertEqual(selection["camera"]["model"], "IMX335 5MP USB Camera (B)")
        self.assertEqual(selection["camera"]["sku"], "26719")
        mount = selection["mount"]
        self.assertEqual(mount["id"], self.m["selected_wrist_mount"]["id"])
        entry = self.parts[mount["id"]]
        self.assertEqual(entry["file"], mount["file"])
        self.assertEqual(entry["source_frame"], "wrist_mount")
        self.assertIn(mount["source"], self.m["generator_sources_sha256"])
        self.assertIn(selection["camera"]["product_url"], (ROOT / "BOM.md").read_text())

    def test_print_check_covers_every_custom_part(self):
        summary = json.loads((ROOT / "cad/generated/print-check/summary.json").read_text())
        records = {r["id"]: r for r in summary["parts"]}
        self.assertEqual(set(records), {n for n, p in self.parts.items() if p["source_frame"] != "vendor_individual"})
        for name, r in records.items():
            self.assertEqual(r["command"][r["command"].index("--material")+1], self.parts[name]["material"])
            self.assertEqual(r["step_sha256"], self.parts[name]["sha256"], name)
            self.assertIn(r["returncode"], (0, 1))
            result = r["report"]["results"][0]
            self.assertEqual(len(result["rules_run"]), 13)
            self.assertEqual(result["context"]["accepted"], {})
            self.assertEqual(result["context"]["bed"], [180, 180, 180])
        # The suite must not be read as a clean printability pass while findings remain.
        self.assertEqual(summary["exit_code"], max(r["returncode"] for r in records.values()))

    def test_assembly_validation_is_current(self):
        result = validation("step")
        self.assertEqual(result["step_sha256"], {n: p["sha256"] for n, p in self.parts.items()})
        self.assertEqual(len(result["static_intersections"]), math.comb(CUSTOM, 2))
        self.assertTrue(result["passed_static"] and result["passed_arm"] and result["passed_tessellation"])
        self.assertEqual(len(result["upper_arm_checks"]), 7 * 3)
        self.assertGreater(result["upper_arm_min_clearance_mm"]["chassis"], 2.4)


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Geometry(unittest.TestCase):
    def test_every_export_is_one_valid_solid_on_the_bed(self):
        import build123d as b
        import numpy as np
        from release_step import placement_ok, bounds
        for p in manifest()["parts"]:
            with self.subTest(p["id"]):
                shape = b.import_step(ROOT / p["file"])
                self.assertTrue(shape.is_valid)
                self.assertEqual(len(shape.solids()), 1)
                self.assertTrue(placement_ok(shape))
                t = np.array(p["bed_from_source"])
                np.testing.assert_allclose(t[:3, :3].T @ t[:3, :3], np.eye(3), atol=1e-8)
                self.assertAlmostEqual(np.linalg.det(t[:3, :3]), 1)
                np.testing.assert_allclose(bounds(shape), p["bounds_mm"], atol=1e-5)

    def test_primitives_and_bed_placement_negatives(self):
        import numpy as np
        import datums
        from cad_common import cyl, box, xf
        from release_step import placement_ok
        self.assertAlmostEqual(cyl(4, 6).volume, math.pi * 16 * 6, places=8)
        reflected = xf(box(0, 1, 0, 2, 0, 3), datums.CAMT)   # left-handed frame
        self.assertTrue(reflected.is_valid)
        self.assertAlmostEqual(reflected.volume, 6, places=8)
        with self.assertRaises(ValueError):
            xf(cyl(4, 6), np.diag([2, 1, 1, 1]))
        good = box(40, 140, 40, 140, 0, 20)
        self.assertTrue(placement_ok(good))
        for move in [(0, 0, 1), (0, 0, -1), (50, 0, 0)]:
            self.assertFalse(placement_ok(good.translate(move)))
        self.assertFalse(placement_ok(box(4, 176, 40, 140, 0, 20)))
        self.assertFalse(placement_ok(box(40, 140, 40, 140, 0, 176)))

    def test_export_guard_rejects_an_equal_volume_moved_hole(self):
        from cad_common import box, cyl
        from release_step import same_geometry
        plate = box(20, 40, 20, 40, 0, 3)
        old = plate - cyl(2, 3, "z", (25, 25, 0))
        moved = plate - cyl(2, 3, "z", (30, 25, 0))
        self.assertAlmostEqual(old.volume, moved.volume)
        self.assertTrue(same_geometry(old, old))
        self.assertFalse(same_geometry(moved, old))

    def test_manifest_path_guard(self):
        from release_step import manifest_part_path
        valid = dict(id="electronics_deck", file="cad/step/electronics_deck.step")
        self.assertEqual(manifest_part_path(valid), ROOT / valid["file"])
        for path in ("../electronics_deck.step", "cad/step/body_shell.step",
                     "cad/step/../step/electronics_deck.step", str(ROOT / valid["file"])):
            with self.assertRaises(ValueError):
                manifest_part_path(dict(valid, file=path))

    def test_tessellation_cleanup_does_not_fill_holes(self):
        import numpy as np
        import trimesh
        from validate_step import discard_collapsed_triangles
        closed = trimesh.creation.box()
        collapsed = closed.copy()
        collapsed.faces = np.vstack([collapsed.faces, [0, 0, 1]])
        evidence = discard_collapsed_triangles(collapsed)
        self.assertEqual(evidence["collapsed_triangle_count"], 1)
        self.assertTrue(collapsed.is_watertight)
        hole = closed.copy()
        hole.update_faces(np.arange(len(hole.faces)) != 0)
        self.assertEqual(discard_collapsed_triangles(hole)["collapsed_triangle_count"], 0)
        self.assertFalse(hole.is_watertight)


if __name__ == "__main__":
    unittest.main()
