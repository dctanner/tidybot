"""Upper DDSM mounting is mechanical only. Regression checks on the exact-fit report."""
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

    def test_upright_wheel_plug_hits_roof(self):
        r = validation('ddsm_hat')
        self.assertGreater(r['candidate_comparison']['upright, coaxial holes']['P3_plug_to_roof_overlap_mm3'],1.)


@unittest.skipUnless(HAS_CAD,'needs .venv-cad')
class DDSMStackGeometry(unittest.TestCase):
    def test_all_four_columns_are_coaxial(self):
        import numpy as np
        from cad_pi5 import DDSM_FACE, PI_HOLES, SERVO_TOP, stack_transforms
        from cad_hat_mount import mounting_hardware
        t = stack_transforms()['ddsm_hat']
        np.testing.assert_allclose(t[:3,:3]@[0,0,1],[0,0,-1])
        self.assertAlmostEqual(np.linalg.det(t[:3,:3]),1.)
        actual = {tuple((t@[x,y,0,1])[:3]) for x in (3.5,52.5) for y in (3.5,61.5)}
        self.assertEqual(actual,{(x,y,DDSM_FACE) for x,y in PI_HOLES})
        self.assertEqual(DDSM_FACE-SERVO_TOP,20.)
        hardware = mounting_hardware()
        self.assertEqual(len(hardware),16)
        for i,xy in enumerate(PI_HOLES):
            deck,base,post,top = [hardware[f'{k} {i}'].bounding_box()
                                  for k in ('deck screw','Pi post','HAT post','top screw')]
            for bb in (deck,base,post,top):
                np.testing.assert_allclose(list(bb.center())[:2],xy,atol=1e-6)
            self.assertAlmostEqual(base.size.Z,20.)
            self.assertAlmostEqual(post.size.Z,20.+6.)  # body plus male thread
            self.assertAlmostEqual(deck.max.Z-base.min.Z,2.724)
            self.assertAlmostEqual(base.max.Z-post.min.Z,4.4)
            self.assertAlmostEqual(post.max.Z,DDSM_FACE)
            self.assertAlmostEqual(post.max.Z-top.min.Z,8.4)
            self.assertAlmostEqual(top.max.Z-DDSM_FACE,4.1)
            self.assertAlmostEqual(top.size.Z,deck.size.Z)
