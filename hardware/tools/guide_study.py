"""Compose the UPS-cowl branch guide without changing the simulator's selected exports.

Only the seven changed prints come from the study. Keep the selected file
identities of the other prints, not the dimensions of a different revision.
CAD approval is explicitly not implied by these display derivatives.
"""
import json
import os
import sys
from pathlib import Path
import numpy as np
import trimesh as tr
from textcad_catalog import ROOT, VIEW_FROM_ROBOT, STOCK, OPTIONAL, sha, verify_hashes

STUDY = 'design/explorations/ups-cowl'
OUT = 'guide/data/ups-cowl'
MANIFEST = STUDY+'/cad/generated/step-manifest.json'
RECEIPT = OUT+'/receipt.json'
CHANGED = ('chassis','camera_base','camera_house','ups_adapter','body_shell',
           'wheel_mount_left','wheel_mount_right')
REPLACE = set(CHANGED) | {'gemini_holder','body_front_panel'}


def inventory(catalogue):
    """Bind every new selection and all 13 rules to the same bed STEP."""
    def read(name):
        return json.loads((ROOT/name).read_text())
    m = read(MANIFEST)
    verify_hashes(m['generator_sources_sha256'])
    rows = {p['id']:p for p in m['parts']}
    if set(rows)!=set(CHANGED) or len(m['parts'])!=len(CHANGED):
        raise ValueError('Unexpected UPS-cowl inventory')
    parts = []
    for name in CHANGED:
        row = rows[name]
        path = STUDY+'/'+row['file']
        check = f'{STUDY}/cad/generated/print-check/{name}.json'
        report = read(check)
        result = report['report']['results'][0]
        if (row['file']!=f'cad/step/{name}.step' or row['sha256']!=sha(ROOT/path)
                or report['step_sha256']!=row['sha256'] or len(result['rules_run'])!=13):
            raise ValueError('Stale study STEP or print check: '+name)
        parts.append(dict(id=name, qty=row['qty'], kind='custom', material='PETG', color='chalk',
            selected=dict(file=path, sha256=row['sha256']), provenance=MANIFEST,
            bed_from_source=row['bed_from_source'], volume_mm3=row['volume_mm3'],
            placement_status='nominal_design', release_approved=False,
            print_check=dict(file=check,sha256=sha(ROOT/check),status=result['status'],
                             exit=report['returncode'],scope='13 rules on the individual bed-oriented STEP')))
    return parts+[p for p in catalogue['parts'] if p['id'] not in REPLACE]


def publish(file,data):
    dest=ROOT/file
    dest.parent.mkdir(exist_ok=True,parents=True)
    tmp=dest.with_suffix(dest.suffix+'.tmp')
    tmp.write_bytes(data)
    os.replace(tmp,dest)


def profiles(write):
    """Project settings for the branch inventory, including the tested shell override."""
    index=json.loads((ROOT/'cad/bambu/profiles.json').read_text())
    rows=index['parts']
    structural=rows.pop('gemini_holder')
    del rows['body_front_panel']
    for name in ('camera_house','camera_base','ups_adapter'):
        rows[name]=structural
    shell=json.loads((ROOT/rows['body_shell']['petg']).read_text())
    shell.update(wall_generator='classic',enable_support='0')
    shell['name']=shell['print_settings_id']='TidyBot Roof Down PETG @BBL A1M'
    rows['body_shell']['petg']=OUT+'/roof_down_petg.json'
    carrier=json.loads((ROOT/structural['petg']).read_text())
    carrier.update(wall_generator='classic',enable_support='0')
    carrier['name']=carrier['print_settings_id']='TidyBot Flat UPS PETG @BBL A1M'
    rows['ups_adapter']=dict(structural,petg=OUT+'/ups_flat_petg.json')
    for path,obj in [(rows['body_shell']['petg'],shell),(rows['ups_adapter']['petg'],carrier),
                     (OUT+'/profiles.json',index)]:
        data=(json.dumps(obj,indent=2)+'\n').encode()
        if write:publish(path,data)
        elif (ROOT/path).read_bytes()!=data:raise ValueError('Stale profile: '+path)
    return index


def generate(parts, assembly_file, original, hardware, hw_meta):
    """Bake the nominal robot pose once, keeping individual selectable GLB leaves."""
    import build123d as b
    from validate_step import tessellate
    from guide_hardware import paint, BRASS, DARK, METAL
    import datums
    sys.path.append(str(ROOT/STUDY/'tools'))
    sys.path.append(str(ROOT/STUDY))
    import service_params as P
    import review
    import guide_steps as GS

    assembly=tr.load(ROOT/assembly_file,force='scene',process=False)
    stock_hw=tr.load(ROOT/hardware['glb'],force='scene',process=False)
    scenes={'assembly':tr.Scene(),'hardware':tr.Scene()}
    meta, outputs = {}, {}
    inv=np.linalg.inv(VIEW_FROM_ROBOT)
    arm_shift=P.move(*(P.LIFT-datums.LIFT))

    def original_mesh(src,name,correction=np.eye(4)):
        world,geometry=src.graph[name]
        return src.geometry[geometry].copy().apply_transform(inv@correction@world)

    def add(layer,name,mesh,info):
        if name in meta:raise ValueError('Duplicate guide node: '+name)
        meta[name]=dict(info,bb=mesh.bounds.round(5).tolist(),c=mesh.bounds.mean(axis=0).round(5).tolist(),
                        view_correction=np.eye(4).tolist())
        mesh.apply_transform(VIEW_FROM_ROBOT)
        scenes[layer].add_geometry(mesh,node_name=name,geom_name=name)

    for p in parts:
        name=p['id']
        if name in CHANGED:
            solid=b.import_step(ROOT/p['selected']['file'])
            mesh,_=tessellate(solid)
            if not solid.is_valid or len(solid.solids())!=1 or not mesh.is_watertight:
                raise ValueError('Invalid study preview: '+name)
            file=f'{OUT}/{name}.stl'
            publish(file,mesh.export(file_type='stl'))
            outputs[file]=dict(frame='bed',source=p['selected']['sha256'],sha256=sha(ROOT/file))
            mesh.apply_transform(np.linalg.inv(p['bed_from_source']))
            info=dict(label=name,kind='printed',material=p['material'],color=p['color'],
                      reference_only=False,placement_status=p['placement_status'],explode=GS.explode(name),
                      provenance=MANIFEST,approx='')
        else:
            info=original[name]
            mesh=original_mesh(assembly,name,np.array(info['view_correction']))
            if name in STOCK:mesh.apply_transform(arm_shift)
        add('assembly',name,mesh,info)

    from cad_tier import stack_fasteners,cable_gauges
    fast=stack_fasteners()
    ports=cable_gauges()
    local_leads={'lead_usb_hat':('servo Type_C1','DDSM ESP32 Type_C2'),
                 'lead_ddsm':('DDSM P3 TTL','DDSM P4 TTL'),'lead_servo_arm':('servo H2 arm',)}
    for name,record in hardware['parts'].items():
        group=record['group']
        if group in ('battery','bay','camera','controls') or name in ('lead_pack','lead_pack_pos','hw_tower_screw','hw_caster_antitip','hw_xt60_ddsm','hw_xt60_hat','hw_bolts_wheel'):
            continue
        mesh=original_mesh(stock_hw,name)
        info=hw_meta[name].copy()
        if name in local_leads:
            mesh=paint([(s,DARK) for key in local_leads[name] for s in ports[key]])
            info['approx']='Compact side-exit allowance only. Verify the actual leads in the 15 mm upper tier.'
        elif name=='hw_brass_upper':
            mesh=paint([(s,BRASS) for k,s in fast.items() if k.startswith('brass_upper_')])
            info['label']='Upper posts · 15 mm male–female'
        elif group in ('pi','leads'):
            upper=name in ('hw_ddsm_hat','hw_stack_screw','hw_washer')
            mesh.apply_transform(P.STACK_POSE@P.move(z=-P.DROP if upper else 0.))
            if name=='hw_pi5':
                mesh=tr.util.concatenate((mesh,paint([(review.power_socket(),'#bbc4c7')])))
                info['label']='Pi 5 · USB-C facing inwards'
                info['approx']='Power socket marked on the inward edge. Board detail illustrative.'
            if name=='hw_brass_lower':info['label']='Lower posts · 20 mm female–female'
            if name=='hw_ddsm_hat':info['approx']='Inverted upper board, 15 mm posts. Verify the tight J1/TVS1 gap and lead exits.'
        elif group=='casters':mesh.apply_translation(P.CASTER_SHIFT)
        elif group=='arm':mesh.apply_transform(P.TILT if name=='hw_arm_servo_shoulder' else arm_shift)
        elif group!='wheels':raise ValueError('Unmapped hardware: '+name)
        add('hardware',name,mesh,info)

    def purchased(name,label,key,pieces,offset=(0,0,40),note='Illustrative envelope only. Check actual hardware before fitting.'):
        add('hardware',name,paint(pieces),dict(label=label,kind='purchased',material='',color='',
            reference_only=False,placement_status='display',explode=list(offset),provenance='tools/guide_study.py',approx=note,bom=key))

    from cad_socket import joints
    feet=list(joints().values())
    purchased('hw_bolts_wheel','Four M3 × 12 wheel bolts from below','F-M3x12',
              [(bolt,METAL) for bolt,nut in feet],(0,0,-22))
    purchased('hw_wheel_nuts','Exposed M3 locknuts · 5.5 mm socket','F-M3-LOCK',
              [(nut,BRASS) for bolt,nut in feet],(0,0,36))
    purchased('hw_pi_power','Pi USB-C · elbow clearance gauge','Raspberry Pi 5',
              [(part,'#db772d') for part in ports['Pi USB-C power']],(0,7,0),
              'Space for a compact side-exit plug, not a supplied cable or an approved power path.')
    from cad_controls import visual
    for port,key in [('button','UPS latching push-button'),('barrel','UPS DC5521 barrel jack')]:
        purchased('hw_'+port,key,key,[(s,'#'+review.C[c]) for _,c,s in visual(port)],(0,45,0),
                  'Supplied with UPS Module 3S. Indicative body only; verify nut access and lead routing.')
    purchased('hw_tower_screw','Horizontal Gemini anchor · K30 × 8','F-K30',
              [(review.anchor_display(),BRASS)],(0,-36,0))
    purchased('hw_ups_anchor','Horizontal UPS anchor · K30 × 8','F-K30',
              [(review.ups_anchor_display(),BRASS)],(0,74,0))
    purchased('hw_guard_screws','Two slim rear post screws · K30 × 8','F-K30',
              [(review.guard_screw(x,y),BRASS) for x,y in P.REAR_POINTS],(0,0,48))
    for side,sign in [('left',-1),('right',1)]:
        tube,plug=review.wheel_lead_visual(side)
        purchased('hw_lead_'+side,'Wheel lead and plug · '+side,'Waveshare DDSM210',
                  [(tube,'#dd8745'),(plug,'#dd8745')],(45*sign,0,0),
                  'Rearward cable pose only. Confirm actual bend, connector access and continued harness route.')
    purchased('hw_camera_screws','Gemini · recessed M3 × 6','F-M3x6',
              [(P.camera_button(x),BRASS) for x in P.CAM_SCREWS],(0,22,0))
    camera=[(part,'#'+color) for _,color,part in review.camera_visuals()]
    purchased('hw_gemini','Gemini 335 V2.0 · level','Orbbec Gemini',camera,(0,0,35),
              'Illustrative envelope. Mount and trim checked separately with the Orbbec V2.0 STEP.')
    purchased('hw_gemini_usb','Recessed USB-C elbow','Right-angle USB-C',[(P.elbow(),'#dd8745')],(-26,0,0),
              'Plug gauge and first drop only; check actual connector, bend and slack.')
    # Use the same authored UPS envelopes as the study, never purchased CAD.
    review.parts.clear()
    review.module()
    for name,label,key,groups in [
        ('hw_ups','UPS Module 3S and upper columns','Waveshare UPS Module',('ups','upper')),
        ('hw_cells','Three inert cell envelopes','18650 dummy',('cells',)),
        ('hw_guard','Upper guard allowance','Waveshare UPS Module',('guard',)),
        ('hw_ups_shield','Solid lower acrylic panel','Waveshare UPS Module',('shield',)),
        ('hw_ups_frame1','Lower spacer frame 1','Waveshare UPS Module',('frame1',)),
        ('hw_ups_frame2','Lower spacer frame 2','Waveshare UPS Module',('frame2',)),
        ('hw_ups_fix','Four included M2.5 countersunk screws','F-UPS-M25',('fix',))]:
        pieces=[(tr.Trimesh(v,f,process=False),'#'+review.C.get(c,c)) for g,_,c,v,f in review.parts if g in groups]
        offset={'shield':10,'frame1':22,'frame2':34,'fix':-22,'ups':46,'cells':65,'guard':78}
        purchased(name,label,key,pieces,(0,0,offset[groups[0]]),
                  'Kit allowance only. Measure panel thickness, screw length and engagement. No live cells or power.')
    for layer,scene in scenes.items():
        path=f'{OUT}/{layer}.glb'
        publish(path,scene.export(file_type='glb'))
        outputs[path]=dict(frame='robot',sha256=sha(ROOT/path))
    receipt=dict(parts=meta,outputs=outputs,manifest_sha256=sha(ROOT/MANIFEST),
                 inputs={p:sha(ROOT/p) for p in (assembly_file,hardware['glb'],STUDY+'/review.py',
                         'tools/guide_study.py','tools/guide_steps.py','tools/validate_step.py')})
    publish(RECEIPT,(json.dumps(receipt,sort_keys=True,indent=1)+'\n').encode())


def assets(parts,assembly_file,original,hardware,hw_meta,write):
    if write:generate(parts,assembly_file,original,hardware,hw_meta)
    receipt=json.loads((ROOT/RECEIPT).read_text())
    verify_hashes(receipt['inputs'])
    if receipt['manifest_sha256']!=sha(ROOT/MANIFEST):raise ValueError('Stale study manifest')
    sources={p:sha(ROOT/p) for p in (RECEIPT,MANIFEST)}
    sources.update(receipt['inputs'])
    sources.update(json.loads((ROOT/MANIFEST).read_text())['generator_sources_sha256'])
    for p in parts:
        if p['id'] in CHANGED:
            sources[p['selected']['file']]=p['selected']['sha256']
            sources[p['print_check']['file']]=p['print_check']['sha256']
            if receipt['outputs'][OUT+'/'+p['id']+'.stl']['source']!=p['selected']['sha256']:
                raise ValueError('Stale preview: '+p['id'])
    sources.update({k:v['sha256'] for k,v in receipt['outputs'].items()})
    verify_hashes(sources)
    return receipt['parts'],sources
