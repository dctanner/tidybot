"""Both USB driver mounts are mechanical only. Regression checks on the exact-fit report."""
import json
import unittest
from zipfile import ZipFile
import hashlib

from _common import ROOT, HAS_CAD, manifest, sha, validation


class DDSMStackEvidence(unittest.TestCase):
    def test_exact_inputs_and_report_match(self):
        r = validation('ddsm_hat')
        sources = json.loads((ROOT/'cad/vendor/waveshare-ddsm-driver-hat-a/provenance.json').read_text())['boards']
        self.assertEqual(set(sources), {'pi5','servo_hat','ddsm_hat'})
        for k,s in sources.items():
            path = ROOT/s['archive']
            self.assertEqual(sha(path),s['archive_sha256'])
            with ZipFile(path) as z:
                self.assertEqual(hashlib.sha256(z.read(s['member'])).hexdigest(),r['vendor_step_sha256'][k])
        for p in manifest()['parts']:
            if p['id'] in r['step_sha256']:
                self.assertEqual(p['sha256'],r['step_sha256'][p['id']])
        self.assertTrue(r['passed_nominal_geometry'])
        self.assertTrue(all(c['ok'] for c in r['checks']))
        self.assertFalse(r['physical_release'])
        self.assertTrue(validation('pi5')['passed_nominal_geometry'])

    def test_plug_and_solder_clearances(self):
        r = validation('ddsm_hat')
        gaps = {row['check']:row['clearance_at_least_mm'] for row in r['checks']
                if 'clearance_at_least_mm' in row}
        for label in ('pi5','servo_hat','ddsm_hat'):
            self.assertGreater(gaps[f'mount hardware / {label} population'],.01)
        self.assertGreater(gaps['unmated servo GPIO socket / Pi population'],.01)
        self.assertFalse(any('GPIO coupler' in k for k in gaps))
        self.assertGreater(gaps['leads / all mounting hardware'],.01)
        self.assertGreater(gaps['tower screw / stack'],.01)
        self.assertAlmostEqual(gaps['Gemini / populated P2 header'],1.024,places=3)
        self.assertGreaterEqual(gaps['level Gemini insertion / populated stack and leads'],1.)


@unittest.skipUnless(HAS_CAD,'needs .venv-cad')
class DDSMStackGeometry(unittest.TestCase):
    def test_eight_stack_screws_and_a_countersunk_tower_tapper(self):
        from cad_hat_mount import hardware, BEARING, HEAD_H
        from cad_pi5 import DDSM_FACE, PI_SEAT, PI_STEP_TOP, PI_STEP_BOTTOM
        fasteners={n:s.bounding_box() for n,s in hardware().items() if 'screw' in n}
        self.assertEqual(len(fasteners),9)
        for name,bb in fasteners.items():
            with self.subTest(name=name):
                if name=='tower_screw':
                    self.assertAlmostEqual(bb.size.Z,8.)
                    self.assertAlmostEqual(bb.size.X,5.5)
                    self.assertAlmostEqual(BEARING-bb.min.Z,4.5)
                    continue
                self.assertAlmostEqual(bb.size.Z-HEAD_H,6.)
                if name.startswith('pi_'):
                    self.assertAlmostEqual(bb.max.Z-(PI_SEAT+PI_STEP_TOP-PI_STEP_BOTTOM),3.124)
                elif name.startswith('stack_'):
                    self.assertAlmostEqual(DDSM_FACE-bb.min.Z,3.)
                else:
                    self.fail(name)

    def test_all_four_columns_are_coaxial(self):
        import numpy as np
        from cad_pi5 import DDSM_FACE, PI_HOLES, SERVO_TOP, stack_transforms
        from cad_hat_mount import hardware, TIE, TOP, BEARING
        from _common import robot_parts
        from validate_step import overlap
        from cad_common import cyl
        t = stack_transforms()['ddsm_hat']
        np.testing.assert_allclose(t[:3,:3]@[0,0,1],[0,0,-1])
        self.assertAlmostEqual(np.linalg.det(t[:3,:3]),1.)
        actual = {tuple((t@[x,y,0,1])[:3]) for x in (3.5,52.5) for y in (3.5,61.5)}
        np.testing.assert_allclose(sorted(actual),sorted((x,y,DDSM_FACE) for x,y in PI_HOLES))
        self.assertEqual(DDSM_FACE, SERVO_TOP + 20.)
        from cad_gemini import HOLDER_ID
        parts=robot_parts(HOLDER_ID,'chassis')
        bracket=parts[HOLDER_ID]
        self.assertEqual(len(bracket.solids()),1)
        bought=hardware()
        self.assertEqual(TIE[0],7.)
        self.assertEqual(TIE[0],PI_HOLES[-1][0])
        self.assertAlmostEqual(TIE[1]-PI_HOLES[-1][1],8.8)
        self.assertEqual(sum(k.startswith('brass_') for k in bought),8)
        self.assertFalse(any(p['id'].startswith('pcb_') for p in manifest()['parts']))
        for i,(x,y) in enumerate((*PI_HOLES,TIE),1):
            fastener=bought['tower_screw' if i==5 else f'stack_screw_{i}']
            self.assertLess(overlap(bracket,fastener),1e-5)
            self.assertGreater(overlap(bracket,fastener.translate((.5,0,0))),.1)
            self.assertGreater(overlap(bracket,fastener.translate((0,0,-.1))),.5)
            self.assertLess(overlap(bracket,cyl(1.69 if i==5 else 1.44,TOP-BEARING,at=(x,y,BEARING))),1e-5)
        for x in (-61.5,59.):
            self.assertLess(overlap(parts['chassis'],cyl(4,55,at=(x,-69,25))),1e-5)

    def test_separate_forward_bearing_pads(self):
        from cad_gemini import HOLDER_ID, camera_frame
        from cad_hat_mount import TOP, BEARING
        from cad_common import box, xf
        from _common import robot_parts
        from validate_liners import collision
        holder=robot_parts(HOLDER_ID)[HOLDER_ID]
        tie=box(-17,5,-57.5,-53.5,BEARING,TOP)
        self.assertAlmostEqual(collision(holder,tie),tie.volume,places=4)
        shoes=sorted((holder & box(-60,60,-80,0,TOP+.01,120)).solids(),key=lambda s:s.center().X)
        self.assertEqual(len(shoes),2)
        self.assertAlmostEqual(shoes[0].distance_to(shoes[1]),33.,places=4)
        for shoe,x in zip(shoes,(22.5,-22.5)):
            for d0,d1,contact in [(.1,10.99,False),(11,19,True),(19.01,30,False)]:
                strip=xf(box(x-6,x+6,-12.6,-12.5,d0,d1),camera_frame())
                self.assertAlmostEqual(collision(shoe,strip),strip.volume if contact else 0.,places=4)
