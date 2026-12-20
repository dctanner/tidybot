"""Single-input harness connectivity and guide regression, not device qualification."""
import json
import unittest
from _common import ROOT

W = json.loads((ROOT / 'power/source-selector.json').read_text())
LOADS = ('HAT.H1', 'DDSM.XT60')


def connected(mode, start, open_fuse=None):
    edges = W['fixed_conductors'] + W['S1']['contacts'][mode]
    found = {start}
    for _ in range(len(edges)):
        for a, b in edges:
            if open_fuse and (a, b) == (open_fuse + '.in', open_fuse + '.out'):
                continue
            if a in found or b in found:
                found.update((a, b))
    return found


class PiHarness(unittest.TestCase):
    def test_one_physical_input_and_two_isolated_poles(self):
        self.assertEqual(W['input']['max_sources'], 1)
        self.assertEqual(set(W['input']['alternatives']), {'battery', 'bench'})
        self.assertEqual(W['S1']['contacts'], {'OFF': [], 'ON': [
            ['S1.A.in', 'S1.A.out'], ['S1.B.in', 'S1.B.out']]})
        self.assertNotIn('PJ', W)
        self.assertNotIn('K0', W)
        self.assertIn(['F1.out', 'S1.A.in'], W['fixed_conductors'])
        for mode in ('ON', 'OFF'):
            negative = connected(mode, 'IN.-')
            expected = {'IN.-', 'S1.B.in'}
            if mode == 'ON':
                expected.update({'S1.B.out', 'Y.-', 'HAT.H1.-', 'DDSM.XT60.-'})
            self.assertEqual(negative, expected)
            self.assertEqual(connected(mode, 'IN.-', 'F1'), negative)
            for load in LOADS:
                path = connected(mode, load + '.+')
                self.assertEqual('IN.+' in path, mode == 'ON')
                self.assertFalse(path & connected(mode, 'Y.-'))
                self.assertFalse(path & negative)
                self.assertNotIn('IN.+', connected(mode, load + '.+', 'F1'))

    def test_parallel_y_and_branch_faults(self):
        for load, fuse in zip(LOADS, ('FS', 'FD')):
            self.assertIn(load + '.+', connected('OFF', 'Y.+'))
            self.assertNotIn(load + '.+', connected('ON', 'IN.+', fuse))
            other = next(n for n in LOADS if n != load)
            self.assertIn(other + '.+', connected('ON', 'IN.+', fuse))

    def test_guide_inventory_and_sources(self):
        guide = json.loads((ROOT / 'guide/data/guide.json').read_text())
        nodes = set(guide['steps'][-1]['scene']['nodes'])
        self.assertTrue({'hw_pi5', 'hw_hat', 'hw_ddsm_hat', 'hw_pack', 'hw_keeper',
                         'body_front_panel', 'gemini_holder', 'hw_button', 'hw_fuse',
                         'hw_xt60_hat', 'hw_xt60_ddsm', 'hw_wheel_left', 'hw_wheel_right'} <= nodes)
        self.assertEqual(sum(n.startswith('hw_arm_servo_') for n in nodes), 5)
        self.assertNotIn('hw_hinge_pin', guide['parts'])
        self.assertFalse(any('stainless rod' in row['item'].lower() for row in guide['bom']['purchased']))
        self.assertFalse({'battery_hatch','battery_deck','battery_stop','electronics_deck'} & nodes)
        self.assertEqual(guide['parts']['body_front_panel']['explode'], [0,55,-12])
        hinge = guide['steps'][14]['scene']['nodes']['body_front_panel']['hinge']
        self.assertEqual(hinge['angle'],25.)
        self.assertAlmostEqual(hinge['pivot'][1],84.)
        for view in guide['steps'][-1]['substeps']:
            self.assertEqual(set(view['nodes']), nodes-{'body_shell','body_front_panel','hw_button'})
        self.assertFalse({'hw_jack', 'hw_bms', 'hw_pad', 'hw_pack_foam', 'lead_balance',
                          'lead_bms_bneg', 'lead_bms_pneg'} & nodes)
        rows = guide['bom']['purchased']
        items = '\n'.join(r['item'] for r in rows)
        self.assertNotIn('Daly', items)
        self.assertNotRegex(json.dumps(guide['steps']), r'\bK0\b|discharge guard')
        self.assertNotRegex(items.lower(), 'tab adapter|blade joiner|spade adapter')
        for part, count in [('Feetech STS3215', 5), ('DDSM210', 2), ('DDSM Driver HAT', 1),
                            ('Bus Servo Driver HAT', 1), ('XT60 parallel Y', 1),
                            (W['F1']['holder'], 1), (W['F1']['candidate'], 2), ('R13244AAAA', 1),
                            ('XT60-M to F2', 1), ('XT60-F to F2', 1)]:
            row, = [r for r in rows if part in r['item']]
            self.assertEqual(row['qty'], count)
            for offer in row['offers'].values():
                self.assertIn('href="https://', offer['source_html'])
            if part in (W['F1']['holder'], W['F1']['candidate']):
                self.assertIn('MINI', row['item'])
                self.assertIn('G-05', row['steps'])
            if part == 'Feetech STS3215':
                self.assertIn('lead_servo_arm', row['nodes'])
                self.assertNotIn('SR-Cable', items)
                self.assertIn('>Feetech', row['offers']['UK']['source_html'])
                for offer in row['offers'].values():
                    self.assertIn('waveshare.com/st3215-servo.htm?sku=22414', offer['source_html'])
            if 'Driver HAT' in part:
                for offer in row['offers'].values():
                    self.assertIn('_(A)"', offer['source_html'])
        self.assertIn('docs/OPERATION.md', guide['documents'])
