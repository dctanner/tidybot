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
import guide_study as study
from textcad import verify_export
from textcad_catalog import ROOT, CATALOGUE, VIEW_FROM_ROBOT, read_catalogue, part_transform, require_placement, sha, verify_hashes

OUTDIR = ROOT / 'guide/data'
from textcad_paths import selected
ASSEMBLY = selected()['assembly']
PRINTS = selected()['prints']
HARDWARE = ROOT / 'cad/generated/hardware/hardware.json'
BAMBU_INDEX = ROOT / study.OUT / 'profiles.json'
BAMBU_README = GD.GUIDE+'/Profiles.md'
GUIDE_INPUTS = ['cad/current-consumers.json', 'tools/textcad_paths.py', 'tools/guide_data.py', 'tools/guide_steps.py', 'tools/guide_export.py',
                'tools/guide_validate.py', 'guide/app.js', 'guide/index.html', 'guide/app.css', 'guide/serve.py',
                'guide/wrist-mount.png', 'guide/wheel-mount.png','cad/bambu/profiles.json',
                'cad/bambu/process/tidybot_shell_petg.json',study.STUDY+'/cad/generated/mechanical-review.json',
                study.STUDY+'/01-One-piece-shell.jpg',study.STUDY+'/Fit-surround.mp4',study.STUDY+'/02-Layout.jpg',study.STUDY+'/06-Camera-house.jpg',study.STUDY+'/07-Tower-anchor.jpg',
                study.STUDY+'/03-Adapter.jpg',study.STUDY+'/04-Service.jpg',study.STUDY+'/08-Wheel-wall.jpg',study.STUDY+'/09-UPS-panels.jpg',
                study.STUDY+'/10-Wire-guards.jpg',study.STUDY+'/11-Low-stack.jpg',study.STUDY+'/UPS-removal.mp4',
                study.STUDY+'/12-Rear-clips.jpg',study.STUDY+'/Rear-clip.mp4',
                study.STUDY+'/tools/validate_orbbec.py',study.STUDY+'/cad/generated/orbbec-fit.json',
                study.STUDY+'/13-Rear-controls.jpg',study.STUDY+'/14-Inward-USB.jpg',study.STUDY+'/15-Tower-opening.jpg',
                study.STUDY+'/16-Socket-access.jpg',study.STUDY+'/17-Servo-seat.jpg']
HOLD = ('Unpowered mechanical study. Verify kit insulation, panel thickness and M2.5 engagement. '
        'No live cells, charging, power or motion. Wrist mount on hold for servo clearance. '
        'Fit, stability, thread retention and cooling still require physical checks.')


DRAWN = ('Purchased parts are illustrative; select a part to see how it is represented. '
         'The model shows connector ends, not a complete loom. Animation does not establish a safe insertion path.')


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


def bambu_profiles(write=False):
    """Load Bambu Studio A1 mini profiles and return (index_data, bound_hashes)."""
    raw = study.profiles(write)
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
    changed = p['id'] in study.CHANGED
    preview = (p['selected']['file'] if official else study.OUT+'/'+p['id']+'.stl' if changed
               else rel(PRINTS / (p['id'] + '.stl')))
    mesh = trimesh.load(ROOT / preview, force='mesh', process=False)
    check = p['print_check']
    if official:
        note = 'Official STL in its supplied orientation and scale: PLA+, 0.4 mm nozzle, 0.2 mm layers, 15% infill, supports above 45°, no supports in horizontal screw holes.'
        status = 'Not checked: print-check cannot read STL files. Not yet printed.'
    else:
        note = 'STEP file in print orientation. The preview is a mesh made from it.'
        if changed:
            notes = dict(
                chassis='Floor down. Inspect the wheel webs, spring slots, caster seat and Pi posts. Check the 31.6 × 24.6 mm servo pocket and all four M2 lands. Trial-fit the unpowered servo without forcing it.',
                body_shell='Broad exterior roof down. The cable notch is in the chassis tower only. Check the four clip hooks and round rear bores: Ø11.8 mm push-button and Ø7.55 mm DC5521 jack. Classic walls, 15% infill, no brim.',
                camera_base='PCB lands and full rear edge down. V2.0 only. Trial: no supports, four Arachne walls and 25% infill. Check the shaped saddle pockets, front stops, side sockets, M3 recesses and 13 vents.',
                camera_house='Front rim down. Gemini 335 V2.0 only. Inspect the two 2.25 mm lower fingers and both inside rear catches. Dry-fit on the matching holder before installing the camera.',
                ups_adapter='Flat underside down. Four Classic walls, 25% infill, no supports in the trial slice. Inspect the upright and its horizontal countersink 18 mm above the bed, plus four M2.5 underside seats.')
            wheel='Recessed inboard face down, raised stops up. Check both 5 mm feet and open nut seats. The 42 mm bolt spacing is unchanged.'
            note += ' '+(wheel if p['id'].startswith('wheel_mount_') else notes[p['id']])
        elif p['id'] == GS.OPTIONAL: note += ' Rear of camera rails down, four PCB pilots vertical. Keep the slot and pocket clear. Drill the four guides to 1.6 mm and tap M2 × 0.4 through. The PCB sits flush against the frame.'
        elif p['id'] in GS.ARM:
            if p['id'] == 'ElRobot_Base':
                note += ' Keep the long diagonal rail flat on the bed. Do not auto-orient or place on the horn face.'
            elif p['id'].startswith('ElRobot_Jaw_'):
                note += ' Keep all three heel flats down with rack and finger rising in a V. Do not auto-orient.'
            note += ' ElRobot: PLA, four walls. Use the matched pinion and jaws. Dry-fit only.'
        status = f"print-check on the STEP file: {check['status']}. Inspect the slice before printing."
        if not changed and not receipt['checks'][p['id']]['mesh']['watertight']:
            status += ' The derived STL has an open edge: slice from the STEP file.'
    return dict(id=p['id'], qty=p['qty'], material=p['material'] + ' / ' + p['color'], so101=official,
                file=p['selected']['file'], sha256=p['selected']['sha256'], preview=preview, preview_sha256=sha(ROOT / preview),
                format='STL' if official else 'STEP', extents=mesh.extents.tolist(), volume=round(p['volume_mm3']/1000, 3),
                volume_note='Solid CAD volume, not sliced plastic.', note=note, status=status,
                print_check=check, provenance=p['provenance'], orientation_html=GD.inline(note),
                supports=('Use Slim Wrist PETG with build-plate tree supports and an 8 mm outer brim. Check stability and the thin idler lip. Bench only.'
                          if p['id'] == GS.OPTIONAL
                          else 'Use the Diagonal PLA profile: automatic trees at 40° and an 8 mm outer brim. Check first-layer adhesion and support removal from the slide.'
                          if p['id'] in ('ElRobot_Base','ElRobot_Jaw_A','ElRobot_Jaw_B')
                          else 'Use ElRobot PLA with automatic trees at 40°. Keep the gear teeth and screw holes clear.'
                          if p['id'].startswith('ElRobot_')
                          else 'Use automatic build-plate supports. Clear the caster seat and all four Pi access bores.'
                          if p['id']=='chassis' else 'Supports off in the trial profile. Inspect the slice before printing.'
                          if changed else 'Check the layers and supports in the slicer.'), settings=[],
                bambu=bambu_for_part,
                print_step='G-03' if p['id'] == GS.OPTIONAL else 'G-02' if p['id'] in GS.ARM else 'G-01', used_in=[])


def build(write=True):
    catalogue = read_catalogue()
    assembly, prints = verify_export(ASSEMBLY), verify_export(PRINTS)
    meta = native_nodes(catalogue, assembly)
    hardware, hw_meta = hardware_nodes()
    if set(hw_meta) & set(meta): raise ValueError('Hardware ids clash with printed parts')
    inventory=study.inventory(catalogue)
    meta,study_inputs=study.assets(inventory,rel(ASSEMBLY/'assembly.glb'),meta,hardware,hw_meta,write)
    hw_meta={n:v for n,v in meta.items() if v['kind']=='purchased'}
    bom = GD.study_bom()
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
        if mode == 'custom': focus = [p['id'] for p in inventory if p['id'] not in GS.ARM and p['id'] != GS.OPTIONAL]
        if mode == 'final': focus = [n for n in meta if n != GS.OPTIONAL]
        nodes = {n: dict(s='old', g=1) for n in sorted(installed)} if mode == 'add' else {}
        animated = mode in ('add', 'bench')
        for j, n in enumerate(focus):
            nodes[n] = dict(s='new' if animated else 'focus')
            if animated:
                nodes[n]['k'] = [[round(j*.12, 2), meta[n]['explode'] if n in hw_meta else GS.explode(n)], [round(1.1+j*.12, 2), [0, 0, 0]]]
            if mode == 'add':
                installed.add(n)
        duration=GS.motion(i,nodes)
        notes = [HOLD]
        if mode == 'instruction': notes.append('No 3D view for this step.')
        elif mode == 'reference': notes.append('The wrist camera mount is shown on its own, not placed on the arm. The camera, cable and screws are not modelled.')
        else: notes.append(DRAWN)
        if mode == 'bench' or (mode == 'preview' and focus and all(n in hw_meta for n in focus)):
            notes.append('Parts are shown where they will sit in the robot, without the printed body around them.')
        if i == GS.ARM_NOTE: notes.append('Stop the SO-101 build at the wrist roll horn. Fit the NormaCore ElRobot hand. The displayed pose is not a horn alignment.')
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
            if key=='**Shoulder:**':
                sub.update(focus='chassis',az=145,el=62,hide_context=True,
                           detail_box=[[-22,-15,75],[22,24,103]],at=0.)
            if key=='**Tower anchor:**':
                sub.update(focus='hw_tower_screw',el=5,hide_context=True)
            if key=='**Clip guides:**':
                sub.update(focus='camera_house',az=15,el=-54,hide_context=True,at=0.,
                           detail_box=[[-47.5,-70.3,87.],[47.5,-33.95,117.]])
            if key=='**Pi USB-C:**':
                sub.update(focus='hw_pi_power',az=32,el=32,hide_context=True)
            if key=='**UPS anchor:**':
                sub.update(focus='hw_ups_anchor',el=17,hide_context=True,
                           detail_box=[[-9,12,55],[9,31,78]],at=3.1)
            if key=='**Stiffening walls:**':
                sub.update(focus='chassis',el=55,hide_context=True,
                           detail_box=[[-54,0,20],[54,75,53]])
            if key=='**Socket access:**':
                sub.update(focus='hw_wheel_nuts',az=65,el=54,hide_context=True,
                           detail_box=[[38,6,20],[55,62,48.25]],at=3.15)
            if key=='**Bench screws:**':
                sub.update(focus='hw_ups_fix',el=-55,hide_context=True)
            if key=='**Rear posts:**':
                sub.update(focus='hw_guard_screws',az=0,el=72,hide_context=True)
            if key=='**Wire guards:**':
                sub.update(focus='ups_adapter',el=37,hide_context=True)
            if key=='**Rear clips:**':
                sub.update(focus='body_shell',el=-66,hide_context=True,
                           detail_box=[[43,72,17.85],[64,82,23]],at=1.65)
            if key=='**Side clips:**':
                sub.update(focus='body_shell',el=-70,hide_context=True,
                           detail_box=[[69,-61,18.35],[80,-42,23]],at=1.65)
            if i==14 and key in ('**Panel holes:**','**Rear controls:**'):
                sub.update(focus='body_shell',el=3,hide_context=True,
                           detail_box=[[-22,83.6,30],[22,86,54]],at=1.65)
            if mode == 'final': sub['hide_context'] = True
            substeps.append(sub)
        steps.append(dict(id=sid, stage=0 if i <= 3 else 1 if i <= 7 else 2, title=title,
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
                          scene=dict(nodes=nodes, mode=mode, preview=not animated, dur=duration,
                                     cam=dict(az=35 if i in GS.REAR_VIEW else 235, el=-28 if i in (8,9) else 22, zoom=.9, frame='hi'), notes=notes)))
    bambu_info, bambu_hashes = bambu_profiles(write)
    records = [print_record(p, prints, bambu_info['parts'][p['id']]) for p in inventory]
    for p in records: p['used_in'] = [s['id'] for s in steps if p['id'] in s['printed'] and s['stage'] > 0]
    inputs = dict(catalogue['inputs_sha256'])
    inputs.update(study_inputs)
    inputs.update(hardware['inputs_sha256'])
    inputs.update(bambu_hashes)
    inputs[rel(HARDWARE)] = sha(HARDWARE)
    inputs[hardware['glb']] = hardware['glb_sha256']
    inputs.update(GD.source_hashes())
    # No fit samples are published until their fixtures match this chassis.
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
    doc = dict(schema_version=3, generated=dict(by='tools/guide_export.py', sources=inputs,
                assembly=dict(file=study.OUT+'/assembly.glb', sha256=inputs[study.OUT+'/assembly.glb']),
                hardware=dict(file=study.OUT+'/hardware.glb',sha256=inputs[study.OUT+'/hardware.glb']),
                revision='slim-idler-wrist',arm_pose=assembly['pose']),
               parts=meta, prints=records, steps=steps, bom=bom, documents=documents,
               articles=articles, power_items=[item_ids[key] for key in GS.POWER_ITEMS],
               bambu=dict(printer=bambu_info['printer'], readme=bambu_info['readme'], index=bambu_info['index'],
                          filaments=bambu_info['filaments'], processes=bambu_info['processes']),
               stages=[dict(n=n, name=name, steps=[s['id'] for s in steps if s['stage'] == n]) for n, name in enumerate(['Print', 'Unpowered preparation', 'Mechanical assembly'])],
               printer=dict(name='Bambu A1 mini', limit=[170, 170, 175], bed=180,
                            totals=dict(custom_definitions=sum(p['kind'] == 'custom' for p in inventory), so101_definitions=sum(p['kind'] != 'custom' for p in inventory))),
               printing=dict(fits=[], so101_note='Four official PLA+ arm STLs. The seven ElRobot parts use PLA. The wrist camera holder is a separate PETG print.'),
               tools='Short arm of a 2 mm hex key for Gemini, slim driver for Pi posts, calipers, pilot gauges, M2 tap and 1.6 mm drill, multimeter and protected power-test equipment.',
               carries=[f'{len(records)-1} printed parts are placed in the model. The wrist camera mount is shown on its own.',
                        f'{len(hw_meta)} purchased parts and leads are drawn for orientation, not fit checks. Gold marks the wheel locknuts.'],
               unmodelled_hardware=catalogue['unmodelled_hardware'], open_items=[dict(id='HOLD', severity='hold', html=HOLD, action_html='See the UPS isolation hold and mechanical review.')],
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
