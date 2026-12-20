"""Assemble the study exports into a STEP review model, never a plate.
Uses authored display envelopes for bought hardware, not vendor STEP files.
"""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'tools'))
from validate_service import load
from service_params import *
from cad_wheels import wheel_mount
from cad_custom import caster_envelopes
from panel_envelopes import visual
from textcad_catalog import STOCK
import json


def write(dest):
    parts=load()
    objects=[]
    def put(label,shape,c='e9e6df'):
        shape.label=label;shape.color=b.Color(*[int(c[k:k+2],16)/255 for k in (0,2,4)])
        objects.append(shape)
    for k in ('chassis','body_shell','front_hatch','camera_bridge','pack_slide'):
        put(k,parts[k],'303940' if k in ('camera_bridge','pack_slide') else 'e9e6df')
    for i,pos in enumerate(SADDLES):
        x,y,z=pos;put('stack_saddle_'+str(i+1),parts['stack_saddle'].translate(pos),'334153')
        for j,(a,h,l) in enumerate(((x,33.6,11),(x-7,55.6,20.4))):
            put('Standoff_'+str(i+1)+'_'+str(j+1),cyl(2.3,l,at=(a,y,h),seg=6),'dbaf55')
    for s,side in ((-1,'left'),(1,'right')):
        pin=parts['hinge_pin'];put('Printed_pivot_'+side,pin if s>0 else pin.mirror(b.Plane.YZ),'eba657')
        put('wheel_mount_'+side,wheel_mount(side),'364553')
        put('DDSM210_'+side,cyl(37.25,20,'x',(s*67.5-10,34,35.25)),'222830')
        put('Camera_M3_'+side,cyl(1.5,6,'y',(s*22.5,-52.5,CAM_Z)),'dbaf55')
    put('Front_caster_only',next(iter(caster_envelopes().values())),'687984')
    put('Flat_pack_envelope',box(*PACK),'2d5688');put('Gemini_335',cam_shape(),'1e313b')
    for name,(s,c) in visual().items():put(name,s.translate((-82,2,-2)),'202a35')
    for name,x0,x1,y0,y1,z,h,c in [('Servo_HAT',-32.5,32.5,24,81,32,1.6,'195887'),('DDSM_HAT',-39.5,45.5,25,82,54,1.6,'137c76'),('Pi_5',-39.5,45.5,25,81,76,1.276,'217753')]:
        pcb=rrect_prism(x0,x1,y0,y1,2.8,z,z+h)
        for x,y,_ in SADDLES:pcb-=cyl(1.5,4,at=(x if name=='Servo_HAT' else x-7,y,z-1))
        put(name+'_outline',pcb,c)
    put('Pi_cooler',box(-32.5,20.5,36,68,77.3,90),'859398')
    put('Shoulder_servo_envelope',xf(box(-16.64,15.16,-8.4,16.4,104,149),TILT),'2a3949')
    manifest=json.loads((HW/'cad/generated/step-manifest.json').read_text())
    pose=ref.U.fk(dict(shoulder_lift=.08-PITCH,elbow_flex=.45,wrist_flex=.46,wrist_roll=0,gripper=.35),base=ARM_BASE)
    for name,(link,stem) in STOCK.items():
        origin=next(o for o,f in ref.U.links[link] if Path(f).stem==stem)
        entry=next(p for p in manifest['parts'] if p['id']==name)
        put(name,xf(b.import_step(HW/entry['file']),pose[link]@origin@np.linalg.inv(entry['bed_from_source'])))
    model=b.Compound(children=objects,label='Front service study - not a print plate')
    b.export_step(model,dest)
    fresh=b.import_step(dest)
    if not fresh.is_valid or len(fresh.children)!=len(objects):raise ValueError('Incomplete review export')
    print('STEP display model:',len(fresh.children),'objects')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('destination',type=Path);write(parser.parse_args().destination)
