"""Nominal clearance study. This is not physical, power or insulation qualification."""
from pathlib import Path
import sys,json,math,itertools
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'tools'))
from service_params import *
from cad_pi5 import stack_transforms, PI_HOLES, DDSM_FACE
from cad_hat_mount import hardware,BEARING,HAT_SEAT
from cad_wheels import wheel_mount,rotation_reservation,purchased_wheel,dressed_lead
from cad_shoulder import placed_vendor
from cad_ddsm_hat import lead_allocations
from cad_wheel_braces import wheel_braces
from cad_frame import backstop
from cad_custom import caster_envelopes
from cad_fixings import self_tapper,button
from params import TAP_D,TAP_L,TAP_PILOT_R
from validate_ddsm_hat import components,item
from validate_step import overlap,tessellate
from release_step import bounds,sha,placement_ok

OUT=ROOT/'cad/generated'


def load(source=False):
    if source:
        from cad_cowl import shell,camera_house
        from cad_frame import chassis,ups_adapter,camera_base
        return dict(chassis=chassis(),body_shell=shell(),camera_house=camera_house(),
                    camera_base=camera_base(),ups_adapter=ups_adapter())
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
    # The original holder lands sit directly on the four insulating shims.
    pieces=hardware();del pieces['tower_screw']
    return {name:shape.translate((0,STACK_SHIFT,0)) for name,shape in pieces.items()}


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
        'camera elbow':elbow(),
        'caster':next(iter(caster_envelopes().values())).translate(CASTER_SHIFT)}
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
    # First secure the adapted original frame to the stack with the four
    # existing M2.5 screws. No substitute collars or tower screw.
    house=parts['camera_house'];carrier=parts['camera_base']
    for i,(x,y) in enumerate(PI_HOLES):
        y+=STACK_SHIFT
        land=cyl(2.4,HAT_SEAT-BEARING,at=(x,y,BEARING))-cyl(1.46,2.,at=(x,y,BEARING-.2))
        record(f'original PCB bearing land {i}',abs(land.volume-overlap(land,carrier))<1e-5)
        clear(f'open PCB access {i}',cyl(2.4,55.,at=(x,y,HAT_SEAT)),carrier)
    gap('roof / PCB frame',case,carrier,1.)
    gap('roof / installed camera house',case,house,.5)
    for x,y in CAM_POSTS:
        head=FOOT_Z+FOOT_H
        tap=self_tapper(x,y,head,up=False)
        clear(f'internal countersink {x}',tap,house)
        gap(f'internal screw below Gemini {x}',tap,cam,.5)
        clear(f'roof / seated screw {x}',case,tap)
        record(f'internal countersink stops head {x}',overlap(tap.translate((0,0,-.1)),house)>.5)
        expected=math.pi*((TAP_D/2)**2-TAP_PILOT_R**2)*(TAP_L-FOOT_H)
        record(f'camera base pilot only {x}',abs(overlap(tap,carrier)-expected)<1e-4)
        seat=cyl(3.9,.1,at=(x,y,FOOT_Z-.1))-cyl(1.75,.2,at=(x,y,FOOT_Z-.15))
        record(f'camera foot bears on PCB frame {x}',abs(seat.volume-overlap(carrier,seat))<1e-5
               and abs(seat.volume-overlap(house,seat.translate((0,0,.1))))<1e-5)
        # Empty sleeve, before sliding the camera in. Bound a 14 mm wide
        # right-angle head, short bit and straight return out the front.
        driver=cyl(3.,8.,at=(x,y,head))+cyl(7.,9.,at=(x,y,head+7.9))
        driver+=box(x-5,x+5,-110,y,head+8.,head+16.)
        for angle in (-8.,0.,8.):
            clear(f'ratchet {x} / {angle}',driver.rotate(b.Axis((x,y,0),(0,0,1)),angle),house)
        clear(f'screw feed from front {x}',box(x-2.8,x+2.8,-90,y+2.8,head+1,head+10),house)
    for h in (0.,.25,1.,3.,6.,9.,12.,15.,18.,24.,30.,40.,50.,65.):
        # Optional housing service with the shell still in place.
        for k in ('Gemini','camera_house'):
            raised=static[k].translate((0,0,h))
            clear(f'lift {k} +{h} / shell',raised,case)
            clear(f'lift {k} +{h} / chassis',raised,base)
            clear(f'lift {k} +{h} / PCB frame',raised,carrier)
    # Shell service with both fasteners, camera and housing left installed.
    # Exclude the deflecting side snaps from the rigid nose check.
    nose=base & box(-70,70,-78,-40,19,110)
    tower=base & box(-26,26,-17,24,65,125)
    fixed_screws=b.Compound(children=[self_tapper(x,y,FOOT_Z+FOOT_H,up=False) for x,y in CAM_POSTS])
    for z in range(0,112,4):
        lifted=case.translate((0,0,z))
        if z<=40:
            gap(f'lift case +{z} / fixed housing',lifted,house,.5)
            clear(f'lift case +{z} / camera screws',lifted,fixed_screws)
            clear(f'lift case +{z} / fixed Gemini',lifted,cam)
            for depth in (PORT_DEPTH-.15,PORT_DEPTH,PORT_DEPTH+.15):
                clear(f'lift case +{z} / elbow {depth}',lifted,elbow(depth))
        clear(f'lift case +{z} / nose',lifted,nose)
        if z<=48:clear(f'lift case +{z} / servo',lifted,servo)
        clear(f'lift case +{z} / tower',lifted,tower)
    # Thread the plug edge-on through the rear with the camera out, then
    # connect it in the recessed -X end and press only the jacket down.
    for depth in (PORT_DEPTH-.15,PORT_DEPTH,PORT_DEPTH+.15):
        plug=elbow(depth)
        clear(f'USB elbow and drop / {depth} mm socket',plug,case)
        clear(f'USB elbow through sleeve / {depth}',plug,house)
        gap(f'USB elbow running clearance / {depth} mm socket',plug,house,.1)
    clear('edge-on rear boot feed',facade(CORD_X,CAM_Z,5.6,16.,2.6,-76.,-30.),house)
    record('negative: wide boot hits rear opening',
           overlap(facade(CORD_X,CAM_Z,8.,16.,2.6,-76.,-30.),house)>1.)
    clear('jacket-only path at compressed width',box(CORD_X-2.1,CORD_X+2.1,PORT_Y,BACK+6.,85.,100.),house)
    record('jacket detent at throat',overlap(cyl(CORD_R,16,at=(CORD_X,BACK,85.)),house)>.1)
    for x in CAM_SCREWS:
        clear(f'camera bore {x}',cyl(1.65,6,'y',(x,BACK-1.,CAM_Z)),house)
        disk=cyl(2.85,3,'y',(x,BACK,CAM_Z))-cyl(1.71,5,'y',(x,BACK-1,CAM_Z))
        record(f'camera 3 mm full grip {x}',abs(overlap(disk,house)-disk.volume)<1e-5)
        clear(f'screw feed on bench {x}',cyl(2.85,9.,'y',(x,BACK+3.,CAM_Z)),house)
        head=cyl(2.85,1.8,'y',(x,BACK+3.,CAM_Z))
        for delta in (0,5,8,10,12,15,20):
            clear(f'camera M3 head {x} / roof lifted {delta}',head,case.translate((0,0,delta)))
        # Access from behind after seating the housing, before the shell.
        key=cyl(1.4,34.,at=(x,BACK+13,CAM_Z-1))+cyl(1.4,10.,'y',(x,BACK+4.8,CAM_Z))
        for n in ('camera_house','camera_base','chassis','lift servo'):
            clear(f'hex key {x} / {n}',key,static[n])
    for q in np.linspace(-.5,.8,7):
        arm=placed_vendor('Upper_arm_SO101','upper_arm_so101_v1','upper_arm_link',ref.U.fk({'shoulder_lift':q},base=ARM_BASE))
        for key in ['body_shell','chassis','Gemini','camera_house','upper guard']:gap(f'arm {q:.3f} / {key}',arm,static[key],1.)
    print('arm and shell complete',flush=True)
    fast=[item(k,v) for k,v in stack_fasteners().items()]
    for v in fast:pairs(v,objects)
    for name,pose in stack_transforms().items():
        board=components(name,move(y=STACK_SHIFT)@pose);screen(board,objects+fast)
        # Entire swept YZ range of a vertical shell drop over the boards.
        bb=np.stack([i.bb for i in board]);lo=bb[:,0,:].min(axis=0);hi=bb[:,1,:].max(axis=0)
        lo[2]=HEM-1
        envelope=box(*np.stack([lo,hi],axis=1).flatten())
        if overlap(case,envelope)<1e-6:
            record(f'continuous shell drop / {name}',True)
        else:
            for i in board:
                lo=i.bb[0].copy();lo[2]=HEM-1
                clear(f'continuous shell drop / {i.name}',box(*np.stack([lo,i.bb[1]],axis=1).flatten()),case)
        print(name,'complete',flush=True)
    plugs=[item('front cable '+k+str(i),q.translate((0,STACK_SHIFT,0))) for k,v in lead_allocations().items() for i,q in enumerate(v)]
    screen(plugs,objects+fast)
    if not source:
        for n,obj in parts.items():
            mesh,_=tessellate(obj);record(n+' closed tessellation',mesh.is_watertight)
    failed=[c for c in checks if not c['ok']]
    print(len(checks),'checks',len(failed),'failures')
    if not source:
        result=dict(physical_release=False,manifest_sha256=sha(OUT/'step-manifest.json'),module_step_sha256=sha(path),
            motor_axis_mm=LIFT.tolist(),roof_pitch_deg=math.degrees(PITCH),
            camera_face_mm=[0,CAM_FACE,CAM_Z],wall_mm=COWL_WALL,radial_play_mm=CAM_PLAY,
            backstops_cm3=2*backstop().volume/1000,adapter_cm3=plate.volume/1000,main_braces_cm3=sum(s.volume for s in wheel_braces())/1000,
            limitations=['No proof of insulation, torque, cable flex, current capacity or cooling. Manufacturer requires acrylic insulating board.',
              'USB-C boot and cable are gauges. Check connector reach, jacket compression, flex and retention on real parts.',
              'Official module STEP omits underside component detail and plate hardware. 6.5 mm underside allowance is a design target, not a measurement of the actual components.',
              'Upper arm samples are not a motion plan. No self-collision or optical or full harness qualification.'],
            failures=failed,checks=checks)
        (OUT/'mechanical-review.json').write_text(json.dumps(result,indent=2)+'\n')
    return int(bool(failed))

if __name__=='__main__':sys.exit(check(Path(sys.argv[1]),'--source' in sys.argv))
