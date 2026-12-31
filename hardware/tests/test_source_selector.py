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
    def test_pi_power_and_driver_links(self):
        build = W['pi_build']
        self.assertEqual(build['power'], {'source': 'UPS', 'volts': 5, 'input': 'Pi USB-C'})
        self.assertEqual(build['gpio_connections'], [])
        self.assertIn('Type_C1', build['usb_links']['arm'])
        self.assertIn('ESP32-USB Type_C2', build['usb_links']['wheels'])
        self.assertFalse(build['qualified'])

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
        self.assertTrue({'hw_pi5','hw_hat','hw_ddsm_hat','hw_ups','ups_adapter','hw_tower_screw',
                         'camera_base','camera_house','hw_button','hw_barrel','hw_ups_fix',
                         'hw_gemini_usb','hw_wheel_left','hw_wheel_right','hw_guard_screws','hw_ups_anchor',
                         'hw_lead_left','hw_lead_right'} <= nodes)
        self.assertFalse({'hw_caster_antitip','hw_pack','hw_keeper','hw_fuse','body_front_panel',
                          'gemini_holder','hw_xt60_hat','hw_xt60_ddsm'} & nodes)
        self.assertEqual(sum(n.startswith('hw_arm_servo_') for n in nodes), 5)
        self.assertNotIn('hw_hinge_pin', guide['parts'])
        self.assertFalse(any('stainless rod' in row['item'].lower() for row in guide['bom']['purchased']))
        self.assertFalse({'battery_hatch','battery_deck','battery_stop','electronics_deck'} & nodes)
        self.assertEqual(guide['parts']['camera_house']['explode'],[0,-62,0])
        tray=guide['steps'][12]['scene']['nodes']['ups_adapter']
        self.assertNotIn('tilt',tray)
        self.assertEqual([q[1] for q in tray['k']],[[0,4,62],[0,4,0],[0,0,0]])
        carrier=guide['steps'][12]['scene']['nodes']
        for part in ('hw_ups','hw_ups_shield','hw_ups_frame1','hw_ups_frame2','hw_ups_fix'):
            self.assertEqual(carrier[part]['k'],tray['k'])
        anchor=carrier['hw_ups_anchor']['k']
        self.assertEqual([q[1] for q in anchor],[[0,74,0],[0,0,0]])
        self.assertLess(tray['k'][-1][0],anchor[0][0])
        self.assertLess(anchor[-1][0],carrier['hw_cells']['k'][0][0])
        self.assertEqual(guide['steps'][14]['scene']['nodes']['camera_house']['k'][0][1],[0,-62,0])
        final=guide['steps'][-1]['substeps']
        for view in final[:2]:
            self.assertEqual(set(view['nodes']),nodes-{'body_shell','camera_house','hw_button','hw_barrel'})
        self.assertEqual(set(final[2]['nodes']),{'camera_house','camera_base','hw_gemini','hw_camera_screws','hw_gemini_usb'})
        self.assertFalse({'hw_jack', 'hw_bms', 'hw_pad', 'hw_pack_foam', 'lead_balance',
                          'lead_bms_bneg', 'lead_bms_pneg'} & nodes)
        rows = guide['bom']['purchased']
        items = '\n'.join(r['item'] for r in rows)
        self.assertNotIn('Daly', items)
        self.assertNotIn('R13244AAAA',items)
        self.assertNotRegex(json.dumps(guide['steps']), r'\bK0\b|discharge guard')
        self.assertNotRegex(items.lower(), 'tab adapter|blade joiner|spade adapter')
        for part, count in [('Feetech STS3215', 5), ('DDSM210', 2), ('DDSM Driver HAT', 1),
                            ('Bus Servo Driver HAT', 1), ('Waveshare UPS Module',1),
                            ('18650 dummy',3),('UPS latching push-button',1),('UPS DC5521 barrel jack',1)]:
            row, = [r for r in rows if part in r['item']]
            self.assertEqual(row['qty'], count)
            for offer in row['offers'].values():
                self.assertIn('href="https://', offer['source_html'])
            if part in ('Waveshare UPS Module','18650 dummy'):
                self.assertIsNone(row['offers']['UK']['unit'])
                self.assertIn('G-05', row['steps'])
            if part.startswith('UPS '):
                self.assertEqual(row['supply'],'included')
                self.assertIn('G-14',row['steps'])
                self.assertEqual(row['offers']['UK']['unit'],0)
            if part == 'Feetech STS3215':
                self.assertIn('lead_servo_arm', row['nodes'])
                self.assertNotIn('SR-Cable', items)
                self.assertIn('>Feetech', row['offers']['UK']['source_html'])
                for offer in row['offers'].values():
                    self.assertIn('waveshare.com/st3215-servo.htm?sku=22414', offer['source_html'])
            if 'Driver HAT' in part:
                for offer in row['offers'].values():
                    self.assertIn('_(A)"', offer['source_html'])
        self.assertIn('design/explorations/ups-cowl/guide/Power.md', guide['documents'])
        self.assertIn('insulation',guide['open_items'][0]['html'])
