"""The build guide's purchased-part layer: current, and its leads not drawn through printed parts."""
import json
import unittest
import numpy as np
from _common import HAS_CAD, ROOT, manifest, robot_parts


class Current(unittest.TestCase):
    def test_hardware_layer_matches_its_inputs(self):
        from release_step import sha
        record = json.loads((ROOT / 'cad/generated/hardware/hardware.json').read_text())
        self.assertEqual(sha(ROOT / record['glb']), record['glb_sha256'])
        for path, digest in record['inputs_sha256'].items():
            self.assertEqual(sha(ROOT / path), digest, f'hardware layer is stale for {path}: run tools/guide_hardware.py')


@unittest.skipUnless(HAS_CAD, "needs .venv-cad")
class Leads(unittest.TestCase):
    def test_harness_clears_the_pack_and_stack(self):
        import build123d as b
        from cad_common import box
        from cad_hatch import pack, input_connector
        from guide_hardware import LEADS
        from validate_liners import collision
        fixtures = robot_parts('chassis', 'gemini_holder', 'wheel_mount_left', 'wheel_mount_right')
        fixtures['pack'] = pack()
        from guide_hardware import FUSE_BOUNDS
        fuse = box(*FUSE_BOUNDS)
        for name, shape in {**fixtures, **robot_parts('body_shell')}.items():
            self.assertGreater(fuse.distance_to(shape), .09, name)
        unplug=input_connector(withdrawal=True)
        fixtures['fuse'] = fuse
        for name,shape in fixtures.items():self.assertLess(collision(unplug,shape),1e-5,name)
        for lid, _, _, colour, r, pts in LEADS:
            for i, (a, c) in enumerate(zip(pts, pts[1:])):
                centre = b.Edge.make_line(a, c)
                for name, shape in fixtures.items():
                    # Only the short terminating segment is exempt for its own device.
                    if (i==0 and name=='pack' and lid=='lead_pack') or (
                            i==len(pts)-2 and name=='fuse' and lid=='lead_pack_pos'):
                        # Terminate on the connector surface, not inside the device.
                        self.assertAlmostEqual(centre.distance_to(shape),0)
                        self.assertFalse(shape.is_inside(b.Vector(*((np.array(a)+c)/2))))
                        continue
                    radius = 2*r if colour in ('pair', 'signal_pair') else r
                    self.assertGreaterEqual(centre.distance_to(shape), radius, f'{lid}[{i}] / {name}')

    def test_lead_centre_lines_miss_printed_parts(self):
        import build123d as b
        from guide_hardware import LEADS
        ids = [p['id'] for p in manifest()['parts'] if p['source_frame'] == 'robot']
        parts = robot_parts(*ids)
        boxes = {k: s.bounding_box() for k, s in parts.items()}
        for lid, _label, _bom, _colour, _r, points in LEADS:
            pts = [np.array(p, float) for p in points]
            samples = [a + (c - a) * t for a, c in zip(pts, pts[1:]) for t in np.linspace(0, 1, max(2, int(np.linalg.norm(c - a) / 2)))]
            for name, shape in parts.items():
                bb = boxes[name]
                for q in samples:
                    if bb.min.X <= q[0] <= bb.max.X and bb.min.Y <= q[1] <= bb.max.Y and bb.min.Z <= q[2] <= bb.max.Z:
                        self.assertFalse(shape.is_inside(b.Vector(*q)), f'{lid} passes through {name} at {np.round(q, 1)}')


if __name__ == "__main__":
    unittest.main()
