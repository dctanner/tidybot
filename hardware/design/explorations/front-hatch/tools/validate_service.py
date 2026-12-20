"""Screen the exported front-service study against robot parts and vendor inputs.
This does not commission the arm or prove a printable, load-bearing assembly.
"""
from pathlib import Path
import sys,json,itertools,math
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'tools'))
import build123d as b
import numpy as np
from release_step import bounds,sha,placement_ok
from cad_wheels import wheel_mount,rotation_reservation
from cad_shoulder import placed_vendor
from validate_ddsm_hat import components,item
from validate_step import overlap,tessellate
from service_params import *
from cad_enclosure import leaf

OUT=ROOT/'cad/generated'


def load(source=False):
    if source:
        import cad_enclosure as e, cad_core as c
        return dict(body_shell=e.shell(),front_hatch=e.hatch(),hinge_pin=e.hinge_pin(),
                    chassis=c.chassis(),camera_bridge=c.camera_bridge(),pack_slide=c.pack_slide(),stack_saddle=c.stack_saddle())
    m=json.loads((OUT/'step-manifest.json').read_text());parts={}
    for row in m['parts']:
        f=ROOT/row['file']
        if sha(f)!=row['sha256']:raise ValueError(str(f)+' stale')
        x=b.import_step(f)
        if not x.is_valid or len(x.solids())!=1 or not placement_ok(x):raise ValueError(row['id'])
        parts[row['id']]=xf(x,np.linalg.inv(row['bed_from_source']))
    return parts


def fixed(parts):
    v=parts.copy();pin=v.pop('hinge_pin');saddle=v.pop('stack_saddle')
    for n,point in enumerate(SADDLES):v['offset_'+str(n)]=saddle.translate(point)
    for side in ('left','right'):
        v[side+'_pin']=pin if side=='right' else pin.mirror(b.Plane.YZ)
        v[side+'_mount']=wheel_mount(side)
        v[side+'_tyre']=rotation_reservation(side)
    pose=ref.U.fk({},base=ARM_BASE)
    v['lift']=placed_vendor('STS3215_03a','sts3215_03a_v1','shoulder_link',pose)
    v['Gemini']=cam_shape();v['pack']=box(*PACK)
    v['rocker']=box(SWITCH[0]-11.5,SWITCH[0]+11.5,TAIL-42,TAIL-2.5,SWITCH[1]-11.5,SWITCH[1]+11.5)
    return v


def verify(source=False):
    parts=load(source);v=fixed(parts);checks=[]
    def record(label,passed,**data):
        row=dict(check=label,ok=bool(passed),**data);checks.append(row)
        if not passed:print('FAIL',row,flush=True)
    def clear(label,a,b_):
        volume=overlap(a,b_);record(label,volume<1e-5,overlap_mm3=round(volume,6))
    def apart(i,j):
        return np.any(np.minimum(i.bb[1],j.bb[1])-np.maximum(i.bb[0],j.bb[0])<=1e-6)
    def pairs(a,bs):
        for b_ in bs:
            if not apart(a,b_):clear(a.name+' / '+b_.name,a.shape,b_.shape)
    shown=[item(k,s) for k,s in v.items()]
    for i,a in enumerate(shown):pairs(a,shown[i+1:])
    case=v['body_shell'];hatch=v['front_hatch'];base=v['chassis']
    print('static assembly complete',flush=True)
    # Check the two highest faces in roof coordinates. The same transform
    # locates the actual motor, inside lands, bore axes and URDF arm root.
    xform=np.linalg.inv(move(z=MID)@PITCH_ROT)
    cap=base & box(-25,25,-20,26,89,122)
    level=bounds(xf(cap,xform))[1,2]
    record('upper rim flush with roof plane',abs(level)<.001,offset_mm=round(float(level),6))
    for side in (-1,1):
        probe=box(side*7.75-1,side*7.75+1,47,49,20.2,22.8)
        record('solid floor at removed #955 bore '+str(side),abs(overlap(probe,base)-probe.volume)<1e-5)
    for q in np.linspace(-.5,.8,7):
        pose=ref.U.fk({'shoulder_lift':q},base=ARM_BASE)
        arm=placed_vendor('Upper_arm_SO101','upper_arm_so101_v1','upper_arm_link',pose)
        for k in ['body_shell','chassis','camera_bridge','Gemini']:
            gap=arm.distance_to(v[k]);record(f'arm {q:.3f} / {k}',gap>1.,gap_mm=round(gap,4))
    # Vertical installation over the inclined servo, no upper arm fitted.
    for d in range(0,42,2):clear(f'roof installation +{d} / servo',case.translate((0,0,d)),v['lift'])
    # Hold each clip down for the first 6 degrees. Bound with its entire
    # relaxed and depressed sections, not a claim about elastic return.
    moving=hatch.cut(leaf(-1),leaf(1))
    for angle in sorted(set(range(0,100,3))|{1,2,4,5,7,8}):
        door=swing(hatch,angle)
        for key in ('body_shell','Gemini','camera_bridge','pack_slide','pack','left_pin','right_pin'):
            clear(f'hatch {angle} / {key}',door,v[key])
        if 0<angle<=6:
            clear(f'hatch rigid face {angle} / chassis',swing(moving,angle),base)
            for sign in (-1,1):
                tab=leaf(sign).rotate(b.Axis((0,-81.3,19.2),(1,0,0)), -8.5)
                clear(f'clip rotated down {angle} / floor {sign}',swing(tab,angle),base)
        else:clear(f'hatch {angle} / chassis',door,base)
    record('negative: latched teeth resist pull',overlap(swing(hatch,2),base)>1.)
    opened=swing(hatch,OPEN)
    path=box(-50,50,-190,-25,35.,56.)
    for shape in ['body_shell','chassis','camera_bridge','Gemini','pack_slide']:
        clear('straight pack withdrawal / '+shape,path,v[shape])
    clear('straight pack withdrawal / raised hatch',path,opened)
    record('negative: closed hatch traps pack',overlap(path,hatch)>1.)
    print('arm, hinge, battery complete',flush=True)
    # Broad-phase boxes are cached; only intersect exact overlapping candidates.
    boards={}
    for name in ('servo_hat','ddsm_hat','pi5'):
        board=components(name,mount_pose(name));boards[name]=board
        # First prove the full board bounding box is in free space. Refine
        # only the obstacles which enter that box, including the standoffs.
        bb=np.stack([i.bb for i in board]);lo=bb[:,0,:].min(axis=0);hi=bb[:,1,:].max(axis=0)
        region=item(name+' envelope',box(*np.stack([lo,hi],axis=1).flatten()))
        near=[]
        for obstacle in shown:
            if apart(region,obstacle): continue
            if overlap(region.shape,obstacle.shape)<1e-7:
                record(region.name+' clear of '+obstacle.name,True)
            else:near.append(obstacle)
        for i in board:pairs(i,near)
        print(name,'complete',flush=True)
    for m,n in itertools.combinations(boards,2):
        for i in boards[m]:pairs(i,boards[n])
    for y in (40,59):
        boot=box(46.,57.,y-7,y+7,78.,92.)
        for key in ('body_shell','right_tyre','right_mount'):
            clear(f'side-exit plug allowance Y{y} / '+key,boot,v[key])
    if not source:
        for n,part in parts.items():
            mesh,attempts=tessellate(part);record(n+' closed tessellation',mesh.is_watertight)
    failures=[c for c in checks if not c['ok']]
    print('checks',len(checks),'failures',len(failures),flush=True)
    if not source:
        result=dict(physical_release=False,manifest_sha256=sha(OUT/'step-manifest.json'),
            pitch_deg=math.degrees(PITCH),lift_axis_mm=LIFT.tolist(),samples_deg=[0,OPEN],
            limitations=['Nominal solids and selected envelopes. No complete harness, cooling, material or payload rating.',
                'Opening uses an idealised 8.5 degree leaf rotation, not an elastic model. Upper arm must be parked clear.',
                'Arm checks sample only the upper link; not a robot motion plan. Check floor reach and rear stability separately.',
                'Wheel cable dress, power inlet fit, fastener purchase, insulation, camera optics and USB boot choice remain open.'],
            failures=failures,checks=checks)
        (OUT/'mechanical-review.json').write_text(json.dumps(result,indent=2)+'\n')
    return int(bool(failures))


if __name__=='__main__':sys.exit(verify('--source' in sys.argv))
