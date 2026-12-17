"""Optional bench gauges, not installed robot parts. Run from hardware/.

Use the released exact STEP geometry in its own print orientation. No
purchased models, welding, STL-to-solid conversion or robot re-export.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET

import build123d as b
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT/'tools'))
from cad_common import box, cyl, xf, union, rrect_prism

OUT = HERE/'parts'
MANIFEST = ROOT/'cad/generated/step-manifest.json'
PARTS = {p['id']:p for p in json.loads(MANIFEST.read_text())['parts']}
CLIPS = ('pcb_clip_rear_left', 'pcb_clip_rear_right', 'pcb_clip_front_left', 'pcb_clip_front_right')
# Ordered as on the plate, seen from above with the front of the bed below.
NOSE = ('gemini_seat','nose_panel','nose_slot','nose_floor')
LAYOUT = dict(board_frame=(45,110), **dict(zip(CLIPS,((111,145),(111,122),(111,99),(111,76)))),
              screw_card=(33,57), slide_key=(56,57), slide_lock=(74,55),
              caster_pilots=(29,26), gemini_seat=(56,30),
              nose_panel=(155,111),nose_slot=(113,54),nose_floor=(92,51),
              wheel_foot=(69,23), wheel_floor=(88,23),
              shell_hook=(111,35), floor_catch=(135,35), wrist_saddle=(156,35))
INPUTS = set()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@lru_cache(None)
def released(name):
    entry=PARTS[name]
    path=ROOT/entry['file']
    if sha(path) != entry['sha256']:
        raise ValueError(f'{name}: released STEP does not match the manifest')
    INPUTS.add(name)
    return b.import_step(path)


def pose(name):
    return np.array(PARTS[name]['bed_from_source'])


@lru_cache(None)
def robot(name):
    return xf(released(name),np.linalg.inv(pose(name)))


def bounds(shape):
    bb=shape.bounding_box()
    return np.array([list(bb.min),list(bb.max)])


def centred(shape,x=90,y=90):
    lo,hi=bounds(shape)
    return shape.translate((x-(lo[0]+hi[0])/2,y-(lo[1]+hi[1])/2,-lo[2]))


def frame():
    # Retain all four full-thickness deck notches, pin seats and foot
    # windows. Bridge away from component lands and the moving springs.
    deck=robot('electronics_deck')
    rails=[]
    # Repeat the unobstructed right-hand stations. This avoids slicing
    # through the cable opening and keyway beside the left pair.
    for x in (-51,7):
        for lo,hi in ((-79,-58),(-38.5,-17)):
            pad=deck & box(3.2,10.8,lo,hi,63,72)
            rails.append(pad.translate((x-7,0,0)))
        rails.append(box(x-1.4,x+1.4,-59,-38,64,66))
    rails.extend(box(-52,8,y,y+2.6,64,66) for y in (-58.75,-40.3))
    return union(rails)


def screw_card():
    # The three diameters sort spares. One open-ended 6 mm comparison
    # slot under the M3 hole has 0.4 mm end allowance, not thread gauges.
    s=rrect_prism(0,22,0,14,1.5,0,1.6)
    for x,diam in ((4,2.3),(11,2.8),(18,3.4)):
        s-=cyl(diam/2,4,at=(x,10,-1))
    s-=box(16.2,19.8,-1,6.4,-1,3)
    return s


def pilots():
    # Extract the original flange pilot circle and retain the full 4.8 mm
    # thickness. Two satellites let the same spool be tried at +/-0.10 mm.
    s=robot('chassis') & cyl(10.8,4.8,at=(0,-62,27))
    for sign,diam in ((-1,2.7),(1,2.9)):
        x=14*sign
        s+=box(min(x,sign*9),max(x,sign*9),-66,-58,27,31.8)
        s+=cyl(4,4.8,at=(x,-62,27))
        s-=cyl(diam/2,6,at=(x,-62,26.5))
    return s


def coupons():
    deck=robot('electronics_deck')
    base=robot('chassis')
    # Cut at the plate face, not across a spring root. The key includes
    # its round bearing pad and a small tab for holding it during sliding.
    key=base & box(61,72,-42,-31,31,39)
    key+=box(64,69,-47,-38,31,33)
    raw={'board_frame':('electronics_deck',frame()),
         'slide_key':('chassis',key),
         'slide_lock':('electronics_deck',deck & box(51.5,65,-52.8,-27.7,63,67.1)),
         # Standalone coupon only: present the flange side upward.
         'caster_pilots':('chassis',pilots().rotate(b.Axis.X,180)),
         # Forward right foot: keep the entire inboard nut entry and
         # load-bearing land. Pair with the corresponding 3 mm floor.
         'wheel_foot':('wheel_mount_right',robot('wheel_mount_right') & box(41,53,21,31,23,31.5)),
         'wheel_floor':('chassis',base & box(40,52,21,31,20,23)),
         # No camera frame is needed to check the hook against the stock
         # follower. Retain both pilot axes and the whole hooked return.
         'wrist_saddle':('wrist_camera_mount',robot('wrist_camera_mount') & box(-5,12,-11.3,9,4.5,22)),
         # Right screw wing only, with both bearing faces intact. Preserve
         # the bore angle and cut a flat foot parallel to the print bed.
         'gemini_seat':('chassis',base & box(19,29,36,52,63,77)),
         'nose_panel':('body_front_panel',robot('body_front_panel') & box(31,53,40,85,15,94)),
         'nose_floor':('chassis',base & box(34,46,42,66,20,23)),
         'floor_catch':('chassis',base & box(67.7,81.1,-66,-39,20,23))}
    oriented={name:xf(s,pose(src)) for name,(src,s) in raw.items()}
    # Preserve the actual roof-down inclination and give the hook a flat
    # base by trimming in bed space. Clip bodies are not modified at all.
    oriented['shell_hook']=released('body_shell') & box(9,18,52,66,97,108)
    oriented['nose_slot']=released('body_shell') & box(47,59,158,174,0,26)
    oriented['screw_card']=screw_card()
    oriented.update({k:released(k) for k in CLIPS})
    return {k:centred(oriented[k]) for k in LAYOUT}


def preflight(parts):
    from print_check import check
    from print_check.checks import Context
    for name,s in parts.items():
        if not s.is_valid or len(s.solids())!=1:
            raise ValueError(f'{name}: invalid or disconnected source')
        findings=check(s,Context(bed=(180,180,180),up=(0,0,1),material='petg'))
        print(name,round(s.volume,2),'mm3',*[str(f) for f in findings],flush=True)
        if any(f.severity=='fail' for f in findings):
            raise ValueError(f'{name}: preflight failed')


def check_step(name):
    args=['print-check','check',str((OUT/f'{name}.step').relative_to(HERE)),
          '--printer','bambu_a1_mini','--material','petg','--up','0','0','1','--format','json']
    p=subprocess.run(args,capture_output=True,text=True,cwd=HERE,timeout=240)
    if p.returncode not in (0,1):
        raise RuntimeError((name,p.returncode,p.stderr,p.stdout))
    report=json.loads(p.stdout)
    print(name,'exit',p.returncode,flush=True)
    return dict(id=name,command=args,returncode=p.returncode,report=report,stderr=p.stderr,
                sha256=sha(OUT/f'{name}.step'))


def mesh(shape):
    vertices,faces=shape.tessellate(.012,.08)
    m=trimesh.Trimesh([tuple(v) for v in vertices],faces,process=True)
    if not m.is_volume or not np.isclose(m.volume,shape.volume,rtol=.002):
        raise ValueError('Mesh must be closed and match the STEP volume')
    return m


def plate_3mf(path,objects):
    # Standard unprofiled 3MF: local mm, individual named objects and
    # explicit build transforms. No machine settings, supports or G-code.
    model=ET.Element('model',unit='millimeter',xmlns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02')
    resources=ET.SubElement(model,'resources');build=ET.SubElement(model,'build')
    for i,(name,m) in enumerate(objects.items(),1):
        obj=ET.SubElement(resources,'object',id=str(i),type='model',name=name)
        geo=ET.SubElement(obj,'mesh');vs=ET.SubElement(geo,'vertices');fs=ET.SubElement(geo,'triangles')
        x,y=LAYOUT[name]
        for a,c,d in m.vertices:
            ET.SubElement(vs,'vertex',x=f'{a-x:.6f}',y=f'{c-y:.6f}',z=f'{d:.6f}')
        for a,c,d in m.faces:
            ET.SubElement(fs,'triangle',v1=str(a),v2=str(c),v3=str(d))
        ET.SubElement(build,'item',objectid=str(i),transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))


def main():
    if not shutil.which('print-check'):
        raise RuntimeError('Add print-check to PATH; see hardware/.pi/skills/print-check/SKILL.md')
    parts=coupons()
    preflight(parts)
    OUT.mkdir(exist_ok=True)
    objects={}
    for name,shape in parts.items():
        path=OUT/f'{name}.step'
        if name in CLIPS:
            shutil.copyfile(ROOT/PARTS[name]['file'],path)
        else:
            shape.label=name
            b.export_step(shape,path)
        readback=b.import_step(path)
        if not readback.is_valid or len(readback.solids())!=1 or not np.isclose(readback.volume,shape.volume,rtol=1e-6):
            raise ValueError('STEP round trip: '+name)
        m=mesh(centred(readback,*LAYOUT[name]))
        if abs(m.bounds[0,2])>.001 or m.bounds[0,:2].min()<5 or m.bounds[1,:2].max()>175:
            raise ValueError('Bed placement: '+name)
        for key,other in objects.items():
            gaps=np.maximum(m.bounds[0]-other.bounds[1],other.bounds[0]-m.bounds[1])
            if max(gaps[:2])<3:
                raise ValueError('Plate spacing: '+name+' / '+key)
        objects[name]=m
    with ThreadPoolExecutor(3) as pool:
        checks=list(pool.map(check_step,parts))
    (HERE/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
    if any(r['returncode'] for r in checks):
        raise ValueError('STEP print-check findings; see checks.json')
    plate_3mf(HERE/'TidyBot-fit.3mf',objects)
    for stem,names in [('TidyBot-fit',list(objects)),('PCB-only',['board_frame',*CLIPS]),
                       ('Nose-only',NOSE),
                       ('Gemini-only',['gemini_seat']),
                       ('Retest', [*NOSE,'slide_key','slide_lock','shell_hook','floor_catch']),
                       ('Servo-spares',['screw_card','caster_pilots','gemini_seat']),
                       ('Mounts-only',['wheel_foot','wheel_floor','wrist_saddle']),
                       ('Hardware-only',[k for k in objects if k not in (*CLIPS,'board_frame')])]:
        trimesh.util.concatenate([objects[k] for k in names]).export(HERE/(stem+'.stl'))
    files=[*OUT.glob('*.step'),*HERE.glob('*.stl'),HERE/'TidyBot-fit.3mf',HERE/'checks.json']
    result=dict(units='mm',printer='bambu_a1_mini',material='petg',status='Prototype fit gauges only',
                inputs={PARTS[k]['file']:PARTS[k]['sha256'] for k in sorted(INPUTS)},
                script_sha256=sha(Path(__file__)),parts={k:dict(centre=LAYOUT[k],volume_mm3=round(s.volume,3)) for k,s in parts.items()},
                outputs={str(f.relative_to(HERE)):sha(f) for f in sorted(files)})
    (HERE/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Solid volume cm3:',sum(s.volume for s in parts.values())/1000)


if __name__=='__main__':
    main()
