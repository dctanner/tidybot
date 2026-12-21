"""Authored review envelopes and the study STEP solids. No vendor part exports."""
import argparse, json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'tools'))
from validate_ups import load, stack_fasteners
from service_params import *
from cad_pi5 import PI_SEAT,SERVO_TOP,DDSM_FACE,PI_X0,PI_STACK_Y,PI_HOLES
from cad_wheels import wheel_mount,dressed_lead
from cad_fixings import self_tapper,button
from cad_custom import caster_envelopes
from panel_envelopes import visual
from textcad_catalog import STOCK


def export(dest):
    children=[]
    def add(name,shape,color):
        shape.label=name
        shape.color=b.Color(*[int(color[i:i+2],16)/255 for i in (0,2,4)])
        children.append(shape)
    white='eeeae2';metal='b1b8be';dark='28333c';gold='cb9b55'
    for n,s in load().items():add(n,s,'137b7e' if n in ('ups_adapter','camera_base') else white)
    for j,(x,y) in enumerate(REAR_POINTS):
        add('K30 service screw '+str(j+1),self_tapper(x,y,PLATE_TOP,up=False),gold)
    for j,(x,y) in enumerate(CAM_POSTS):
        add('Internal K30 housing screw '+str(j+1),self_tapper(x,y,FOOT_Z+FOOT_H,up=False),gold)
    for n,s in stack_fasteners().items():add(n,s,gold if 'brass' in n else metal)
    for s,side in [(-1,'left'),(1,'right')]:
        add('wheel_mount_'+side,wheel_mount(side),dark)
        add('Motor wheel '+side,cyl(37.25,20,'x',(s*67.5-10,34,35.25)),'1a2331')
        add('Wheel cable '+side,dressed_lead(side).solids()[0],'df8629')
        add('Wheel connector '+side,box(*((30.84,35.36) if s>0 else (-35.36,-30.84)),29.1,38.9,52.71,59.61),'df8629')
    add('Front caster',next(iter(caster_envelopes().values())).translate(CASTER_SHIFT),metal)
    for n,(s,c) in visual().items():add(n,s.translate((SWITCH[0]-49,TAIL-84,SWITCH[1]-106)),dark)
    for name,w,y0,y1,z,h,c in [('Pi_5',85,-78,-22,PI_SEAT,1.276,'257a59'),('Servo_HAT',65,-78,-21,SERVO_TOP-1.6,1.6,'235c85'),('DDSM_HAT',85,-79,-22,DDSM_FACE,1.6,'225575')]:
        pcb=rrect_prism(PI_X0,PI_X0+w,y0+PI_STACK_Y,y1+PI_STACK_Y,2.6,z,z+h)
        for x,y in PI_HOLES:pcb-=cyl(1.45,4,at=(x,y,z-1))
        add(name+' outline',pcb.translate((0,STACK_SHIFT,0)),c)
    add('P2 allowance',box(-47.556,3.744,-76.253,-69.653,81.076,86.176).translate((0,STACK_SHIFT,0)),dark)
    add('Gemini 335',camera(),'162733')
    add('Right angle USB allowance',elbow(),dark)
    for x in CAM_SCREWS:
        add('Gemini fixing '+str(x),cyl(1.5,6,'y',(x,BACK-3,CAM_Z))+cyl(2.8,1.7,'y',(x,BACK+3,CAM_Z)),gold)
    add('UPS board only',ups_plate(UPS_Z,UPS_Z+1.6),dark)
    add('18650 holder base',box(-38.9,38.9,UPS_Y-30,UPS_Y+30,UPS_Z+1.6,UPS_Z+3.6),dark)
    for s in (-1,1):add('Cell stop '+str(s),box(s*37.6-1.25,s*37.6+1.25,UPS_Y-30,UPS_Y+30,UPS_Z+3.6,UPS_Z+23.1),dark)
    for j in (-1,0,1):add('18650 envelope '+str(j),cyl(9.25,65,'x',(-32.5,UPS_Y+19.65*j,UPS_Z+13.25)),'678290')
    for i,(x,y) in enumerate(UPS_HOLES):
        add('Upper guard post '+str(i),cyl(2.72,25,at=(x,y,UPS_Z+1.6),seg=6)-cyl(1.5,7,at=(x,y,UPS_Z+1)),dark)
        add('Bench fixing allowance '+str(i),button(x,y,SEAT_Z,14),metal)
    add('Upper cover allowance',ups_plate(LID_Z,LID_Z+ACRYLIC),'4a6776')
    add('Shoulder servo allowance',xf(box(-16.64,15.16,-8.4,16.4,104,149),TILT),dark)
    manifest=json.loads((HW/'cad/generated/step-manifest.json').read_text())
    pose=ref.U.fk(dict(shoulder_lift=.08-PITCH,elbow_flex=.45,wrist_flex=.46,wrist_roll=0,gripper=.35),base=ARM_BASE)
    for name,(link,stem) in STOCK.items():
        origin=next(o for o,f in ref.U.links[link] if Path(f).stem==stem)
        entry=next(p for p in manifest['parts'] if p['id']==name)
        add(name,xf(b.import_step(HW/entry['file']),pose[link]@origin@np.linalg.inv(entry['bed_from_source'])),white)
    model=b.Compound(children=children,label='TidyBot UPS cowl study - review only')
    b.export_step(model,dest)
    fresh=b.import_step(dest)
    if not fresh.is_valid or len(fresh.children)!=len(children):raise RuntimeError('STEP assembly round-trip failed')
    print(len(fresh.children),'objects in review STEP')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);export(p.parse_args().output)
