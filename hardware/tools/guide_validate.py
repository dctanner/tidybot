#!/usr/bin/env python3
"""Guide integrity checks, not mechanical/print qualification. Never rebuild CAD."""
import json
import re
import sys
import numpy as np
import guide_data as GD
import guide_steps as GS
import guide_export as GE
import guide_study as study
from textcad_catalog import read_catalogue, verify_hashes


def check(doc):
    errors = []
    def need(condition, message):
        if not condition: errors.append(message)
    catalogue = read_catalogue()
    parts = {p['id']: p for p in study.inventory(catalogue)}
    ids = {p['id'] for p in doc['prints']}
    need(len(doc['prints']) == len(parts) and ids == set(parts), 'selected prints must equal catalogue without duplicates')
    receipt=json.loads((GE.ROOT/study.RECEIPT).read_text())
    hardware={k:v for k,v in receipt['parts'].items() if v['kind']=='purchased'}
    need(doc['parts']==receipt['parts'],'wrong study placement or display metadata')
    screen=json.loads((GE.ROOT/study.STUDY/'cad/generated/mechanical-review.json').read_text())
    need(screen['manifest_sha256']==GD.sha(study.MANIFEST) and not screen['failures'] and
         not screen['physical_release'],'stale, failed or incorrectly released study')
    camera=json.loads((GE.ROOT/study.STUDY/'cad/generated/orbbec-fit.json').read_text())
    need(camera['manifest_sha256']==GD.sha(study.MANIFEST) and
         camera['validator_sha256']==GD.sha(study.STUDY+'/tools/validate_orbbec.py') and
         camera['model']=='Orbbec Gemini 335 V2.0' and camera['solid_count']==12 and
         camera['checks'] and all(c['ok'] for c in camera['checks']) and
         not camera['failures'] and not camera['physical_release'],'stale or failed Gemini 335 V2 fit report')
    for layer,names in [('assembly',ids),('hardware',set(hardware))]:
        scene=GE.trimesh.load(GE.ROOT/doc['generated'][layer]['file'],force='scene',process=False)
        need(set(scene.graph.nodes_geometry)==names,layer+': wrong model leaves')
        for key in names:
            transform,geom=scene.graph[key]
            mesh=scene.geometry[geom].copy().apply_transform(np.linalg.inv(GE.VIEW_FROM_ROBOT)@transform)
            need(np.allclose(mesh.bounds,doc['parts'][key]['bb'],atol=.001),key+': incorrect bounds')
    need(set(doc['parts']) == set(parts) | set(hardware), 'geometry leaves must be the catalogue parts plus the hardware layer')
    for name, part in doc['parts'].items():
        if name in hardware:
            need(part['kind'] == 'purchased' and part['placement_status'] == 'display' and bool(part['approx']),
                 'purchased part must say how it is drawn: ' + name)
            continue
        need(name in parts and part.get('placement_status') == parts[name]['placement_status'],
             'placement qualification must match catalogue: ' + name)
        need(part.get('reference_only') == (name == GS.OPTIONAL), 'reference isolation must be explicit: ' + name)
    need(len(doc['steps']) == len(GS.STEPS), 'step count')
    need([s['id'] for s in doc['steps']] == [f'G-{i:02d}' for i in range(1, len(GS.STEPS)+1)], 'step identifiers')
    used, previewed = set(), set()
    for step in doc['steps']:
        scene = step['scene']; names = set(scene['nodes']); mode = scene['mode']
        need(names <= set(parts) | set(hardware), step['id'] + ': unknown part')
        need(set(step['printed']) <= names, step['id'] + ': listed part absent')
        need(bool(names) == (mode != 'instruction'), step['id'] + ': instructional/geometry distinction')
        need(GS.OPTIONAL not in names or mode == 'reference', 'optional mount must never appear installed')
        if mode == 'reference': need(names == {GS.OPTIONAL}, 'reference view must be isolated')
        if step['stage'] == 0: previewed |= names
        used |= names
        need(step['source_text'] == GD.section(step['source']['file'], step['source']['heading']), step['id'] + ': stale instruction text')
        need(step['do'] == GD.blocks(step['source_text']), step['id'] + ': dropped source instructions')
        need(bool(step['do']) and bool(scene['notes']), step['id'] + ': no instructions/limitations')
        for sub in step['substeps']:
            need(bool(sub['html']) and bool(sub['nodes']) and set(sub['nodes']) <= set(parts) | set(hardware),
                 step['id'] + ': sub-step without text or with unknown parts: ' + sub['title'])
            need(sub['html'] in ''.join(step['do']) or sub['title'] in step['source_text'], step['id'] + ': sub-step not from the source: ' + sub['title'])
        shown = {n for n, e in scene['nodes'].items() if e['s'] in ('new', 'focus')}
        carded = {b['id'] for b in step['purchased_cards']}
        for row in doc['bom']['purchased']:
            if set(row['nodes']) & shown:
                need(row['id'] in carded, f"{step['id']}: {row['item']} is drawn but has no card")
        for name, entry in scene['nodes'].items():
            if 'k' in entry:
                need(entry['k'][-1][1] == [0, 0, 0], 'animation must finish at the assembled position')
    need(ids <= used and previewed == ids, 'each selected print has a print preview and review step')
    need(set(hardware) <= used, 'every purchased part drawn is used by a step')
    need(set(doc['steps'][-1]['scene']['nodes']) == (ids - {GS.OPTIONAL}) | set(hardware), 'final model excludes unplaced optional mount')
    for p in doc['prints']:
        source = parts[p['id']]
        need(dict(file=p['file'], sha256=p['sha256']) == source['selected'], 'selected download differs: ' + p['id'])
        need(p['print_check'] == source['print_check'] and bool(p['status']), 'findings/provenance lost: ' + p['id'])
        need(np.all(np.array(p['extents']) <= [170.001, 170.001, 175.001]), 'as-supplied print bounds exceed project envelope: ' + p['id'])
        bambu = p.get('bambu') or {}
        need('pla' in bambu and (source['material'] != 'PETG' or 'petg' in bambu), 'missing Bambu Studio profile: ' + p['id'])
        for mat in ('petg', 'pla'):
            if mat in bambu:
                for kind in ('process', 'filament'):
                    item = bambu[mat][kind]
                    need(doc['generated']['sources'].get(item['file']) == item['sha256'], 'unbound Bambu profile: ' + item['file'])
    text = GD.section(GS.PRINTING, 'Print inventory')
    need(set(re.findall(r'^\| `([^`]+)` \|', text, re.M)) == ids, 'PRINTING inventory differs')
    expected = GD.study_bom()
    need(doc['bom']['totals'] == expected['totals'], 'country estimates differ from BOM')
    articles = doc['articles']
    need({a['file'] for a in articles} == set(doc['documents']) - {'BOM.md'},
         'every guide document must be readable in the app; the BOM is the Buy view')
    need({s['source']['file'] for s in doc['steps']} <= {a['file'] for a in articles},
         'assembly source missing from the document reader')
    power_ids = doc['power_items']
    need(len(set(power_ids)) == len(GS.POWER_ITEMS) and
         set(power_ids) <= {r['id'] for r in doc['bom']['purchased']},
         'harness purchases must reference distinct Buy rows')
    need(doc['bom']['hardware'] == expected['hardware'], 'hardware text/quantities differ from BOM')
    need(len(doc['bom']['purchased']) == len(expected['purchased']), 'purchased count differs from BOM')
    for row, source in zip(doc['bom']['purchased'], expected['purchased']):
        need(all(row.get(k) == v for k, v in source.items()), 'purchased content differs from BOM')
        need(bool(row['steps']) and bool(row['nodes']) != bool(row['not_installed']), 'purchased item is either drawn or says it is not')
        need(set(row['nodes']) <= set(hardware), 'purchased item points at unknown geometry')
    need(not doc['release_approved'], 'cannot imply release approval')
    return errors


def validate():
    path = GE.OUTDIR/'guide.json'
    doc = json.loads(path.read_text())
    verify_hashes(doc['generated']['sources'])
    errors = check(doc)
    if doc != GE.build(write=False): errors.append('guide.json differs from deterministic fresh generation')
    if errors: raise ValueError('\n'.join(errors))
    print(f"PASS: guide inputs, {len(doc['prints'])} downloads/previews, {len(doc['steps'])} steps, BOM, reference isolation and deterministic generation")
    print('This checks the guide against its sources. It is not a check of the design.')
    return doc


if __name__ == '__main__':
    try: validate()
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
