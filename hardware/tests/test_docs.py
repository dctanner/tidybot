"""Documents, print inventory and build guide agree with the CAD. Runs without build123d."""
import json
import os
import posixpath
import re
import subprocess
import unittest

from _common import ROOT, manifest, sha

RETIRED = re.compile(r"imx378|radxa|cassette|legacy|superseded|historical|withdrawn|split-u|insert-v6", re.I)
SKIP = ("cad/vendor/", "guide/vendor/", ".pi/", "promo/", "cad/generated/current-model/exports/")


def tracked(*patterns):
    out = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard", *patterns], cwd=ROOT, text=True)
    return [f for f in out.split() if not f.startswith(SKIP) and (ROOT / f).is_file()]


class Docs(unittest.TestCase):
    def test_print_inventory_matches_manifest(self):
        text = (ROOT / "PRINTING.md").read_text().split("## Print inventory")[1]
        rows = {m[0]: m[1] for m in re.findall(r"^\| `([^`]+)` \|.*\| `([^`]+)` \|$", text, re.M)}
        parts = manifest()["parts"]
        custom = {p["id"]: p["file"] for p in parts if p["source_frame"] != "vendor_individual"}
        official = {p["id"]: f"cad/print/so101/{p['id']}.stl" for p in parts if p["source_frame"] == "vendor_individual"}
        self.assertEqual((len(custom), len(official)), (14, 4))
        self.assertIn("wrist_camera_mount", custom)
        self.assertEqual(rows, {**custom, **official})
        for file in rows.values():
            self.assertTrue((ROOT / file).is_file(), file)

    def test_markdown_links_resolve(self):
        for f in tracked("*.md"):
            for url in re.findall(r"\]\(([^)\s]+)\)", (ROOT / f).read_text()):
                if re.match(r"https?://|mailto:", url):
                    continue
                path = url.split("#")[0]
                target = posixpath.normpath(posixpath.join(posixpath.dirname(f), path)) if path else f
                self.assertTrue(os.path.exists(ROOT / target), f"{f}: {url}")

    def test_only_the_current_design_is_described(self):
        me = "tests/test_docs.py"
        for f in tracked("*.md", "*.py", "*.js", "*.html", "*.sh", "*.yaml"):
            if f == me or f == "docs/preview.html":
                continue
            for n, line in enumerate((ROOT / f).read_text(errors="ignore").splitlines(), 1):
                self.assertIsNone(RETIRED.search(line), f"{f}:{n}: {line.strip()[:100]}")

    def test_guide_matches_its_sources(self):
        guide = json.loads((ROOT / "guide/data/guide.json").read_text())
        self.assertEqual((len(guide["prints"]), len(guide["steps"])), (19, 18))
        study='design/explorations/ups-cowl'
        export=json.loads((ROOT/study/'cad/generated/step-manifest.json').read_text())
        downloads={p['id']:p for p in guide['prints']}
        for p in export['parts']:
            self.assertEqual(downloads[p['id']]['file'],study+'/'+p['file'])
            self.assertEqual(downloads[p['id']]['sha256'],p['sha256'])
        self.assertFalse({'body_front_panel','gemini_holder'} & downloads.keys())
        self.assertFalse(any(p['id'].startswith('ddsm_') for p in guide['prints']))
        for i in (4,11):
            step = guide['steps'][i-1]
            self.assertNotIn('F-PI-HAT',{f['code'] for f in step['fasteners']})
            self.assertIn('both GPIO headers unmated',step['source_text'])
            self.assertTrue({'hw_pi5','hw_hat','hw_ddsm_hat','hw_brass_lower','hw_brass_upper','hw_stack_screw','hw_washer'} <= set(step['scene']['nodes']))
            self.assertIn('camera_base',step['printed'])
            self.assertIn('hw_tower_screw',step['purchased'])
        self.assertIn('hw_pi_screw',guide['steps'][7]['purchased'])
        self.assertNotIn('hw_caster_support',guide['steps'][7]['scene']['nodes'])
        self.assertIn('hw_caster_support',guide['steps'][8]['purchased'])
        self.assertAlmostEqual(guide['parts']['hw_wheel_left']['c'][1],34.)
        self.assertEqual(guide['steps'][9]['substeps'][1]['title'],'Socket access')
        self.assertEqual(guide['parts']['hw_wheel_nuts']['bom'],'F-M3-LOCK')
        self.assertEqual([p[2] for p in guide['parts']['hw_wheel_nuts']['bb']],[28.,32.])
        self.assertEqual(guide['parts']['hw_bolts_wheel']['bb'][1][2],32.)
        for side in ('left','right'):
            self.assertEqual([p[1] for p in guide['parts']['wheel_mount_'+side]['bb']],[8.,60.])
        self.assertAlmostEqual(guide['parts']['ups_adapter']['bb'][1][2],76.,delta=.002)  # tessellated crown
        for n,z in [('hw_ups_shield',55.),('hw_ups_frame1',57.),('hw_ups_frame2',59.)]:
            self.assertIn(n,guide['steps'][5]['scene']['nodes'])
            self.assertAlmostEqual(guide['parts'][n]['bb'][0][2],z)
        self.assertAlmostEqual(guide['parts']['hw_ups_frame2']['bb'][1][2],61.)
        self.assertAlmostEqual(guide['parts']['hw_tower_screw']['c'][0],-16.25)
        self.assertAlmostEqual(guide['parts']['hw_stack_screw']['c'][0],20.)
        self.assertEqual(guide['parts']['hw_pi_power']['bb'][0][1],-10.25)
        self.assertEqual(guide['parts']['hw_pi5']['bb'][1][1],-10.25)
        self.assertEqual(guide['steps'][7]['substeps'][2]['title'],'Pi USB-C')
        self.assertAlmostEqual(guide['parts']['hw_tower_screw']['c'][2],84.5)
        self.assertAlmostEqual(guide['parts']['hw_brass_lower']['bb'][1][2],57.776)
        self.assertAlmostEqual(guide['parts']['hw_brass_upper']['bb'][1][2],74.376)
        self.assertAlmostEqual(guide['parts']['hw_ddsm_hat']['bb'][0][2],74.376)
        self.assertAlmostEqual(guide['parts']['camera_house']['bb'][1][2],117.)
        self.assertIn('V2.0',guide['parts']['hw_gemini']['label'])
        self.assertEqual(guide['steps'][11]['scene']['nodes']['hw_gemini']['k'][0][1],[0,0,35])
        fit=json.loads((ROOT/'design/explorations/ups-cowl/cad/generated/orbbec-fit.json').read_text())
        self.assertEqual(fit['step_sha256'],'961a73e2a50331cdc291be19b2b395589f501903e730805591b2d34c1d1e0f81')
        self.assertEqual(fit['solid_count'],12)
        self.assertFalse(fit['failures'])
        for code,length in [('F-PI-POST','20 mm'),('F-HAT-POST','15 mm')]:
            row,=[r for r in guide['bom']['hardware'] if r['code']==code]
            self.assertIn(length,row['item'])
            self.assertEqual(row['qty'],4)
        self.assertEqual(guide['steps'][10]['scene']['nodes']['hw_tower_screw']['k'][0][1],[0,-36,0])
        self.assertNotIn('hw_ups_screws',guide['steps'][12]['scene']['nodes'])
        self.assertEqual(guide['steps'][12]['substeps'][1]['title'],'UPS anchor')
        carrier=guide['steps'][12]['scene']['nodes']
        self.assertAlmostEqual(guide['parts']['hw_ups_anchor']['c'][2],70.)
        self.assertEqual(carrier['hw_ups']['k'],carrier['ups_adapter']['k'])
        self.assertLess(carrier['hw_ups_anchor']['k'][-1][0],carrier['hw_cells']['k'][0][0])
        self.assertLess(carrier['hw_cells']['k'][-1][0],carrier['hw_guard']['k'][0][0])
        self.assertEqual(guide['steps'][12]['scene']['nodes']['hw_guard_screws']['k'][0][1],[0,0,48])
        self.assertAlmostEqual(guide['parts']['hw_guard_screws']['bb'][1][2],55.)
        clips=guide['steps'][13]['substeps'][1]
        self.assertEqual(clips['title'],'Rear clips')
        side=guide['steps'][13]['substeps'][2]
        self.assertEqual(side['title'],'Side clips')
        self.assertEqual(side['nodes'],clips['nodes'])
        self.assertEqual(set(clips['nodes']),{'body_shell','chassis'})
        self.assertEqual(clips['at'],guide['steps'][13]['scene']['nodes']['body_shell']['k'][-1][0])
        self.assertFalse(guide["release_approved"])
        for file, digest in guide["generated"]["sources"].items():
            self.assertEqual(sha(ROOT / file), digest, f"guide.json is stale for {file}: regenerate the guide")
        consumers = json.loads((ROOT / "cad/current-consumers.json").read_text())
        exports = sorted(p.name for p in (ROOT / "cad/generated/current-model/exports").iterdir())
        self.assertEqual(sorted(posixpath.basename(v) for v in consumers.values()), exports)

    def test_guide_step_headings_exist(self):
        import guide_data
        import guide_steps
        for title, source, heading, *_ in guide_steps.STEPS:
            self.assertTrue(guide_data.section(source, heading), title)
        codes = {h["code"] for h in guide_data.study_bom()["hardware"]}
        self.assertEqual(codes, set(guide_steps.HARDWARE_USE))

    def test_kit_schedule_distinguishes_motor_and_floor_screws(self):
        from guide_data import parse_bom
        rows = {h['code']: h for h in parse_bom()['hardware']}
        buttons = {code: row['qty'] for code, row in rows.items()
                   if row['item'].startswith('M3 × ') and 'button head' in row['item']}
        self.assertEqual(buttons, {'F-M3x6': 2+2, 'F-M3x12': 4})
        self.assertEqual(rows['F-M3-LOCK']['qty'],4)
        self.assertIn('DIN 985',rows['F-M3-LOCK']['item'])
        self.assertFalse({'F-M3x8','F-M3-NUT'} & rows.keys())
        for code in ('F-M3x6','F-M3x12','F-M3-LOCK','F-HUB'):
            self.assertIn('https://www.accu.co.uk/', rows[code]['offers']['UK']['source_html'])
            self.assertIn('https://accu-components.com/us/', rows[code]['offers']['US']['source_html'])
        self.assertIn('KA2.5 × 12',rows['F-HUB']['item'])
        self.assertIn('countersunk',rows['F-HUB']['item'])
        for offer in rows['F-HUB']['offers'].values():
            self.assertIn('waveshare.com/wiki/UGV_Suspension',offer['source_html'])
            self.assertIn('987990-SPK30-2-5-12-CS-BZP',offer['source_html'])
        self.assertFalse({'F-M25x10','F-M3x50'} & rows.keys())
        pending = {'F-PI-POST':4,'F-HAT-POST':4,'F-M25x6':8,'F-SHIM':4,'F-K30':4,'F-SEAT':3}
        for market in ('UK','US'):
            self.assertEqual({k:v['qty'] for k,v in rows.items() if v['offers'][market]['unit'] is None},pending)
        self.assertFalse({'F-INS','F-TRAY','F-PI-DECK','F-HAT-TOP'} & rows.keys())
        self.assertNotIn('F-WRIST-SP',rows)
        self.assertEqual(rows['F-WRIST-M2']['qty'],4)
        self.assertEqual(rows['F-WRIST-M2']['offers']['US']['unit'],0)
        buy=[h for h in rows.values() if h['supply']=='buy']
        self.assertEqual((len(buy),sum(h['qty'] for h in buy)),(10,45))
        self.assertEqual(sum(h['qty']*h['offers']['US']['unit'] for h in buy if h['code'] not in pending),650)
        self.assertEqual(sum(h['qty']*h['offers']['UK']['unit'] for h in buy if h['code'] not in pending),502)
        self.assertEqual(rows['F-HUB']['qty'], 6)
        self.assertIn('self-tapping', rows['F-HUB']['item'])

    def test_buy_list_does_not_charge_for_kit_contents(self):
        from guide_data import parse_bom,study_bom
        from guide_steps import HARDWARE_USE
        bom = study_bom()
        self.assertEqual({r['code'] for r in bom['hardware'] if r['supply']=='included'},
                         {'F-SERVO','F-WRIST-M2','F-UPS-M25'})
        self.assertEqual(HARDWARE_USE['F-WRIST-M2'],[17])
        self.assertEqual(HARDWARE_USE['F-M3x6'], [12,17])
        self.assertEqual(HARDWARE_USE['F-K30'], [9,11,13])
        qty={r['code']:r['qty'] for r in bom['hardware']}
        self.assertEqual(qty['F-K30'],7)
        self.assertEqual(qty['F-UPS-M25'],4)
        self.assertNotIn('F-M3x14',qty)
        self.assertIn(11,HARDWARE_USE['F-SERVO'])
        self.assertEqual({code for code,steps in HARDWARE_USE.items() if 10 in steps},
                         {'F-HUB','F-M3x12','F-M3-LOCK'})
        camera_lead, = [p for p in bom['purchased'] if 'IMX335-B supplied' in p['item']]
        self.assertEqual(camera_lead['supply'],'included')
        for sku, qty in [('kenable MCA-013638', 3), ('Cable Matters 201313', 1)]:
            for schedule in (parse_bom(), bom):
                row, = [p for p in schedule['purchased'] if sku in p['item']]
                self.assertEqual((row['supply'], row['qty']), ('buy', qty))
        guide = json.loads((ROOT / 'guide/data/guide.json').read_text())
        self.assertIn('MCA-013638', guide['steps'][6]['source_text'])
        drop = guide['steps'][11]['substeps'][1]['html']
        for sku in ('MCA-013638', 'Cable Matters 201313'):
            self.assertIn(sku, drop)
            self.assertTrue(any(sku in p['item'] for p in guide['steps'][11]['purchased_cards']))
        with self.assertRaisesRegex(ValueError,'Duplicate hardware code'):
            parse_bom('## Hardware\n| F-X | Bolt | 4 | £0.39 | $0.50 | Deck | — | — | [shop](https://example.com) |\n'
                      '## Included hardware\n| F-X | Bolt | 4 | £0.00 | $0.00 | Deck | — | — | — |')

    def test_bom_prices(self):
        from guide_data import parse_bom,study_bom
        bom = study_bom()
        published = json.loads((ROOT / 'guide/data/guide.json').read_text())['bom']
        for group in ('purchased', 'hardware'):
            for row, shown in zip(bom[group], published[group], strict=True):
                self.assertEqual(row['offers'], shown['offers'])
                self.assertEqual(set(row['offers']), {'UK','US'})
                for offer in row['offers'].values():
                    self.assertEqual(offer['unit'] == 0, row['supply'] == 'included')
                us = row['offers']['US']
                if 'kenable MCA-013638' in row['item']:
                    self.assertTrue(us['allowance'])
                    self.assertIn('kenable UK · import estimate', us['source_html'])
                    self.assertIn('www.kenable.co.uk/en/search?', us['source_html'])
                else:
                    self.assertNotRegex(us['source_html'], r'\.co\.uk/|uk\.elegoo|thepihut|countrycode=GB')
                self.assertNotRegex(row['offers']['UK']['source_html'], r'digikey\.com/|ebay\.com/|countrycode=US')
                if 'Waveshare' in row['item']:
                    self.assertIn('href="https://www.waveshare.com/', row['offers']['US']['source_html'])
        for market, symbol, currency in [('UK','£','GBP'), ('US','$','USD')]:
            total = sum(p['offers'][market]['unit'] * p['qty'] for p in bom['purchased'] + bom['hardware']
                        if p['supply'] == 'buy' and p['offers'][market]['unit'] is not None)
            self.assertEqual(published['totals'][market], total)
            original_total=parse_bom()['totals'][market]
            self.assertIn(f'{symbol}{original_total/100:,.2f} {currency}', (ROOT / 'BOM.md').read_text().splitlines()[0])
        for invalid in ('', '$0.00', '-$1.00', '£4.50', '$1.005'):
            with self.assertRaises(ValueError):
                parse_bom(f'## Purchased\n| Example | 1 | £2.00 | {invalid} | Test | — | — | [shop](https://example.com) |')
        with self.assertRaisesRegex(ValueError, 'Missing .* purchase link'):
            parse_bom('## Purchased\n| Example | 1 | £2.00 | $3.00 | Test | [UK](https://example.com) | — | — |')

    def test_bambu_profiles_cover_every_print_part(self):
        index = json.loads((ROOT / "cad/bambu/profiles.json").read_text())
        self.assertEqual(index["printer"], "Bambu Lab A1 mini 0.4 nozzle")
        catalogue = json.loads((ROOT / "cad/generated/current-model/catalogue.json").read_text())
        cat_parts = {p["id"]: p for p in catalogue["parts"]}
        self.assertEqual(set(index["parts"]), set(cat_parts))
        seen_files = set()
        for mat, rel in index["filaments"].items():
            seen_files.add(rel)
            cfg = json.loads((ROOT / rel).read_text())
            self.assertEqual(cfg["type"], "filament")
            self.assertEqual(cfg["from"], "User")
            self.assertIn(index["printer"], cfg["compatible_printers"])
        for pid, entry in index["parts"].items():
            is_petg = cat_parts[pid]["material"] == "PETG"
            self.assertIn("pla", entry, pid)
            if is_petg:
                self.assertIn("petg", entry, pid)
            if pid.startswith("ElRobot_"):
                self.assertEqual(entry["default"], "pla")
                process = json.loads((ROOT / entry["pla"]).read_text())
                self.assertEqual(process['wall_loops'], '4')
                self.assertEqual(process['enable_support'], '1')
                self.assertEqual(process['support_type'], 'tree(auto)')
                self.assertEqual(process['support_threshold_angle'], '40')
                if pid in ('ElRobot_Base', 'ElRobot_Jaw_A', 'ElRobot_Jaw_B'):
                    self.assertEqual(process['brim_type'], 'outer_only')
                    self.assertEqual(process['brim_width'], '8')
            for key in ("petg", "pla"):
                if key not in entry:
                    continue
                rel = entry[key]
                seen_files.add(rel)
                cfg = json.loads((ROOT / rel).read_text())
                self.assertEqual(cfg["type"], "process")
                if pid == 'chassis':
                    self.assertEqual(cfg['enable_support'], '1')
                    self.assertEqual(cfg['support_type'], 'normal(auto)')
                    self.assertEqual(cfg['support_on_build_plate_only'], '1')
                self.assertEqual(cfg["from"], "User")
                self.assertEqual(cfg["inherits"], "0.20mm Standard @BBL A1M")
                self.assertIn(index["printer"], cfg["compatible_printers"])
        actual = {str(p.relative_to(ROOT)) for p in (ROOT / "cad/bambu").rglob("*.json") if p.name != "profiles.json"}
        self.assertEqual(seen_files, actual)


if __name__ == "__main__":
    unittest.main()
