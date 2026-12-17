#!/usr/bin/env python3
"""Generate guide/data/guide.json from the derived exports and the documents.

GLB files are used as exported. The wrist camera mount is shown on its own in its
bed frame, not placed on the arm. Purchased parts and leads come from the
display layer written by tools/guide_hardware.py.
"""
import json
import html
import re
import os
from pathlib import Path
import numpy as np
import trimesh
import guide_data as GD
import guide_steps as GS
from textcad import verify_export
from textcad_catalog import ROOT, CATALOGUE, VIEW_FROM_ROBOT, read_catalogue, part_transform, require_placement, sha, verify_hashes

OUTDIR = ROOT / 'guide/data'
from textcad_paths import selected
ASSEMBLY = selected()['assembly']
PRINTS = selected()['prints']
HARDWARE = ROOT / 'cad/generated/hardware/hardware.json'
BAMBU_INDEX = ROOT / 'cad/bambu/profiles.json'
BAMBU_README = 'cad/bambu/README.md'
GUIDE_INPUTS = ['cad/current-consumers.json', 'tools/textcad_paths.py', 'tools/guide_data.py', 'tools/guide_steps.py', 'tools/guide_export.py',
                'tools/guide_validate.py', 'guide/app.js', 'guide/index.html', 'guide/app.css', 'guide/serve.py', 'guide/ddsm-mount.png', 'guide/wrist-mount.png',
                'guide/push-fit.png', 'guide/wheel-mount.png', 'docs/img/pi5-hatch.jpg']
HOLD = ('Prototype: bench samples only. Wrist saddle on hold: 3 mm screw reach fails the servo clearance check. Open: shoulder servo pocket fit, screw access and load; '
        'shell roof edges; front panel hook, hatch, rocker and insulated spade fit; a Gemini USB plug that clears the swinging front panel; '
        'GPIO engagement; DDSM USB-C plug overlaps rear switch allowance; USB plug fit at the Pi; pack removal and battery voltage limits; '
        'IMX335-B fit and calibration; wiring, power and thermal tests.')


DRAWN = ('Purchased parts are illustrative; select a part to see how it is represented. '
         'Board clips, hub screws, wheel bolts and rear caster screws are drawn. The animation is illustrative, not a checked insertion path.')


def rel(p):
    return str(p.relative_to(ROOT))


def native_nodes(catalogue, receipt):
    """Metadata in robot mm; corrections act on native world-space Y-up metres."""
    scene = trimesh.load(ASSEMBLY / 'assembly.glb', force='scene', process=False)
    parts = {p['id']: p for p in catalogue['parts']}
    meta = {}
    for name in scene.graph.nodes_geometry:
        if name not in parts or name in meta:
            raise ValueError('Geometry must have one named node per part: ' + name)
        world, geometry = scene.graph[name]
        p = parts[name]
        require_placement(p, allow_unverified_reference=name == GS.OPTIONAL)
        correction = np.eye(4)
        if name == GS.OPTIONAL:
            if p['placement_status'] != 'unverified_reference':
                raise ValueError('Optional wrist must remain an unverified reference')
            # This common snapshot includes an unverified placement. Remove it;
            # never show this optional reference as fitted on the robot.
            correction = VIEW_FROM_ROBOT @ np.linalg.inv(part_transform(p, 'robot', catalogue, receipt['pose'], allow_unverified_reference=True)) @ np.linalg.inv(VIEW_FROM_ROBOT)
        mesh = scene.geometry[geometry].copy()
        mesh.apply_transform(np.linalg.inv(VIEW_FROM_ROBOT) @ correction @ world)
        meta[name] = dict(label=name, kind='printed', material=p['material'], color=p['color'],
                          reference_only=name == GS.OPTIONAL, placement_status=p['placement_status'], view_correction=correction.tolist(),
                          explode=GS.explode(name), bb=mesh.bounds.tolist(), c=mesh.centroid.tolist(),
                          provenance=p['provenance'], approx='Custom holder only; IMX335-B fit not measured.' if name == GS.OPTIONAL else '')
    if set(meta) != set(parts): raise ValueError('Incomplete native assembly')
    return meta


def hardware_nodes():
    """Purchased parts and leads: display shapes in robot mm, bound to the layer's inputs."""
    record = json.loads(HARDWARE.read_text())
    if sha(ROOT / record['glb']) != record['glb_sha256']:
        raise ValueError('Hardware layer GLB differs from its record; run tools/guide_hardware.py')
    try:
        verify_hashes(record['inputs_sha256'])
    except ValueError as error:
        raise ValueError('Hardware layer is stale; run tools/guide_hardware.py') from error
    meta = {}
    for name, part in record['parts'].items():
        meta[name] = dict(label=part['label'], kind='purchased', material='', color='', reference_only=False,
                          placement_status='display', view_correction=np.eye(4).tolist(), explode=part['explode'],
                          bb=part['bb'], c=part['c'], provenance=part['provenance'], approx=part['approx'], bom=part['bom'])
    return record, meta


def bambu_profiles():
    """Load Bambu Studio A1 mini profiles and return (index_data, bound_hashes)."""
    raw = json.loads(BAMBU_INDEX.read_text())
    hashes = {rel(BAMBU_INDEX): sha(BAMBU_INDEX), BAMBU_README: sha(ROOT / BAMBU_README)}
    filaments = {}
    for mat, path in raw['filaments'].items():
        cfg = json.loads((ROOT / path).read_text())
        h = sha(ROOT / path)
        hashes[path] = h
        filaments[mat] = dict(file=path, name=cfg['name'], sha256=h)
    processes = {}
    by_part = {}
    for pid, entry in raw['parts'].items():
        part_entry = dict(default=entry['default'])
        for mat in ('petg', 'pla'):
            if mat not in entry:
                continue
            path = entry[mat]
            if path not in processes:
                cfg = json.loads((ROOT / path).read_text())
                h = sha(ROOT / path)
                hashes[path] = h
                processes[path] = dict(file=path, name=cfg['name'], sha256=h)
            part_entry[mat] = dict(process=processes[path], filament=filaments[mat])
        by_part[pid] = part_entry
    summary = dict(printer=raw['printer'], readme=BAMBU_README, index=rel(BAMBU_INDEX),
                   filaments=list(filaments.values()),
                   processes=sorted(processes.values(), key=lambda x: x['file']),
                   parts=by_part)
    return summary, hashes


def print_record(p, receipt, bambu_for_part):
    official = p['kind'] != 'custom'
    preview = p['selected']['file'] if official else rel(PRINTS / (p['id'] + '.stl'))
    mesh = trimesh.load(ROOT / preview, force='mesh', process=False)
    check = p['print_check']
    if official:
        note = 'Official STL in its supplied orientation and scale: PLA+, 0.4 mm nozzle, 0.2 mm layers, 15% infill, supports above 45°, no supports in horizontal screw holes.'
        status = 'Not checked: print-check cannot read STL files. Not yet printed.'
    else:
        note = 'STEP file in print orientation. The preview is a mesh made from it.'
        if p['id'] == 'body_front_panel': note += ' Exterior face down.'
        elif p['id'] == GS.OPTIONAL: note += ' Side down. Keep the slot and pocket clear. Drill the four guides to 1.6 mm and tap M2 × 0.4 through. The PCB sits flush against the frame.'
        elif p['id'] == 'body_shell': note += ' Roof down. Check the shoulder opening and cable relief before assembly.'
        elif p['id'] == 'chassis': note += ' Floor down, shoulder tower, camera lip and four shelf keys up. Check the plain Ø3.4 holes and flat rear seats.'
        elif p['id'] in GS.CLIPS: note += ' Broad side down. Four interchangeable clips. Keep both slots clear and inspect all four round bumps.'
        elif p['id'] == 'battery_stop': note += ' Broad face down, two returns up.'
        elif p['id'].startswith('wheel_mount_'): note += ' Recessed inboard face down, raised stops up. Check the countersinks, both locknut slots and flat foot seats.'
        elif p['id'] == 'battery_deck': note += ' Underside down. Keep the two inward-facing hinge pivots intact.'
        elif p['id'] == 'battery_hatch': note += ' Solid exterior down. The two upper bosses snap onto the battery_deck pivots before shell installation. Pull from below to swing up.'
        elif p['id'] == 'electronics_deck': note += ' Flat underside down, integral 3 mm Pi seats up.'
        elif p['id'].startswith('servo_strap'): note += ' Outboard long side down; inspect the short roof over each button-head recess.'
        status = f"print-check on the STEP file: {check['status']}. Inspect the slice before printing."
        if not receipt['checks'][p['id']]['mesh']['watertight']:
            status += ' The derived STL has an open edge: slice from the STEP file.'
    return dict(id=p['id'], qty=p['qty'], material=p['material'] + ' / ' + p['color'], so101=official,
                file=p['selected']['file'], sha256=p['selected']['sha256'], preview=preview, preview_sha256=sha(ROOT / preview),
                format='STL' if official else 'STEP', extents=mesh.extents.tolist(), volume=round(p['volume_mm3']/1000, 3),
                volume_note='Solid CAD volume, not sliced plastic.', note=note, status=status,
                print_check=check, provenance=p['provenance'], orientation_html=GD.inline(note),
                supports=('Use automatic build-plate supports under the rear caster seat. Remove them before fitting the caster.'
                          if p['id']=='chassis' else 'Check the layers and supports in the slicer.'), settings=[],
                bambu=bambu_for_part,
                print_step='G-03' if p['id'] == GS.OPTIONAL else 'G-02' if official else 'G-01', used_in=[])


def build(write=True):
    catalogue = read_catalogue()
    assembly, prints = verify_export(ASSEMBLY), verify_export(PRINTS)
    meta = native_nodes(catalogue, assembly)
    hardware, hw_meta = hardware_nodes()
    if set(hw_meta) & set(meta): raise ValueError('Hardware ids clash with printed parts')
    meta.update(hw_meta)
    bom = GD.parse_bom()
    item_ids = {}
    keys = {key for key, _ in GS.BOM_USE}
    if {m['bom'] for m in hw_meta.values()} - keys - set(GS.HARDWARE_USE):
        raise ValueError('Hardware has no purchased item or fastener code')
    for row in bom['purchased']:
        matches = [(key, numbers) for key, numbers in GS.BOM_USE if key.lower() in row['item'].lower()]
        if len(matches) != 1: raise ValueError('BOM coverage must be unique: ' + row['item'])
        key, numbers = matches[0]
        item_ids[key] = row['id']
        nodes = sorted(n for n, m in hw_meta.items() if m['bom'] == key)
        row.update(steps=[f'G-{i:02d}' for i in numbers], nodes=nodes,
                   not_installed='' if nodes else 'Purchased part, not drawn in 3D.')
        row.pop('text')
    if {h['code'] for h in bom['hardware']} != set(GS.HARDWARE_USE): raise ValueError('Hardware schedule mapping stale')
    # A purchased part drawn in a step also gets its card in that step.
    for i, (_, _, _, focus, mode) in enumerate(GS.STEPS, 1):
        drawn = set(hw_meta) if mode == 'final' else set(focus)
        for row in bom['purchased']:
            sid = f'G-{i:02d}'
            if set(row['nodes']) & drawn and sid not in row['steps']:
                row['steps'] = sorted(row['steps'] + [sid])
    steps, installed = [], set()
    for i, (title, source, heading, focus, mode) in enumerate(GS.STEPS, 1):
        sid = f'G-{i:02d}'
        focus = list(focus)
        if mode == 'custom': focus = [p['id'] for p in catalogue['parts'] if p['kind'] == 'custom' and p['id'] != GS.OPTIONAL]
        if mode == 'final': focus = [n for n in meta if n != GS.OPTIONAL]
        nodes = {n: dict(s='old', g=1) for n in sorted(installed)} if mode == 'add' else {}
        animated = mode in ('add', 'bench')
        for j, n in enumerate(focus):
            nodes[n] = dict(s='new' if animated else 'focus')
            if animated:
                nodes[n]['k'] = [[round(j*.12, 2), meta[n]['explode'] if n in hw_meta else GS.explode(n)], [round(1.1+j*.12, 2), [0, 0, 0]]]
            if mode == 'add':
                installed.add(n)
        if i == 8:
            from cad_gemini import camera_frame
            t=camera_frame()
            nodes['chassis'].pop('k')
            # The housing approaches horizontally from the nose. Only
            # after it rests on the shelf do the screws move in axially.
            nodes['hw_gemini']['k']=[[0,[0,42,0]],[.62,[0,0,0]]]
            rear=(-52*t[:3,2]).tolist()
            nodes['hw_camera_screws']['k']=[[0,rear],[.68,rear],[1.32,[0,0,0]]]
        if i == 14:
            nodes['body_shell']['k']=[[0,[0,0,65]],[1.1,[0,0,0]]]
            nodes['lead_usb_gemini'].pop('k')
        if i == 15:
            from cad_front_panel import HINGE,SWING_DEG
            from datums import CAMT
            # These are the mating references, not moving with the panel.
            for n in ('body_shell','chassis','hw_gemini'):
                nodes[n]=dict(s='focus')
            a=np.deg2rad(SWING_DEG)
            up,out=CAMT[:3,1],CAMT[:3,2]
            unhook=-4*(up*np.cos(a)-out*np.sin(a))
            start=unhook+36*(up*np.sin(a)+out*np.cos(a))
            nodes['body_front_panel'].update(
                k=[[0,start.tolist()],[.3,unhook.tolist()],[.5,[0,0,0]]],
                hinge=dict(pivot=(CAMT@[0,*HINGE,1])[:3].tolist(),angle=SWING_DEG,close=[.5,1.1]))
        notes = [HOLD]
        if mode == 'instruction': notes.append('No 3D view for this step.')
        elif mode == 'reference': notes.append('The wrist camera mount is shown on its own, not placed on the arm. The camera, cable and screws are not modelled.')
        else: notes.append(DRAWN)
        if mode == 'bench' or (mode == 'preview' and focus and all(n in hw_meta for n in focus)):
            notes.append('Parts are shown where they will sit in the robot, without the printed body around them.')
        if i == GS.ARM_NOTE: notes.append('Follow the official SO-101 follower guide from joint 2 outward, leaving out the shoulder pan and base. The pose shown is for display, not a horn alignment.')
        fasteners = [h for h in bom['hardware'] if i in GS.HARDWARE_USE[h['code']]]
        purchased = [b for b in bom['purchased'] if sid in b['steps']]
        source_text = GD.section(source, heading)
        printed = [n for n in focus if n not in hw_meta]
        substeps = []
        for key, shown, *view in GS.SUBSTEPS.get(i, []):
            sub_title, sub_html = GD.substep(source_text, key)
            missing = [n for n in shown if n not in meta]
            if missing: raise ValueError(f'{sid} sub-step {key}: unknown parts {missing}')
            sub = dict(title=sub_title, html=sub_html, nodes=list(shown), az=view[0] if view else None)
            if i == 12 and 'battery_hatch' in shown:
                from cad_hatch import PIN, OPEN_DEG
                sub['hinge'] = dict(pivot=list(PIN), angle=OPEN_DEG if key=='Lift the flap' else -25.)
            substeps.append(sub)
        steps.append(dict(id=sid, stage=0 if i <= 3 else 1 if i <= 8 else 2, title=title,
                          source=dict(file=source, heading=heading, sha256=GD.sha(source)), source_text=source_text,
                          do=GD.blocks(source_text), printed=printed, purchased=[n for n in focus if n in hw_meta], purchased_cards=purchased,
                          fasteners=[dict(code=h['code'], qty=h['qty'] if h['qty_text'].isdigit() else None, item=h['item'], nodes=[],
                                          note=('Included in kit. ' if h['supply'] == 'included' else '')
                                          + ('' if h['qty_text'].isdigit() else 'Whole build: ' + h['qty_text'] + '. ')
                                          + html.unescape(re.sub('<[^>]+>', '', h['use_html']))) for h in fasteners],
                          html={'Printed parts': ', '.join(printed), 'Purchased parts': '; '.join(b['item'] for b in purchased),
                                'Fasteners': 'Selected fasteners are drawn. Quantities below are totals for the whole build, not for this step.',
                                'Tools': 'Drivers for the listed fasteners. Tool access has not been checked.',
                                'Cautions': HOLD, 'Check': 'A tick here is your own progress mark, not a test result.'},
                          gates=[], open_items=[], substeps=substeps,
                          scene=dict(nodes=nodes, mode=mode, preview=not animated, dur=round(1.1+(len(focus)-1)*.12, 2) if animated else 0,
                                     cam=dict(az=200 if i in GS.REAR_VIEW else 40, el=22, zoom=.9, frame='hi'), notes=notes)))
    bambu_info, bambu_hashes = bambu_profiles()
    records = [print_record(p, prints, bambu_info['parts'][p['id']]) for p in catalogue['parts']]
    for p in records: p['used_in'] = [s['id'] for s in steps if p['id'] in s['printed'] and s['stage'] > 0]
    inputs = dict(catalogue['inputs_sha256'])
    inputs.update(hardware['inputs_sha256'])
    inputs.update(bambu_hashes)
    inputs[rel(HARDWARE)] = sha(HARDWARE)
    inputs[hardware['glb']] = hardware['glb_sha256']
    inputs.update(GD.source_hashes())
    # Optional bench tools are not robot prints. Reject stale gauges if a
    # source seat, clip or lock changes before publishing downloads.
    gauges = json.loads((ROOT/'fit-check/manifest.json').read_text())
    verify_hashes(gauges['inputs'])
    verify_hashes(gauges['outputs'], ROOT/'fit-check')
    if sha(ROOT/'fit-check/make_plate.py') != gauges['script_sha256']:
        raise ValueError('Rebuild fit-check plate before exporting the guide')
    for path in ('manifest.json','map.png','joints.png','nose.png','cradle.png','Gemini-only.stl','Retest.stl','Nose-only.stl','bench.html','TidyBot-fit.3mf', 'TidyBot-fit.stl',
                 'PCB-only.stl','Hardware-only.stl','Servo-spares.stl','Mounts-only.stl'):
        inputs['fit-check/'+path] = GD.sha('fit-check/'+path)
    inputs[rel(CATALOGUE)] = sha(CATALOGUE)
    for path in GUIDE_INPUTS: inputs[path] = GD.sha(path)
    for directory, receipt in [(ASSEMBLY, assembly), (PRINTS, prints)]:
        inputs.update(receipt['inputs_sha256'])
        inputs[rel(directory / 'receipt.json')] = sha(directory / 'receipt.json')
        inputs.update({rel(directory / file): digest for file, digest in receipt['outputs_sha256'].items()})
    documents = GD.SOURCES + [BAMBU_README]
    articles = [GD.article(path) for path in documents if path != 'BOM.md']
    if len({a['id'] for a in articles}) != len(articles):
        raise ValueError('Duplicate guide document route')
    # Public viewers bind the public provenance records, not private model files.
    # Engineering receipts retain the original input hashes.
    inputs = {k:v for k,v in inputs.items() if not k.startswith('cad/vendor/')}
    inputs.update({rel(p):sha(p) for p in (ROOT/'cad/sources').rglob('provenance.json')})
    doc = dict(schema_version=2, generated=dict(by='tools/guide_export.py', sources=inputs,
                assembly=dict(file=rel(ASSEMBLY/'assembly.glb'), sha256=sha(ASSEMBLY/'assembly.glb')),
                hardware=dict(file=hardware['glb'], sha256=hardware['glb_sha256']), arm_pose=assembly['pose']),
               parts=meta, prints=records, steps=steps, bom=bom, documents=documents,
               articles=articles, power_items=[item_ids[key] for key in GS.POWER_ITEMS],
               bambu=dict(printer=bambu_info['printer'], readme=bambu_info['readme'], index=bambu_info['index'],
                          filaments=bambu_info['filaments'], processes=bambu_info['processes']),
               stages=[dict(n=n, name=name, steps=[s['id'] for s in steps if s['stage'] == n]) for n, name in enumerate(['Print', 'Prepare and test power', 'Assemble and test'])],
               printer=dict(name='Bambu A1 mini', limit=[170, 170, 175], bed=180,
                            totals=dict(custom_definitions=sum(p['kind'] == 'custom' for p in catalogue['parts']), so101_definitions=sum(p['kind'] != 'custom' for p in catalogue['parts']))),
               printing=dict(fits=[], so101_note='Six unmodified official PLA+ arm STL files in their supplied orientation. The wrist camera holder is a separate custom PETG print.'),
               tools='Hex drivers including a long straight 2 mm hex for Gemini, calipers, pilot gauges, M2 tap and 1.6 mm drill, multimeter and protected power-test equipment.',
               carries=[f'{len(prints["parts"])-1} printed parts are placed in the model. The wrist camera mount is shown on its own.',
                        f'{len(hw_meta)} purchased parts and leads are drawn for orientation, not fit checks. Gold marks the wheel locknuts.'],
               unmodelled_hardware=catalogue['unmodelled_hardware'], open_items=[dict(id='HOLD', severity='hold', html=HOLD, action_html='See docs/STATUS.md and VALIDATION.md.')],
               release_approved=False)
    verify_hashes(inputs)
    if write:
        OUTDIR.mkdir(parents=True, exist_ok=True)
        tmp = OUTDIR / 'guide.json.tmp'
        tmp.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':'))+'\n')
        os.replace(tmp, OUTDIR/'guide.json')
        print(f'Generated {len(records)} prints, {len(steps)} steps, {len(bom["purchased"])} purchased and {len(bom["hardware"])} hardware rows')
    return doc


if __name__ == '__main__':
    build()
