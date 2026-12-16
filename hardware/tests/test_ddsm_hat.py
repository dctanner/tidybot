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
        from cad_hat_mount import CLIPS
        from _common import robot_parts
        from validate_step import overlap
        from cad_common import box
        t = stack_transforms()['ddsm_hat']
        np.testing.assert_allclose(t[:3,:3]@[0,0,1],[0,0,-1])
        self.assertAlmostEqual(np.linalg.det(t[:3,:3]),1.)
        actual = {tuple((t@[x,y,0,1])[:3]) for x in (3.5,52.5) for y in (3.5,61.5)}
        np.testing.assert_allclose(sorted(actual),sorted((x,y,DDSM_FACE) for x,y in PI_HOLES))
        self.assertEqual(DDSM_FACE-SERVO_TOP,20.)
        parts=robot_parts('electronics_deck',*CLIPS)
        self.assertEqual(set(CLIPS.values()),set(PI_HOLES))
        for name,(x,y) in CLIPS.items():
            clip=parts[name]
            from cad_common import cyl
            for lo in (SERVO_TOP-1.6,DDSM_FACE):
                for z in (lo,lo+1.51):
                    nib=cyl(.74,.09,at=(x,y,z))
                    self.assertAlmostEqual(overlap(clip,nib),nib.volume)
                board=box(x-1.65,x+1.65,y-1.6,y+1.6,lo,lo+1.6)
                hole=cyl(1.5,2,at=(x,y,lo-.2))
                self.assertLess(overlap(clip,board-hole),1e-5)
                self.assertGreater(overlap(clip,board-hole.translate((1,0,0))),.1)
            deck=parts['electronics_deck']
            self.assertLess(overlap(clip,deck),1e-5)
            # Shoe must not pull out or lift free while latched.
            for delta in [(0,-2 if y<-50 else 2,0),(0,0,1)]:
                self.assertGreater(overlap(clip.translate(delta),deck),1)
            for z in [SERVO_TOP-1.6,DDSM_FACE]:
                land=box(x-1,x+1,y-1,y+1,z-.1,z)
                self.assertAlmostEqual(overlap(clip,land),land.volume)
