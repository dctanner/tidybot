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
        custom = {p["id"]: p["file"] for p in parts if p["material"] == "petg"}
        official = {p["id"]: f"cad/print/so101/{p['id']}.stl" for p in parts if p["material"] != "petg"}
        self.assertEqual((len(custom), len(official)), (12, 6))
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
        self.assertEqual((len(guide["prints"]), len(guide["steps"])), (18, 18))
        self.assertFalse(any(p['id'].startswith('ddsm_') for p in guide['prints']))
        for i in (4,11):
            step = guide['steps'][i-1]
            self.assertTrue({'F-HAT-POST','F-M25x10'} <= {f['code'] for f in step['fasteners']})
            self.assertTrue({'hw_pi_fixings','hw_hat_supports','hw_hat_top'} <= set(step['purchased']))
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
        codes = {h["code"] for h in guide_data.parse_bom()["hardware"]}
        self.assertEqual(codes, set(guide_steps.HARDWARE_USE))

    def test_kit_schedule_distinguishes_motor_and_floor_screws(self):
        from guide_data import parse_bom
        rows = {h['code']: h for h in parse_bom()['hardware']}
        buttons = {code: row['qty'] for code, row in rows.items()
                   if row['item'].startswith('M3 × ') and 'button head' in row['item']}
        self.assertEqual(buttons, {'F-M3x6': 3+2, 'F-M3x8': 4+2+3+2, 'F-M3x12': 4, 'F-M3x50': 4})
        self.assertEqual(rows['F-M3-NUT']['qty'], 3+4+2)
        self.assertEqual(rows['F-M3-LOCK']['qty'],4)
        for code in ('F-M3x12','F-M3-LOCK'):
            self.assertIn('https://www.accu.co.uk/', rows[code]['source_html'])
        self.assertIn('KA2.5 × 12',rows['F-HUB']['item'])
        self.assertIn('countersunk',rows['F-HUB']['item'])
        self.assertIn('waveshare.com/wiki/UGV_Suspension',rows['F-HUB']['source_html'])
        self.assertEqual(rows['F-M25x10']['qty'], 4+4)
        self.assertFalse({'F-INS','F-TRAY','F-PI-DECK','F-HAT-TOP'} & rows.keys())
        self.assertNotIn('F-WRIST-SP',rows)
        self.assertEqual(rows['F-WRIST-M2']['qty'],4)
        self.assertEqual(len([h for h in rows.values() if h['supply']=='buy']),10)
        self.assertEqual(rows['F-HUB']['qty'], 6)
        self.assertIn('self-tapping', rows['F-HUB']['item'])
        for code,kind in [('F-PI-POST','female–female'),('F-HAT-POST','male–female')]:
            self.assertIn('20 mm',rows[code]['item'])
            self.assertIn(kind,rows[code]['item'])
        for code in ('F-PI-POST','F-HAT-POST'):
            self.assertEqual(rows[code]['qty'],4)
            self.assertIn('https://',rows[code]['source_html'])

    def test_buy_list_does_not_charge_for_kit_contents(self):
        from guide_data import parse_bom
        from guide_steps import HARDWARE_USE
        bom = parse_bom()
        self.assertEqual({r['code'] for r in bom['hardware'] if r['supply']=='included'},
                         {'F-PI-POST','F-PI-HAT','F-955','F-SERVO'})
        self.assertEqual(HARDWARE_USE['F-M3x6'], [9,14])
        self.assertIn(11,HARDWARE_USE['F-SERVO'])
        self.assertEqual(HARDWARE_USE['F-M3-NUT'],[9,11,12,16,17])
        self.assertEqual({code for code,steps in HARDWARE_USE.items() if 10 in steps},
                         {'F-HUB','F-M3-LOCK','F-M3x12'})
        self.assertEqual(HARDWARE_USE['F-M3x50'],[11,12])
        camera_lead, = [p for p in bom['purchased'] if 'IMX335-B supplied' in p['item']]
        self.assertEqual(camera_lead['supply'],'included')
        hat_leads, = [p for p in bom['purchased'] if p['item'].startswith('Short USB-A')]
        self.assertEqual((hat_leads['supply'],hat_leads['qty']),('optional',0))
        with self.assertRaisesRegex(ValueError,'Duplicate hardware code'):
            parse_bom('## Hardware\n| F-X | Bolt | 4 | $0.50 | Deck | — |\n## Included hardware\n| F-X | Bolt | 4 | $0.00 | Deck | — |')

    def test_bom_prices(self):
        from guide_data import parse_bom
        bom = parse_bom()
        published = json.loads((ROOT / 'guide/data/guide.json').read_text())['bom']
        for group in ('purchased', 'hardware'):
            for row, shown in zip(bom[group], published[group], strict=True):
                self.assertEqual(row['unit_usd_cents'], shown['unit_usd_cents'])
                self.assertEqual(row['allowance'], shown['allowance'])
                self.assertEqual(row['unit_usd_cents'] == 0, row['supply'] == 'included')
        total = sum(p['unit_usd_cents'] * p['qty'] for p in bom['purchased'] + bom['hardware']
                    if p['supply'] == 'buy')
        self.assertEqual(published['total_usd_cents'], total)
        self.assertIn(f'Estimated total: ${total/100:,.2f} USD', (ROOT / 'BOM.md').read_text().splitlines()[0])
        for invalid in ('', '$0.00', '-$1.00', '£4.50', '$1.005'):
            with self.assertRaises(ValueError):
                parse_bom(f'## Purchased\n| Example | 1 | {invalid} | Test | — |')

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
            is_custom = cat_parts[pid]["kind"] == "custom"
            self.assertIn("pla", entry, pid)
            if is_custom:
                self.assertIn("petg", entry, pid)
            for key in ("petg", "pla"):
                if key not in entry:
                    continue
                rel = entry[key]
                seen_files.add(rel)
                cfg = json.loads((ROOT / rel).read_text())
                self.assertEqual(cfg["type"], "process")
                self.assertEqual(cfg["from"], "User")
                self.assertEqual(cfg["inherits"], "0.20mm Standard @BBL A1M")
                self.assertIn(index["printer"], cfg["compatible_printers"])
        actual = {str(p.relative_to(ROOT)) for p in (ROOT / "cad/bambu").rglob("*.json") if p.name != "profiles.json"}
        self.assertEqual(seen_files, actual)


if __name__ == "__main__":
    unittest.main()
