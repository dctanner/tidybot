"""Nominal clearance study. This is not physical, power or insulation qualification."""
from pathlib import Path
import sys,json,math,itertools
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'tools'))
from service_params import *
from cad_pi5 import stack_transforms, PI_HOLES, DDSM_FACE
from cad_hat_mount import hardware
from cad_wheels import wheel_mount,rotation_reservation,purchased_wheel,dressed_lead
from cad_shoulder import placed_vendor
from cad_ddsm_hat import lead_allocations
from cad_wheel_braces import wheel_braces
from cad_frame import backstop
from cad_fixings import self_tapper,button
from params import TAP_D,TAP_L,TAP_PILOT_R
from validate_ddsm_hat import components,item
from validate_step import overlap,tessellate
from release_step import bounds,sha,placement_ok

OUT=ROOT/'cad/generated'


def load(source=False):
    if source:
        from cad_cowl import shell
        from cad_frame import chassis,ups_adapter
        return dict(chassis=chassis(),body_shell=shell(),ups_adapter=ups_adapter())
    m=json.loads((OUT/'step-manifest.json').read_text());shapes={}
    for n,h in m['generator_sources_sha256'].items():
        if sha(HW/n)!=h: raise RuntimeError('Stale CAD source '+n)
    for row in m['parts']:
        f=ROOT/row['file']
        if sha(f)!=row['sha256']:raise ValueError(str(f)+' stale')
        part=b.import_step(f)
        if not part.is_valid or len(part.solids())!=1 or not placement_ok(part):raise ValueError(row['id'])
        shapes[row['id']]=xf(part,np.linalg.inv(row['bed_from_source']))
    return shapes


def load_module(path):
    if sha(path)!=UPS_SHA:raise ValueError('Unexpected Waveshare STEP. Check module revision.')
    return xf(b.import_step(path),UPS_POSE)


def stack_fasteners():
    # Keep the original upper screw bearing plane with 1.2 mm insulating
    # spacer washers in place of the holder feet, above the 0.2 mm shims.
    pieces=hardware();del pieces['tower_screw']
    for i,(x,y) in enumerate(PI_HOLES):
        pieces[f'upper collar {i}']=cyl(2.5,1.2,at=(x,y,DDSM_FACE+1.8))-cyl(1.45,2.,at=(x,y,DDSM_FACE+1.5))
    return pieces


def check(path,source=False):
    parts=load(source);base=parts['chassis'];case=parts['body_shell'];cam=camera();module=load_module(path)
    checks=[]
    def record(label,passed,**data):
        row=dict(check=label,ok=bool(passed),**data);checks.append(row)
        if not passed:print('FAIL',row,flush=True)
    def clear(label,a,c):
        v=overlap(a,c);record(label,v<1e-5,overlap_mm3=round(v,6))
    def gap(label,a,c,minimum=.01):
        d=a.distance_to(c);record(label,d>=minimum,gap_mm=round(d,4))
    def apart(a,c):return np.any(np.minimum(a.bb[1],c.bb[1])-np.maximum(a.bb[0],c.bb[0])<=1e-6)
    def pairs(a,group):
        for c in group:
            if not apart(a,c):clear(a.name+' / '+c.name,a.shape,c.shape)
    def screen(group,others):
        bb=np.stack([i.bb for i in group]);lo=bb[:,0,:].min(axis=0);hi=bb[:,1,:].max(axis=0)
        proxy=item(group[0].name.split('/')[0]+' envelope',box(*np.stack([lo,hi],axis=1).flatten()))
        near=[]
        for obstacle in others:
            if apart(proxy,obstacle):continue
            if overlap(proxy.shape,obstacle.shape)<1e-7:record(proxy.name+' clear of '+obstacle.name,True)
            else:near.append(obstacle)
        for i in group:pairs(i,near)
    servo=placed_vendor('STS3215_03a','sts3215_03a_v1','shoulder_link',ref.U.fk({},base=ARM_BASE))
    x,z=SWITCH
    static={**parts,'UPS':module,'upper guard':ups_plate(LID_Z,LID_Z+ACRYLIC),'Gemini':cam,'lift servo':servo,
        'S1 reserve':box(x-11.5,x+11.5,TAIL-42.,TAIL-WALL-.1,z-11.5,z+11.5),
        'camera elbow':box(45,56,-73,-57,87,111)}
    for side in ['left','right']:
        static[side+' tread sweep']=rotation_reservation(side)
        static[side+' mount']=wheel_mount(side)
        static[side+' hub with lead']=purchased_wheel(side,'stationary')
    # Intentional overlaps within each bought wheel assembly and its own sweep
    # aren't joint checks. Every wheel is screened against the printed frame.
    objects=[item(k,v) for k,v in static.items()]
    for i,a in enumerate(objects):
        others=[v for v in objects[i+1:] if not (a.name.split()[0] in ('left','right') and v.name.split()[0]==a.name.split()[0])]
        pairs(a,others)
    print('static complete',flush=True)
    plate=parts['ups_adapter']
    bench=[]
    reserve=box(-46.5,46.5,UPS_Y-30,UPS_Y+30,UPS_Z-6.5,UPS_Z)
    for i,(x,y) in enumerate(UPS_HOLES):
        reserve-=cyl(4.6,8,at=(x,y,UPS_Z-7))
        land=cyl(3.2,.12,at=(x,y,UPS_Z-.12))-cyl(1.72,.3,at=(x,y,UPS_Z-.2))
        record(f'full adapter land {i}',abs(land.volume-overlap(land,plate))<1e-5)
        clear(f'adapter bore {i}',cyl(1.65,11,at=(x,y,SEAT_Z-.5)),plate)
        bolt=button(x,y,SEAT_Z,14.)
        bench.append(bolt)
        for n in ['chassis','ups_adapter','UPS','body_shell','left hub with lead','right hub with lead']:
            clear(f'bench bolt {i} / {n}',bolt,static[n])
        clear(f'Waveshare hole gauge {i}',cyl(1.5,2.6,at=(x,y,UPS_Z-.5)),module)
        record(f'negative: offset UPS hole {i}',overlap(cyl(1.5,2.6,at=(x+.25,y,UPS_Z-.5)),module)>.01)
    for n in ('chassis','ups_adapter'):
        clear('underside 6.5 mm keepout / '+n,reserve,static[n])
    gap('UPS rear skin clearance',module,case,.3)
    gap('guard clearance',static['upper guard'],case,.3)
    for side in ['left','right']:
        mount=static[side+' mount'];lead=dressed_lead(side)
        gap(side+' connector to chassis guide',lead,base,.65)
        gap(side+' connector to adapter',lead,plate,1.5)
        gap(side+' connector to UPS PCB',lead,module,6.5)
        clear(side+' keepout / lead',reserve,lead)
        record(side+' bracket rests against yoke',mount.distance_to(base)<1e-5)
        sign=1 if side=='right' else -1
        for y in (24.5,43.):
            patch=box(40.95,41.,y-2.8,y+2.8,35.,47.5)
            if sign<0:patch=patch.mirror(b.Plane.YZ)
            record(f'{side} full stop contact y={y}',abs(overlap(patch,base)-patch.volume)<1e-5 and abs(overlap(patch.translate((sign*.05,0,0)),mount)-patch.volume)<1e-5)
        # Check the original dressed elbow during axial engagement too.
        for shift in (0,1,2,3,4,5,6,8,10,14,18,24):
            clear(f'{side} lead insertion {shift}',lead.translate((shift*sign,0,0)),base)
    # Three-point support: front keyed tongue pair, two screws from above.
    for x,y in REAR_POINTS:
        tap=self_tapper(x,y,PLATE_TOP,up=False)
        clear(f'flush countersink X{x}',tap,plate)
        record(f'head cannot sink 0.1 mm X{x}',overlap(tap.translate((0,0,-.1)),plate)>.5)
        entry=TAP_L-PLATE_T
        expected=math.pi*((TAP_D/2)**2-TAP_PILOT_R**2)*entry
        actual=overlap(tap,base)
        record(f'pilot interference only X{x}',abs(actual-expected)<1e-4 and PILOT_DEPTH-entry>=1.,
               entry_mm=entry,nominal_tip_margin_mm=PILOT_DEPTH-entry,overlap_mm3=round(actual,5))
        driver=cyl(4.,100.,at=(x,y,PLATE_TOP))
        for n in ('UPS','upper guard','chassis','left tread sweep','right tread sweep','lift servo'):
            clear(f'top driver X{x} / {n}',driver,static[n])
        for u,v in UPS_HOLES:
            clear(f'driver X{x} / top pillar {u},{v}',driver,cyl(3.,30.,at=(u,v,UPS_Z)))
    record('negative: tower prevents vertical removal',overlap(plate.translate((0,0,1)),base)>5.)
    record('negative: tongue stops over-insertion',overlap(plate.translate((0,-1,0)),base)>1.)
    # Bound the board, guard, cells and pillars by their envelope. Keep
    # actual lower fasteners and frame for the governing lower clearances.
    moving=b.Compound(children=[plate,*bench,box(-46.5,46.5,UPS_Y-30,UPS_Y+30,UPS_Z,LID_Z+ACRYLIC+1.5)])
    fixed=['chassis','left mount','right mount','left tread sweep','right tread sweep','left hub with lead','right hub with lead','lift servo']
    for dy,dz in [(q,0) for q in np.linspace(0,SLIDE,10)]+[(SLIDE,q) for q in [1,3,5,7,10,13,17,22,30,40,55,70]]:
        placed=item(f'withdraw Y{dy:.0f} lift Z{dz}',moving.translate((0,dy,dz)))
        pairs(placed,[ob for ob in objects if ob.name in fixed])
    print('UPS and wheels complete',flush=True)
    # Shell off for carrier removal. Fit the low rocker after shell descent.
    for z in range(0,112,4):
        lifted=case.translate((0,0,z))
        if z<=48:clear(f'lift case +{z} / servo',lifted,servo)
        clear(f'lift case +{z} / tower',lifted,base & box(-26,26,-17,24,65,125))
    for x in CAM_SCREWS:
        clear(f'camera bore {x}',cyl(1.65,6,'y',(x,BACK-1.,CAM_Z)),case)
        disk=cyl(2.85,3,'y',(x,BACK,CAM_Z))-cyl(1.71,5,'y',(x,BACK-1,CAM_Z))
        record(f'camera 3 mm full grip {x}',abs(overlap(disk,case)-disk.volume)<1e-5)
        clear(f'screw feed {x}',cyl(2.85,9.,'y',(x,BACK+3.,CAM_Z)),case)
        clear(f'hex return {x}',cyl(1.4,34.,at=(x,BACK+13,CAM_Z-33)),case)
    for q in np.linspace(-.5,.8,7):
        arm=placed_vendor('Upper_arm_SO101','upper_arm_so101_v1','upper_arm_link',ref.U.fk({'shoulder_lift':q},base=ARM_BASE))
        for key in ['body_shell','chassis','Gemini','upper guard']:gap(f'arm {q:.3f} / {key}',arm,static[key],1.)
    print('arm and shell complete',flush=True)
    fast=[item(k,v) for k,v in stack_fasteners().items()]
    for v in fast:pairs(v,objects)
    for name,pose in stack_transforms().items():
        board=components(name,pose);screen(board,objects+fast)
        print(name,'complete',flush=True)
    plugs=[item('main cable '+k+str(i),q) for k,v in lead_allocations().items() for i,q in enumerate(v)]
    screen(plugs,objects+fast)
    if not source:
        for n,obj in parts.items():
            mesh,_=tessellate(obj);record(n+' closed tessellation',mesh.is_watertight)
    failed=[c for c in checks if not c['ok']]
    print(len(checks),'checks',len(failed),'failures')
    if not source:
        result=dict(physical_release=False,manifest_sha256=sha(OUT/'step-manifest.json'),module_step_sha256=sha(path),
            motor_axis_mm=LIFT.tolist(),roof_pitch_deg=math.degrees(PITCH),
            backstops_cm3=2*backstop().volume/1000,adapter_cm3=plate.volume/1000,main_braces_cm3=sum(s.volume for s in wheel_braces())/1000,
            limitations=['No proof of insulation, torque, cable flex, current capacity or cooling. Manufacturer requires acrylic insulating board.',
              'Official module STEP omits underside component detail and plate hardware. 6.5 mm underside allowance is a design target, not a measurement of the actual components.',
              'Upper arm samples are not a motion plan. No self-collision or optical or full harness qualification.'],
            failures=failed,checks=checks)
        (OUT/'mechanical-review.json').write_text(json.dumps(result,indent=2)+'\n')
    return int(bool(failed))

if __name__=='__main__':sys.exit(check(Path(sys.argv[1]),'--source' in sys.argv))
