#!/usr/bin/env python3
"""Headless browser check of the build guide (Playwright Chromium). Starts its own server on a free port.

    .venv/bin/python guide/test_guide.py [--shots]      # --shots saves screenshots under .tmp/guide-browser/

Visits the overview, power guide, every print part, the buy list and every assembly step. Fails on any console error, page error,
failed or non-local request, an empty 3D canvas, or a step whose highlighted parts are not drawn inside the frame.
"""
import glob, hashlib, json, socket, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent / '.tmp/guide-browser'
SHOTS = {'home': 'overview', 'print/camera_base': 'finned-base-print', 'print/camera_house':'trim-print', 'print/ups_adapter':'ups-adapter-print', 'print/body_shell': 'shell-print', 'print/chassis': 'chassis-print',
         'buy': 'current-bom', 'print/wrist_camera_mount': 'wrist-print', 'step/G-04': 'dry-fit', 'step/G-05': 'power-harness', 'step/G-07': 'single-servo', 'step/G-11': 'deck-and-pi', 'step/G-09': 'chassis-wheels', 'step/G-12': 'rear-controls', 'step/G-13': 'harness',
         'step/G-15': 'front-slot-assembly', 'step/G-16': 'arm-servos', 'step/G-17': 'wrist-mount-reference', 'step/G-18': 'current-print-assembly'}


SUB_SHOTS = {('G-05',0): 'ups.png', ('G-05',1): 'ups-controls.png', ('G-11',3): 'anchor.png', ('G-15',0): 'camera-clips.png', ('G-18',2): 'backplate.png', ('G-18',0): 'shell-off.png',
             ('G-06',1):'kit.png',('G-10',1):'socket.png',('G-10',6):'guards.png',('G-11',0):'servo-seat.png',('G-11',1):'board-stack.png',('G-13',1):'tower-fixing.png',('G-13',2):'guard-fixings.png',('G-13',3):'wire-guards.png',
             ('G-14',1):'rear-clips.png',('G-14',2):'side-clips.png',
             ('G-14',3):'panel-holes.png',('G-14',4):'rear-ports.png',('G-08',2):'pi-power.png'}


def chrome():
    """same lookup as tools/render.py: an already-installed Playwright Chromium, else Playwright's default"""
    c = sorted(glob.glob(str(Path.home() / '.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))
    return c[-1] if c else None


def main():
    shots = '--shots' in sys.argv
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, str(HERE / 'serve.py'), '--port', str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f'http://127.0.0.1:{port}/'
    fails, rows = [], []
    try:
        time.sleep(0.8)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=chrome(), args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            pg = br.new_page(viewport=dict(width=1440, height=900))
            errs = []
            pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
            pg.on('requestfailed', lambda r: errs.append('requestfailed: ' + r.url))
            pg.on('response', lambda r: errs.append(f'http {r.status}: {r.url}') if r.status >= 400 else None)
            pg.on('request', lambda r: errs.append('external request: ' + r.url) if not r.url.startswith((base, 'data:', 'blob:')) else None)
            pg.goto(base); pg.wait_for_function('window.__guide && window.__guide.ready', timeout=60000)
            G = pg.evaluate('({steps: __guide.steps, prints: __guide.prints})')
            doc = pg.request.get(base + 'data/guide.json').json()
            if len(G['prints']) != 19 or len(G['steps']) != 18: fails.append('wrong current inventory/step count')
            for retired in ['cad/step/body_front_panel.step','cad/step/gemini_holder.step','cad/step/chassis.step',
                            'cad/step/wheel_mount_left.step','cad/step/wheel_mount_right.step']:
                if pg.request.get(base+retired).status!=404:fails.append('obsolete download: '+retired)
            # Geometry loaded by the actual browser must preserve native hierarchy,
            # units and the optional reference correction, not just nonempty pixels.
            bounds = pg.evaluate('__guide.geometryBounds()')
            for name, part in doc['parts'].items():
                lo, hi = part['bb']
                expected = [[lo[0]/1000, lo[2]/1000, -hi[1]/1000], [hi[0]/1000, hi[2]/1000, -lo[1]/1000]]
                error = max(abs(bounds[name][i][j]-expected[i][j]) for i in range(2) for j in range(3))
                if error > 0.000002: fails.append(f'{name}: browser world bounds delta {error} m')
            def shot(key):
                if shots and key in SHOTS:
                    EVIDENCE.mkdir(parents=True, exist_ok=True); pg.screenshot(path=str(EVIDENCE / (SHOTS[key] + '.png')))
            def nav(h):
                pg.evaluate('h => { location.hash = h }', h); pg.wait_for_timeout(60)
            # overview
            if not pg.locator('#view-home .card').count(): fails.append('overview: no cards')
            shot('home')
            # The harness is part of the main app, not an independently maintained page.
            pg.click('#tabs [data-tab=power]')
            pg.wait_for_selector('#power-list')
            power = pg.locator('#power-list input[data-buy]')
            if power.evaluate_all('els => els.map(el => el.dataset.buy)') != doc['power_items']:
                fails.append('power: expected harness BOM rows in wiring order')
            if pg.locator('#power-list .estimate').count() != len(doc['power_items']):
                fails.append('power: missing line prices')
            if not pg.locator('#power-list a[href*="ups-module-3s.htm"]').count():
                fails.append('power: missing UPS link')
            if shots: pg.screenshot(path=str(EVIDENCE / 'power.png'))
            first = power.first.get_attribute('data-buy')
            power.first.check()
            nav('#/buy')
            shared = pg.locator(f'#view-buy input[data-buy="{first}"]')
            if not shared.is_checked(): fails.append('power: purchase not shared with Buy')
            shared.uncheck()
            nav('#/power')
            if power.first.is_checked(): fails.append('power: Buy change not reflected')
            pg.click('.power-nav a[href="#/power/wiring"]')
            pg.wait_for_selector('#view-power [data-topic=wiring] ol')
            if 'acrylic insulating board' not in pg.inner_text('#view-power article'):
                fails.append('power: missing insulation hold')
            pg.select_option('#doc-select', 'print-check-findings')
            pg.wait_for_selector('#view-power [data-topic=print-check-findings] table')
            pg.click('.power-nav a[href="#/step/G-05"]')
            pg.wait_for_function('__guide.state().step === "G-05"')
            rows.append(('power', len(doc['power_items']), 'parts'))
            # print parts
            for p in G['prints']:
                nav('#/print/' + p)
                pg.wait_for_function('p => __guide.printLoaded === p', arg=p, timeout=20000)
                r = pg.evaluate('__guide.probe()')
                for a in pg.locator('#print-info a.dl').all():
                    href = a.get_attribute('href')
                    response = pg.request.get(base.rstrip('/') + href)
                    record = next(x for x in doc['prints'] if x['id'] == p)
                    expected = doc['generated']['sources'].get(href.lstrip('/'))
                    if response.status != 200 or hashlib.sha256(response.body()).hexdigest() != expected:
                        fails.append(f'{p}: changed/missing download {href}')
                st = 200
                rows.append(('print ' + p, r['nonBackground'], r['printPixels']))
                if r['printPixels'] < 10: fails.append(f'{p}: actual printed mesh not visible')
                if r['nonBackground'] < 0.05: fails.append(f'print {p}: canvas nearly empty ({r["nonBackground"]:.3f})')
                if st != 200: fails.append(f'print {p}: STL download {href} -> {st}')
                shot('print/' + p)
            # buy
            nav('#/buy'); pg.wait_for_selector('#view-buy table.bom')
            bom = json.loads((HERE / 'data/guide.json').read_text())['bom']
            want = (sum(r['supply']!='included' for r in bom['purchased']),
                    sum(r['supply']=='buy' for r in bom['hardware']))
            got = (pg.locator('#view-buy input[data-buy]').count(), pg.locator('#view-buy input[data-hw]').count())
            if got != want: fails.append(f'buy: expected {want[0]} purchased / {want[1]} hardware rows, found {got[0]} / {got[1]}')
            required = sum(r['supply']=='buy' for r in bom['purchased']+bom['hardware'])
            if pg.input_value('#country') != 'UK': fails.append('buy: UK should be the default')
            for market, symbol, store in [('UK','£','www.accu.co.uk'), ('US','$','accu-components.com/us')]:
                pg.select_option('#country', market)
                prices, total = {}, 0
                for part in bom['purchased'] + bom['hardware']:
                    offer = part['offers'][market]
                    cents = offer['unit']
                    if cents is None:
                        prices[part.get('code') or part['id']] = 'TBD'
                        continue
                    if part['supply'] == 'buy':
                        cents *= part['qty']
                        total += cents
                    prices[part.get('code') or part['id']] = ('≈' if offer['allowance'] else '') + f'{symbol}{cents/100:,.2f}'
                shown = pg.locator('#view-buy .estimate').evaluate_all('''els => Object.fromEntries(els.map(el => {
                    const d = el.closest('tr,label').querySelector('input').dataset;
                    return [d.buy || d.hw || d.supplied, el.textContent];
                }))''')
                if shown != prices: fails.append(f'buy: missing or incorrect {market} row estimates')
                estimate = f'{symbol}{total/100:,.2f}'
                if pg.inner_text('#total') != estimate: fails.append(f'buy: incorrect {market} total')
                if not pg.locator(f'#view-buy a[href*="{store}"][href*="987990-SPK30"]').count():
                    fails.append(f'buy: wrong hub screw link for {market}')
            pg.fill('[data-price="F-M3x6"]', '2.25')
            pg.press('[data-price="F-M3x6"]', 'Tab')
            if pg.inner_text('#spent') != '$2.25' or pg.inner_text('#total') != estimate:
                fails.append('buy: paid hardware cost not tracked separately')
            pg.check('[data-hw="F-HUB"]')
            pg.select_option('#country', 'UK')
            if pg.inner_text('#spent') != '£0.00' or not pg.is_checked('[data-hw="F-HUB"]'):
                fails.append('buy: countries should share ticks but not paid amounts')
            pg.select_option('#horn-spares', '4')
            if pg.inner_text('#total') != f"£{(bom['totals']['UK']-39*4)/100:,.2f}":
                fails.append('buy: incorrect GBP spare credit')
            pg.select_option('#horn-spares', '0')
            nav('#/power')
            pg.select_option('#country', 'US')
            if 'Line (USD)' not in pg.text_content('#power-list') or not pg.locator('#power-list a[href*="ups-module-3s.htm"]').count():
                fails.append('power: currency or stores did not switch')
            nav('#/buy')
            pg.reload(); pg.wait_for_function('window.__guide && __guide.ready')
            if pg.input_value('#country') != 'US' or pg.inner_text('#spent') != '$2.25':
                fails.append('buy: country or payment not restored')
            pg.uncheck('[data-hw="F-HUB"]')
            pg.fill('[data-price="F-M3x6"]', '')
            pg.press('[data-price="F-M3x6"]', 'Tab')
            if pg.inner_text('#n-buy') != f'0/{required}': fails.append('buy: supplied or optional items affect progress')
            if not {'F-PI-POST','F-HAT-POST','F-M25x6','F-K30','F-SEAT','F-SHIM'} <= {p['code'] for p in bom['hardware']}:
                fails.append('buy: missing level chassis hardware')
            supplied = [p.get('code',p.get('id')) for p in bom['hardware']+bom['purchased'] if p['supply']=='included']
            checked = pg.locator('#included-parts input[data-supplied]:checked:disabled')
            if checked.evaluate_all('els => els.map(e => e.dataset.supplied)') != supplied:
                fails.append('buy: kit contents must be pre-checked and non-orderable')
            pg.check('#bh')
            if pg.locator('#included-parts').count(): fails.append('buy: supplied items not hidden')
            pg.uncheck('#bh')
            pg.fill('#bq', 'Servo and horn screws')
            if pg.inner_text('#total') != estimate: fails.append('buy: search changed total')
            if not pg.locator('#included-parts label').filter(has_text='Servo and horn screws').is_visible():
                fails.append('buy: supplied screws not searchable')
            pg.fill('#bq','')
            if pg.locator('#view-buy [data-hw="F-M3x6"]').count()!=1: fails.append('buy: M3 × 6 not consolidated')
            for n in (2,4,0):
                pg.select_option('#horn-spares',str(n))
                if pg.inner_text('#horn-shortfall')!=str(4-n): fails.append('wrong spare screw shortfall')
                if pg.inner_text('#total')!=f'${(total-50*n)/100:,.2f}': fails.append('incorrect spare credit')
                if pg.locator('#view-buy [data-hw="F-M3x6"]').count()!=int(n<4): fails.append('covered screws still orderable')
                for code in ('F-M3x12','F-M3-LOCK'):
                    if pg.locator(f'#view-buy [data-hw="{code}"]').count()!=1: fails.append(f'wheel hardware missing: {code}')
            optional = next(p for p in bom['purchased'] if p['supply']=='optional')
            box = pg.locator(f'#view-buy input[data-buy="{optional["id"]}"]')
            box.check()
            if pg.inner_text('#total') != estimate: fails.append('buy: optional tick changed total')
            if pg.inner_text('#n-buy') != f'0/{required}': fails.append('buy: optional tick affected progress')
            box.uncheck()
            shot('buy')
            # steps
            for sid in G['steps']:
                nav('#/step/' + sid)
                pg.wait_for_function('s => __guide.state().step === s && __guide.state().mode === "step"', arg=sid)
                title = pg.inner_text('#step-info h2')
                st0 = pg.evaluate('__guide.state()')
                visible = pg.evaluate('__guide.visible()')
                if st0['sceneMode'] == 'reference':
                    if visible != ['wrist_camera_mount']: fails.append(sid + ': reference not isolated')
                elif 'wrist_camera_mount' in visible: fails.append(sid + ': wrist mount falsely shown installed')
                if st0['sceneMode'] == 'instruction':
                    if visible or pg.locator('#c').is_visible() or not pg.locator('#instruction-only').is_visible():
                        fails.append(sid + ': instructional step misleadingly shows geometry')
                    if not pg.locator('#step-info ol li').count(): fails.append(sid + ': no source instructions')
                    rows.append((sid, 'instructional-only'))
                    shot('step/' + sid)
                    continue
                pg.evaluate('__guide.seek(0)'); a = pg.evaluate('__guide.probe()')
                pg.evaluate('__guide.seek(1)'); b = pg.evaluate('__guide.probe()')
                rows.append((sid, b['nonBackground'], b['hiPixels'], b['inFrame'], a['inFrame'], st0['dur']))
                frame_px = b['w'] * b['h']
                if not title: fails.append(f'{sid}: no title')
                if sid == 'G-10':
                    diagram = pg.locator('#step-info img[src="/wheel-mount.png"]')
                    if not diagram.count() or not diagram.evaluate('async img => { await img.decode(); return img.naturalWidth > 0 }'):
                        fails.append('G-10: wheel mount diagram missing')
                    for code in ('SSB-M3-12-A2','HNN-M3-A2'):
                        if pg.locator(f'#step-info table.mini a[href*="{code}"]').count()!=1:
                            fails.append(f'G-10: missing wheel hardware link {code}')
                    if not pg.locator('#step-info table.mini a[href*="UGV_Suspension"]').count() or 'KA2.5 × 12' not in pg.inner_text('#step-info'):
                        fails.append('G-10: expected Waveshare reference and countersunk screw size')
                if sid=='G-11' and not {'camera_base','hw_tower_screw','chassis'} <= set(visible):
                    fails.append('G-11: incomplete camera tower anchor')
                if sid=='G-13' and not {'ups_adapter','hw_ups','hw_guard_screws'} <= set(visible):
                    fails.append('G-13: incomplete carrier assembly')
                if b['nonBackground'] < 0.03: fails.append(f'{sid}: canvas nearly empty ({b["nonBackground"]:.3f})')
                if b['hiPixels'] < 0.0015 * frame_px: fails.append(f'{sid}: highlighted parts cover only {b["hiPixels"]} px at the end state')
                if a['hiPixels'] < 0.0015 * frame_px: fails.append(f'{sid}: highlighted parts cover only {a["hiPixels"]} px at the start of the animation')
                if b['inFrame'] < 0.95: fails.append(f'{sid}: only {b["inFrame"]:.2f} of the highlighted boxes is in frame at the end')
                if a['inFrame'] < 0.95: fails.append(f'{sid}: only {a["inFrame"]:.2f} of the highlighted boxes is in frame at the start')
                if pg.locator('#step-info .part').count() == 0: fails.append(f'{sid}: no parts listed beside the view')
                if pg.locator('#step-info ol li').count() == 0: fails.append(f'{sid}: no instructions')
                if sid in ('G-09', 'G-15'): pg.evaluate('__guide.seek(0.55)')
                shot('step/' + sid)
                # each sub-step: its parts drawn and inside the frame, the rest ghosted
                for k in range(pg.evaluate('__guide.substeps()')):
                    pg.evaluate('k => __guide.sub(k)', k)
                    if pg.evaluate('__guide.state().sub') != k: fails.append(f'{sid}.{k+1}: sub-step not selected')
                    if sid == 'G-18' and k<2:
                        open_parts = set(pg.evaluate('__guide.visible()'))
                        if open_parts != set(visible) - {'body_shell','camera_house','hw_button','hw_barrel'}:
                            fails.append('G-18: incorrect shell-off model')
                    r = pg.evaluate('__guide.probe()')
                    rows.append((f'{sid}.{k+1}', r['nonBackground'], r['hiPixels'], r['inFrame']))
                    if r['hiPixels'] < 0.0015 * frame_px: fails.append(f'{sid}.{k+1}: sub-step parts cover only {r["hiPixels"]} px')
                    if r['inFrame'] < 0.95: fails.append(f'{sid}.{k+1}: only {r["inFrame"]:.2f} of the sub-step parts in frame')
                    if not pg.locator('#subcap').is_visible(): fails.append(f'{sid}.{k+1}: no sub-step caption')
                    if shots and (sid, k) in SUB_SHOTS:
                        EVIDENCE.mkdir(parents=True, exist_ok=True); pg.screenshot(path=str(EVIDENCE / SUB_SHOTS[(sid, k)]))
                if pg.evaluate('__guide.substeps()'): pg.evaluate('__guide.sub(-1)')
            # interactions on one step
            nav('#/step/G-15'); pg.wait_for_function('__guide.state().step === "G-15"')
            pg.keyboard.press('ArrowRight'); pg.wait_for_function('__guide.state().step === "G-16"')
            pg.keyboard.press('ArrowLeft'); pg.wait_for_function('__guide.state().step === "G-15"')
            pg.evaluate('__guide.seek(1)'); pg.click('#b-replay')
            if not pg.evaluate('__guide.state().playing'): fails.append('replay did not start the animation')
            pg.wait_for_function('!__guide.state().playing', timeout=15000)
            pg.click('#b-explode'); pg.wait_for_function('__guide.state().explode === 1', timeout=5000)
            if shots: pg.screenshot(path=str(EVIDENCE / 'step-G-15-exploded.png'))
            pg.click('#b-explode'); pg.wait_for_function('__guide.state().explode === 0', timeout=5000)
            # click-to-identify: click the canvas where a highlighted part is, then via the list
            box = pg.locator('#c').bounding_box()
            # Search a small on-canvas grid rather than assuming its centre is solid.
            hit = False
            for y in (.5, .4, .6, .3, .7):
                for x in (.5, .4, .6, .3, .7):
                    pg.mouse.click(box['x'] + box['width'] * x, box['y'] + box['height'] * y)
                    if pg.evaluate('__guide.state().sel'):
                        hit = True; break
                if hit: break
            if not hit or not pg.locator('#ident').is_visible(): fails.append('canvas ray selection failed')
            selected = pg.evaluate('__guide.state().sel')
            buttons = pg.locator('#step-info .part').all()
            if selected=='camera_house':pg.mouse.click(box['x']+5,box['y']+5)
            next(b for b in buttons if b.get_attribute('data-n')=='camera_house').click()
            if not pg.evaluate('__guide.state().sel'): fails.append('clicking a part in the list selected nothing')
            if shots: pg.screenshot(path=str(EVIDENCE / 'step-G-15-identify.png'))
            pg.click('#b-isolate')
            if not pg.evaluate('__guide.state().isolate'): fails.append('isolation toggle failed')
            if set(pg.evaluate('__guide.visible()')) != {'camera_house'}: fails.append('isolated wrong geometry')
            pg.click('#b-isolate')
            pg.click('#b-ghost')
            # persistence + deep link
            pg.click('#s-done'); nav('#/print/chassis'); pg.wait_for_function('__guide.printLoaded === "chassis"'); pg.click('#p-done'); pg.wait_for_function('__guide.printLoaded === "chassis"')    # marking re-renders the part; let its STL fetch finish before leaving
            pg.goto(base + '#/step/G-15'); pg.reload(); pg.wait_for_function('window.__guide && __guide.ready && __guide.state().step === "G-15"', timeout=60000)
            store = json.loads(pg.evaluate('localStorage.getItem("tidybot-guide-current-v3")'))
            if not store['steps'].get('G-15') or not store['printed'].get('chassis'): fails.append('progress was not persisted across reload')
            if pg.locator('#step-list .item.done').count() != 1: fails.append('done step not marked in the sidebar after reload')
            # narrow layout
            pg.set_viewport_size(dict(width=420, height=860)); pg.wait_for_timeout(300); pg.evaluate('__guide.seek(1)')
            r = pg.evaluate('__guide.probe()')
            if r['hiPixels'] < 200 or r['inFrame'] < 0.95: fails.append(f'narrow layout: highlighted parts not in frame ({r["hiPixels"]} px, {r["inFrame"]:.2f})')
            if pg.evaluate('document.documentElement.scrollWidth > innerWidth + 2'): fails.append('narrow layout: page scrolls sideways')
            if shots: pg.screenshot(path=str(EVIDENCE / 'mobile-step-G-15.png'))
            for page in ('power', 'power/review', 'power/wiring', 'power/print-check-findings'):
                nav('#/' + page)
                if pg.evaluate('document.documentElement.scrollWidth > innerWidth + 2'):
                    fails.append(page + ': narrow layout scrolls sideways')
            errs += ['app error: ' + e for e in pg.evaluate('__guide.errors')]
            fails += errs
            br.close()
    finally:
        srv.terminate(); srv.wait(timeout=5)
    for r in rows: print(*[f'{x:.3f}' if isinstance(x, float) else x for x in r])
    print(f'\n{len(rows)} views visited, {len(fails)} failures')
    for f in fails: print('FAIL', f)
    if shots:
        (EVIDENCE/'result.json').write_text(json.dumps(dict(views=rows, failures=fails,
            screenshots={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in EVIDENCE.glob('*.png')}), indent=2)+'\n')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
