"""Nominal clearance study. This is not physical, power or insulation qualification."""
from pathlib import Path
import sys,json,math,itertools
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'tools'))
from service_params import *
from cad_tier import board_poses,stack_fasteners,cable_gauges
from cad_wheels import rotation_reservation
import cad_wheels as hubs
from cad_socket import wheel_mount,joints,FOOT_X,FOOT_Y,FOOT_T,NUT_Z,SOCKET_R
from cad_leads import purchased_wheel,dressed_lead
from cad_shoulder import placed_vendor,POCKET_X,POCKET_Y
from cad_wheel_braces import wheel_braces
from cad_frame import wheel_wall,rear_wall,rear_foot_brace
from cad_controls import keepouts,visual
from cad_custom import caster_envelopes
from cad_fixings import self_tapper
from params import TAP_D,TAP_L,TAP_PILOT_R,SERVO_FLOOR_Z
from validate_ddsm_hat import components,item,nearest
from validate_step import overlap,tessellate
from release_step import bounds,sha,placement_ok

OUT=ROOT/'cad/generated'


def load(source=False):
    if source:
        from cad_cowl import shell,camera_house
        from cad_frame import chassis,ups_adapter,camera_base
        return dict(chassis=chassis(),body_shell=shell(),camera_house=camera_house(),
                    camera_base=camera_base(),ups_adapter=ups_adapter(),
                    wheel_mount_left=wheel_mount('left'),wheel_mount_right=wheel_mount('right'))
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
    def check_servo_seat():
        # Designed interference, not free clearance. Reject *all* contact
        # outside the four 0.10 mm bands (1 µm vendor alignment allowance).
        frame=TILT@ref.ROBOT_FROM_TOWER
        limits=(*POCKET_X,*POCKET_Y)
        record('servo seat in tower axes',np.allclose(limits,(-15.06,16.54,1.70,26.30)),
               opening_mm=[31.6,24.6],inward_per_side_mm=.25)
        band=xf(box(-15.161,16.641,1.599,26.401,SERVO_FLOOR_Z,TOWER_RIM_Z+.001)
                -box(*limits,SERVO_FLOOR_Z-1,TOWER_RIM_Z+1),frame)
        prior=math.inf
        for lift in (0,1,4,10,20,30):
            moved=servo.translate(tuple(frame[:3,2]*lift))
            if lift>=20:
                clear(f'servo above rim +{lift}',moved,base)
                continue
            hit=base & moved
            volume=hit.volume if hit else 0.
            excess=abs(volume-overlap(hit,band)) if hit else 0.
            record(f'servo / wall bands only +{lift}',0.<volume<prior and excess<1e-4,
                   intentional_interference_mm3=round(volume,6),outside_bands_mm3=round(excess,6))
            if not lift and hit:
                lo,hi=bounds(xf(hit,np.linalg.inv(frame)))
                record('servo contacts all four walls',np.allclose(
                    (lo[0],hi[0],lo[1],hi[1]),(-15.16,16.64,1.60,26.40),atol=.001))
            prior=volume
    def pairs(a,group):
        for c in group:
            if {a.name,c.name}=={'chassis','lift servo'}:
                check_servo_seat()
            elif not apart(a,c):clear(a.name+' / '+c.name,a.shape,c.shape)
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
    panel_space=keepouts()
    layers=lower_panels()
    panels=b.Compound(children=list(layers))
    static={**parts,'UPS':module,'lower panels':panels,'upper guard':ups_plate(LID_Z,LID_Z+ACRYLIC),'Gemini':cam,'lift servo':servo,
        **panel_space,
        'camera elbow':elbow(),
        'caster':next(iter(caster_envelopes().values())).translate(CASTER_SHIFT)}
    for side in ['left','right']:
        static[side+' tread sweep']=rotation_reservation(side)
        static[side+' mount']=static.pop('wheel_mount_'+side)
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
    reserve=box(-46.5,46.5,UPS_Y-30,UPS_Y+30,PLATE_TOP,UPS_Z)
    deck=plate & box(-46.5,46.5,UPS_Y-30,UPS_Y+30,SEAT_Z-.5,90.)
    record('flat tray: no printed stand-offs under acrylic',abs(bounds(deck)[1,2]-PLATE_TOP)<1e-5)
    for i,(lower,upper) in enumerate(zip([plate,*layers],[*layers,module])):
        record(f'kit seated layer {i}',lower.distance_to(upper)<1e-5 and overlap(lower,upper)<1e-5)
    for label,space in panel_space.items():
        gap(label+' / lower shield',space,layers[0],1.)
        gap(label+' / chassis',space,base,1.)
        record('negative: remove before shell lift / '+label,
               overlap(space.translate((0,0,20.)),reserve)>1.)
    for name,(x,z,d) in PANEL_PORTS.items():
        # Full-depth pin and flat ring check on the assembled STEP. A
        # residual rocker keyway or a larger bore would break the ring.
        def gauge(r):return cyl(r,WALL,'y',(x,TAIL-WALL,z))
        ring=gauge(d/2+2.)-gauge(d/2)
        clear(name+' / round through bore',gauge(d/2),case)
        # A common taken from the loft side inherits a spline approximation
        # of its planar face. Check the analytic annulus and its difference.
        record(name+' / full bearing ring',not (ring-case) and abs(overlap(ring,case)-ring.volume)<1e-5,
               bore_mm=d,centre_xz_mm=[x,z],wall_mm=WALL)
        for label,_,env in visual(name):clear(label+' / shell',env,case)
    gap('button to jack reserves',*panel_space.values(),2.)
    for i,(x,y) in enumerate(UPS_HOLES):
        land=cyl(3.2,.12,at=(x,y,PLATE_TOP-.12))-cyl(1.6,.3,at=(x,y,PLATE_TOP-.2))
        record(f'full adapter land {i}',abs(land.volume-overlap(land,plate))<1e-5)
        clear(f'adapter bore {i}',cyl(1.44,5,at=(x,y,SEAT_Z-.5)),plate)
        bolt=kit_screw(x,y)
        record(f'M2.5 underside seat {i}',abs(bounds(bolt)[0,2]-SEAT_Z-KIT_RECESS)<1e-5
               and overlap(bolt.translate((0,0,.1)),plate)>.1,
               nominal_recess_mm=round(KIT_RECESS,3),
               example_entry_mm=round(bounds(bolt)[1,2]-UPS_Z-1.6,3))
        bench.append(bolt)
        for n in ['chassis','ups_adapter','lower panels','UPS','body_shell','left hub with lead','right hub with lead']:
            clear(f'bench bolt {i} / {n}',bolt,static[n])
        clear(f'Waveshare hole gauge {i}',cyl(1.5,2.6,at=(x,y,UPS_Z-.5)),module)
        record(f'negative: offset UPS hole {i}',overlap(cyl(1.5,2.6,at=(x+.25,y,UPS_Z-.5)),module)>.01)
    for n in ('chassis','ups_adapter'):
        clear('lower kit footprint / '+n,reserve,static[n])
    gap('UPS rear skin clearance',module,case,.3)
    gap('guard clearance',static['upper guard'],case,.3)
    fasteners=joints()
    for side in ['left','right']:
        mount=static[side+' mount'];lead=dressed_lead(side)
        sign=1 if side=='right' else -1
        fixed=static[side+' hub with lead']
        rotor=static[side+' tread sweep']
        clear(side+' fixed hub and lead / bracket',fixed,mount)
        clear(side+' rotating allowance / bracket',rotor,mount)
        for direction in (-1,1):
            stop=hubs.handed(hubs.hub_stop(direction),side)
            record(f'{side} hub key {direction} retained',abs(overlap(stop,mount)-stop.volume)<1e-5)
            gap(f'{side} key {direction} to rotor',stop,rotor,.849)
            record(f'{side} key {direction} bears on stationary flat',
                   overlap(stop.translate((0,0,-.02)),fixed.solids()[0])/.01>17.)
        bench_hub=hubs.purchased_wheel(side,'vendor_straight')
        for i,(y,z) in enumerate(hubs.MOUNT_YZ):
            screw=hubs.handed(hubs.hub_screw(y,z),side)
            clear(f'{side} KA screw {i} / mount',screw,mount)
            record(f'{side} KA screw {i} seat and 5 mm projection',
                   overlap(screw.translate((sign*.1,0,0)),mount)>.1 and
                   abs(max(abs(bounds(screw)[:,0]))-hubs.WHEEL_MOUNT_X-5.)<1e-4)
            shaft=hubs.handed(cyl(2.,8,'x',(hubs.KA_TOP_X-8,y,z))+
                              cyl(3.,80,'x',(hubs.KA_TOP_X-88,y,z)),side)
            clear(f'{side} bench hub driver {i} / mount',shaft,mount)
            clear(f'{side} bench hub driver {i} / hub',shaft,bench_hub)
        for y in FOOT_Y:
            x=sign*FOOT_X
            bolt,nut=fasteners[x,y]
            tag=f'{side} M3 Y{y:g}'
            socket=cyl(SOCKET_R,80,at=(x,y,NUT_Z))
            key=cyl(3.,60,at=(x,y,20.-60))
            for label,part in [('chassis',base),('hub and lead',fixed),('sweep',rotor),('mount',mount)]:
                clear(f'{tag} bolt / {label}',bolt,part)
                clear(f'{tag} nut / {label}',nut,part)
                clear(f'{tag} socket from above / {label}',socket,part)
                clear(f'{tag} key from below / {label}',key,part)
            for label,part in [('chassis',base),('hub',fixed),('rotor',rotor)]:
                gap(f'{tag} socket clearance / {label}',socket,part,.49)
            gap(tag+' socket shaft / web',socket.translate((0,0,1.)),mount,.49)
            for label,part in [('UPS tray',plate),('base panels',panels),('case',case)]:
                clear(f'{tag} installed nut / {label}',nut,part)
            for label,part,z0,z1,inner in [('floor',base,20.,23.,1.71),('foot',mount,23.,NUT_Z,2.41)]:
                ring=cyl(3.2,z1-z0,at=(x,y,z0))-cyl(inner,z1-z0,at=(x,y,z0))
                record(f'{tag} complete {label} bearing',abs(overlap(ring,part)-ring.volume)<1e-5)
            stickout=bounds(bolt)[1,2]-bounds(nut)[1,2]
            record(tag+' tip flush with nut',abs(stickout)<1e-5 and
                   overlap(nut.translate((0,0,-.1)),mount)>.2 and
                   overlap(bolt.translate((0,0,.1)),base)>.2,
                   foot_mm=FOOT_T,projection_mm=round(stickout,4),socket_od_mm=2*SOCKET_R)
        gap(side+' lead to floor',lead,base,.65)
        gap(side+' lead to transverse wall',lead,wheel_wall(),2.95)
        gap(side+' lead to rear wall',lead,rear_wall(),5.)
        gap(side+' angled lead to wheel bracket',lead,mount,.65)
        gap(side+' sweep to carrier ear',static[side+' tread sweep'],plate,1.)
        gap(side+' motor bracket to frame',mount,plate,1.)
        gap(side+' connector to adapter',lead,plate,1.5)
        gap(side+' connector to UPS PCB',lead,module,6.5)
        gap(side+' connector to lower shield',lead,layers[0],6.5)
        clear(side+' keepout / lead',reserve,lead)
        record(side+' bracket meets wall',mount.distance_to(wheel_wall())<1e-5)
        fence=plate & box(*sorted((51*sign,54*sign)),26.,62.,PLATE_TOP+.01,77.)
        record(side+' continuous wire fence',len(fence.solids())==1 and
               abs(np.ptp(bounds(fence)[:,0])-1.4)<1e-4)
        gap(side+' wire fence / wheel sweep',fence,static[side+' tread sweep'],2.4)
        gap(side+' wire fence / PCB',fence,module,5.)
        clear(side+' wiring corridor',box(*sorted((46.6*sign,51.9*sign)),27.,61.,55.1,76.),plate)
        patch=box(40.95,41.,WALL_Y-1.4,WALL_Y+1.4,23.1,27.65)
        if sign<0:patch=patch.mirror(b.Plane.YZ)
        record(f'{side} wall end contact',abs(overlap(patch,base)-patch.volume)<1e-5 and
               abs(overlap(patch.translate((sign*.05,0,0)),mount)-patch.volume)<1e-5)
        brace=rear_foot_brace()
        if sign<0:brace=brace.mirror(b.Plane.YZ)
        record(side+' square rear foot brace',abs(overlap(brace,base)-brace.volume)<1e-5)
        face=box(*sorted((sign*41.,sign*41.05)),44.,47.,23.,28.)
        area=overlap(face,mount)/.05
        record(side+' rear foot bearing',abs(area-15.)<1e-4,contact_mm2=round(area,4))
        # Sweep the fixed wall inwards in the wheel frame. This bounds
        # the complete lateral approach, not just the seated wire bend.
        swept=box(*sorted((sign*41.,-sign*9.)),44.,47.,23.,28.)
        gap(side+' lead over square wall, 50 mm insertion',lead,swept,1.15)
        # Check the original dressed elbow during axial engagement too.
        for shift in (0,1,2,3,4,5,6,8,10,14,18,24):
            clear(f'{side} lead insertion {shift}',lead.translate((shift*sign,0,0)),base)
            clear(f'{side} bracket insertion {shift}',mount.translate((shift*sign,0,0)),base)
    for label,gauge in [('forward wall to tower',box(-15.,15.,22.7,27.7,23.,33.)),
                        ('rear continuous web',box(-50.,50.,62.05,64.15,23.,31.75))]:
        record(label,abs(overlap(gauge,base)-gauge.volume)<1e-4)
    for label,space in panel_space.items():
        gap(label+' / rear wall',space,rear_wall(),1.)
    # Check the flat tab, load ring and the entire blind hole, not merely
    # the presence of a recess on the outside of the shell.
    tap=ups_screw()
    entry=TAP_L-UPS_GRIP+UPS_RECESS
    clear('UPS horizontal head and shank / adapter',tap,plate)
    record('UPS countersink stops head',overlap(tap.translate((0,-.1,0)),plate)>.5)
    record('UPS horizontal thread engagement',abs(overlap(tap,base)-
           math.pi*((TAP_D/2)**2-TAP_PILOT_R**2)*entry)<1e-4 and PILOT_DEPTH-entry>=1.,
           height_above_base_mm=UPS_AXIS_Z-SEAT_Z,entry_mm=entry,tip_margin_mm=PILOT_DEPTH-entry)
    land=cyl(3.5,.1,'y',(0,UPS_LAND-.1,UPS_AXIS_Z))-cyl(1.75,.3,'y',(0,UPS_LAND-.15,UPS_AXIS_Z))
    record('UPS flat seat around pilot',abs(overlap(land,base)-land.volume)<1e-5 and
           abs(overlap(land.translate((0,.1,0)),plate)-land.volume)<1e-5)
    pilot=cyl(TAP_PILOT_R,PILOT_DEPTH,'y',(0,UPS_LAND-PILOT_DEPTH,UPS_AXIS_Z))
    wall=cyl(2.75,PILOT_DEPTH+1,'y',(0,UPS_LAND-PILOT_DEPTH-1,UPS_AXIS_Z))-pilot
    clear('UPS pilot to full depth',pilot,base)
    record('UPS pilot surrounded and blind',abs(overlap(wall,base)-wall.volume)<1e-5)
    # The vendor file is one closed module envelope, not empty bays.
    # Use only the authored holder floor and end stops for this sequence.
    driver=cyl(4.,85.,'y',(0,UPS_FACE,UPS_AXIS_Z))
    for name in ('chassis','ups_adapter','lift servo','lower panels'):
        clear('UPS horizontal driver / '+name,driver,static[name])
    empty=box(-46.5,46.5,UPS_Y-30,UPS_Y+30,UPS_Z,UPS_Z+3.6)
    gap('horizontal driver / illustrative empty bay floor',driver,empty,1.3)
    for s in (-1,1):
        stop=box(*sorted((36.*s,39.*s)),UPS_Y-30,UPS_Y+30,UPS_Z,UPS_Z+23.1)
        clear(f'horizontal driver / end stop {s}',driver,stop)
    for j in (-1,0,1):
        cell=cyl(9.25,65,'x',(-32.5,UPS_Y+19.65*j,UPS_Z+13.25))
        record(f'negative: cell {j} blocks horizontal driver',overlap(driver,cell)>1.)
    for name in ('UPS','lower panels','upper guard','lift servo','body_shell'):
        clear('UPS horizontal fastener / '+name,tap,static[name])
    entry=TAP_L-PLATE_T
    expected=math.pi*((TAP_D/2)**2-TAP_PILOT_R**2)*entry
    for x,y in REAR_POINTS:
        tap=self_tapper(x,y,PLATE_TOP,up=False)
        clear(f'guard countersink {x}',tap,plate)
        record(f'guard head cannot sink {x}',overlap(tap.translate((0,0,-.1)),plate)>.5)
        seat=cyl(3.2,.1,at=(x,y,SEAT_Z-.1))-cyl(1.75,.3,at=(x,y,SEAT_Z-.15))
        record(f'guard bearing {x}',abs(overlap(seat,base)-seat.volume)<1e-5 and
               abs(overlap(seat.translate((0,0,.1)),plate)-seat.volume)<1e-5)
        record(f'guard pilot only {x}',abs(overlap(tap,base)-expected)<1e-4,
               entry_mm=entry,nominal_tip_margin_mm=PILOT_DEPTH-entry)
        driver=cyl(4.,90.,at=(x,y,PLATE_TOP))
        for n in ('UPS','lower panels','upper guard','chassis','left tread sweep','right tread sweep','lift servo'):
            clear(f'guard driver {x} / {n}',driver,static[n])
    record('negative: tower stops over-insertion',overlap(plate.translate((0,-1.5,0)),base)>1.)
    # The base, panels and four screws stay on the carrier. Bound them
    # conservatively by the full kit for the move, not for driver access.
    kit=box(-46.5,46.5,UPS_Y-30,UPS_Y+30,PLATE_TOP,LID_Z+ACRYLIC+1.5)
    gap('kit / UPS screw',kit,ups_screw(),.5)
    moving=b.Compound(children=[plate,*bench,kit])
    fixed=['chassis','left mount','right mount','left tread sweep','right tread sweep','left hub with lead','right hub with lead','lift servo']
    travel=([(d,0) for d in np.linspace(0,UPS_APPROACH,17)]+
            [(UPS_APPROACH,h) for h in (1,2,3,5,8,12,18,25,35,50,65,80)])
    for dy,dz in travel:
        placed=item(f'withdraw tray and base {dy:g} lift {dz:g}',moving.translate((0,dy,dz)))
        pairs(placed,[ob for ob in objects if ob.name in fixed])
    print('UPS and wheels complete',flush=True)
    # Check the turned stack's four screw lands directly in robot space.
    house=parts['camera_house'];carrier=parts['camera_base']
    for i,(x,y) in enumerate(PI_HOLES):
        land=cyl(2.4,HAT_SEAT-BEARING,at=(x,y,BEARING))-cyl(1.46,2.,at=(x,y,BEARING-.2))
        record(f'PCB bearing land {i}',abs(land.volume-overlap(land,carrier))<1e-5)
        clear(f'open PCB access {i}',cyl(2.4,55.,at=(x,y,HAT_SEAT)),carrier)
    x,z=GEM_AXIS
    anchor=tower_screw()
    entry=TAP_L-GEM_GRIP
    land=cyl(3.15,.1,'y',(x,GEM_FACE,z))-cyl(1.75,.3,'y',(x,GEM_FACE-.05,z))
    record('tower anchor full seat',abs(overlap(land,base)-land.volume)<1e-5 and
           abs(overlap(land.translate((0,-.1,0)),carrier)-land.volume)<1e-5)
    record('tower pilot interference only',abs(overlap(anchor,base)-
           math.pi*((TAP_D/2)**2-TAP_PILOT_R**2)*entry)<1e-4 and PILOT_DEPTH-entry>=1.,
           entry_mm=entry,tip_margin_mm=PILOT_DEPTH-entry)
    record('tower countersink stops head',overlap(anchor.translate((0,.1,0)),carrier)>.5)
    for name in ('camera_base','camera_house','Gemini','lift servo','body_shell','UPS','ups_adapter'):
        clear('tower anchor / '+name,anchor,static[name])
    driver=cyl(4.,90.,'y',(x,GEM_FACE-GEM_GRIP-90.,z))
    for name in ('chassis','camera_base','lift servo','UPS','upper guard'):
        clear('front tower driver / '+name,driver,static[name])
    for name,part in stack_fasteners().items():
        clear('front tower driver / '+name,driver,part)
    # The screw is installed before the roof; the rigid arm must clear
    # the board connectors and the tower as it is lowered onto the stack.
    # Start 4 mm forward to clear the tilted rim and servo, align over
    # the holes with 8 mm still to descend, then drop vertically.
    # The relocated lug grazes the rim briefly, and would hit the servo
    # farther up the same straight approach. Check both negative controls.
    record('negative: straight drop clips rim',abs(overlap(carrier.translate((0,0,20)),base)-.27373)<.002)
    record('negative: straight drop clips servo',overlap(carrier.translate((0,0,45)),servo)>4.)
    for dy,dz in [(0,1),(0,2),(0,4),(0,6),(0,8),(-1,8),(-2,8),(-3,8)]+[(-4,z) for z in (8,10,15,18,20,22,25,35,40,45,50,55)]:
        lifted=carrier.translate((0,dy,dz))
        clear(f'lower camera frame {dy},{dz} / tower',lifted,base)
        clear(f'lower camera frame {dy},{dz} / servo',lifted,servo)
    gap('roof / PCB frame',case,carrier & box(-60,36,-70,-10,80-DROP,90-DROP),1.)
    gap('roof aperture / rear uprights',case,carrier,.5)
    clear('four trim clips seated without interference',carrier,house)
    # Zero travel at rest is separate from the elastic travel for assembly.
    # Check each clip on the STEP independently, not just the entire sleeve.
    for sign in (-1,1):
        for name,x0,x1,y0,y1,z0,z1 in (
                ('bottom',27.,32.,-50.,-44.,86.9,89.1),
                ('rear',44.,47.5,-40.,-34.,92.,99.)):
            zone=box(*sorted((sign*x0,sign*x1)),y0,y1,z0,z1)
            tip=house & zone
            mate=carrier & zone
            record(f'{name} clip {sign} seated',tip.distance_to(mate)<1e-5)
            for move_by in ((0,-.01,0),(0,.01,0),(0,0,.01),(0,0,-.01),(-sign*.01,0,0)):
                v=overlap(tip.translate(move_by),mate)
                record(f'{name} clip {sign} resists {move_by}',v>1e-4,rigid_overlap_mm3=round(v,6))
        # The side detents move outwards during insertion. Bound their local
        # travel inside the shell opening without assuming a spring constant.
        edge=house & box(*sorted((44.*sign,48.*sign)),-40.,-33.9,87.,99.)
        gap(f'rear clip {sign} spread / roof edge',
            edge.translate((sign*(SIDE_SNAP_THROW+.05),0,0)),case,.15)
    fixed_screws=b.Compound(children=[camera_button(x) for x in CAM_SCREWS])
    # Last step: push the surround rearwards with shell, buttons, USB and
    # camera already seated. Only the four spring noses may require flex.
    for d in (40,36,32,28,24,20,16,15,14,12,10,8,6,5,4.8,4,3,2,1,.5,.1,0):
        trim=house.translate((0,-d,0))
        gap(f'trim {d} / installed shell',trim,case,.5)
        gap(f'trim {d} / Gemini',trim,cam,.4)
        clear(f'trim {d} / rear buttons',trim,fixed_screws)
        gap(f'trim {d} / USB',trim,elbow(),1.)
        hit=trim & carrier
        solids=[] if not hit else [r for r in hit.solids() if r.volume>1e-6]
        expected={(s,'bottom') for s in (-1,1) if 0<d<15.86}
        expected.update((s,'rear') for s in (-1,1) if 0<d<4.83)
        actual=set()
        for r in solids:
            lo,hi=bounds(r)
            x0,x1=sorted((abs(lo[0]),abs(hi[0])))
            name='unexpected'
            if (LATCH_X-LATCH_THROW-.001<=x0 and x1<=LATCH_X+.001 and
                lo[1]>=-48.9-d-.001 and hi[1]<=-44.45-d+.001 and
                lo[2]>=TRIM_BOTTOM-.001 and hi[2]<=TRIM_BOTTOM+COWL_WALL+.001):
                name='bottom'
            if (SIDE_SNAP_X-SIDE_SNAP_THROW-.001<=x0 and x1<=SIDE_SNAP_X+.001 and
                lo[1]>=POST_BACK-SIDE_EAR_DEPTH-.001 and hi[1]<=POST_BACK-1.12-d+.001 and
                lo[2]>=93.019 and hi[2]<=98.181):
                name='rear'
            actual.add((np.sign(r.center().X),name))
        ok=actual==expected and len(solids)==len(expected)
        record(f'trim {d} / only intended clip flex',ok,rigid_overlap_mm3=round(sum(r.volume for r in solids),5))
    # Shell service with both fasteners, camera and housing left installed.
    # Keep the nose clear and bound the two rear spring contacts separately
    # from the original snaps on the forward side walls.
    nose=base & box(-70,70,-78,-40,19,110)
    tower=base & box(-26,26,-17,24,65,125)
    def rear_pair(shape):
        return shape+shape.mirror(b.Plane.YZ)
    tail=base & box(-68,68,70,86,19,110)
    cams=rear_pair(box(CLIP_X-CLIP_HALF,CLIP_X+CLIP_HALF,BEAM_Y,BEAM_Y+CAM_THROW,HEM,HEM+3))
    tool=rear_pair(box(53.7,55.7,BEAM_Y-1.5,BEAM_Y,10,22.5))
    clear('rear release access / shell',tool,case)
    clear('rear release access / chassis',tool,base)
    relief=rear_pair(box(BEAM_ROOT+1.,61.,BEAM_Y+BEAM_W,BEAM_Y+BEAM_W+1.2,HEM,HEM+3))
    clear('rear springs / deflection space',relief,base)
    # Check the complete shortened slots and the newly solid floor behind
    # the four roots. The hooks and the bearing pads are unchanged.
    clear('side springs / deflection space',rear_pair(box(70.2,71.9,-58.5,-44.5,20.,23.)),base)
    for kind,patch in [('rear',box(35,42,74.9,79.5,20,23)),
                       ('side',box(70.1,75,-61.5,-59.5,20,23))]:
        both=rear_pair(patch)
        record(kind+' receiver roots solid',abs(overlap(both,base)-both.volume)<1e-5)
    # Fixed seats carry downward load. Neither tyre nor battery is a stop.
    pads=rear_pair(box(56.,62.,79.7,80.9,22.9,23.))
    record('rear seats on fixed floor rim',abs(overlap(pads,base)-pads.volume)<1e-5
           and abs(overlap(pads.translate((0,0,.1)),case)-pads.volume)<1e-5)
    sweep=rear_pair(box(55.9,62.1,73.,84.6,17.85,155.))
    for name in ('left tread sweep','right tread sweep','UPS','ups_adapter','lower panels','upper guard'):
        gap('continuous rear hook sweep / '+name,sweep,static[name],1.2)
    for z in sorted({*range(0,112,4),.1,.25,1,2,3,4.25,4.5,4.75,5}):
        lifted=case.translate((0,0,z))
        if z<=40:
            gap(f'lift case +{z} / fixed housing',lifted,house,.5)
            clear(f'lift case +{z} / camera screws',lifted,fixed_screws)
            clear(f'lift case +{z} / upright bearings',lifted,carrier)
            clear(f'lift case +{z} / fixed Gemini',lifted,cam)
            for depth in (PORT_DEPTH-.15,PORT_DEPTH,PORT_DEPTH+.15):
                clear(f'lift case +{z} / elbow {depth}',lifted,elbow(depth))
        clear(f'lift case +{z} / nose',lifted,nose)
        if CAM_PLAY_Z<z<=4.5:
            hit=lifted & tail
            contacts=[s for s in hit.solids() if s.volume>1e-6] if hit else []
            ok=(len(contacts)==2 and {np.sign(s.center().X) for s in contacts}=={-1,1}
                and all(abs(overlap(s,cams)-s.volume)<1e-5 for s in contacts))
            record(f'lift case +{z} / rear cams only',ok,rigid_overlap_mm3=round(sum(s.volume for s in contacts),5))
        else:clear(f'lift case +{z} / rear',lifted,tail)
        if z<=48:clear(f'lift case +{z} / servo',lifted,servo)
        clear(f'lift case +{z} / tower',lifted,tower)
    # Connect from the side before fitting the shell. Only the cable
    # descends into the relief in the PCB rail, not the connector.
    for depth in (PORT_DEPTH-.15,PORT_DEPTH,PORT_DEPTH+.15):
        plug=elbow(depth)
        clear(f'USB elbow and drop / {depth} mm socket',plug,case)
        gap(f'USB lead / stack rail {depth}',plug,carrier,.5)
        gap(f'USB elbow running clearance / {depth} mm socket',plug,house,1.)
    clear('open side boot approach',usb_profile(-72,PORT_X,PORT_Y,5.6,11.6,2.6),carrier)
    record('negative: outward plug fouls trim',overlap(elbow().translate((-4.,0,0)),house)>1.)
    for x in CAM_SCREWS:
        clear(f'camera bore {x}',cyl(1.65,6,'y',(x,BACK-1.,CAM_Z)),carrier)
        disk=cyl(HEAD_R,CAM_GRIP,'y',(x,BACK,CAM_Z))-cyl(1.71,5,'y',(x,BACK-1,CAM_Z))
        record(f'full M3 grip {x}',abs(overlap(disk,carrier)-disk.volume)<1e-5)
        tap=camera_button(x)
        clear(f'button seat {x}',tap,carrier)
        lo,hi=bounds(tap)
        record(f'button recess and engagement {x}',hi[1]<=POST_BACK and 2.5<=BACK-lo[1]<=3.,
               recessed_mm=round(POST_BACK-hi[1],3),engagement_mm=round(BACK-lo[1],3))
        clear(f'screw feed {x}',cyl(HEAD_R,9.,'y',(x,BACK+CAM_GRIP,CAM_Z)),carrier)
        for y in (-61.,-57.,-53.,-49.,-46.):
            # Check the changing height of the whole saddle rather than
            # measuring a chord which would pass through the curved face.
            seat=box(*sorted([np.sign(x)*24.55,np.sign(x)*28.45]),
                     y-.05,y+.05,pad_top(y)-.11,pad_top(y)-.01)
            record(f'camera saddle X{x} Y{y}',abs(overlap(seat,carrier)-seat.volume)<1e-5
                   and overlap(seat.translate((0,0,.12)),carrier)<1e-5)
        # Access from behind before fitting the shell.
        key=cyl(1.4,34.,at=(x,BACK+13,CAM_Z-1))+cyl(1.4,9.,'y',(x,BACK+CAM_GRIP+BUTTON_H,CAM_Z))
        for n in ('camera_house','camera_base','chassis','lift servo'):
            clear(f'hex key {x} / {n}',key,static[n])
    for q in np.linspace(-.5,.8,7):
        arm=placed_vendor('Upper_arm_SO101','upper_arm_so101_v1','upper_arm_link',ref.U.fk({'shoulder_lift':q},base=ARM_BASE))
        for key in ['body_shell','chassis','Gemini','camera_house','camera_base','upper guard']:gap(f'arm {q:.3f} / {key}',arm,static[key],1.)
    print('arm and shell complete',flush=True)
    fast=[item(k,v) for k,v in stack_fasteners().items()]
    for v in fast:pairs(v,objects)
    boards={}
    for name,pose in board_poses().items():
        board=boards[name]=components(name,pose)
        screen(board,objects+fast+[item('Gemini tower anchor',anchor),item('front driver',driver)])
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
    nearest(checks,'populated servo HAT / inverted DDSM HAT',boards['servo_hat'],boards['ddsm_hat'])
    # The +Y mating face on the Pi manufacturer's USB-C connector is
    # inside the robot, not against the sloped nose. Verify the full pose.
    usb,=[i for i in boards['pi5'] if i.name=='pi5/OBJ5101']
    face,=[f for f in usb.shape.faces() if f.geom_type==b.GeomType.PLANE and
           f.normal_at().Y>.999 and f.area>6. and abs(f.center().Y-PI_POWER[1])<.001]
    record('Pi USB-C opening faces inward',np.allclose(list(face.center()),PI_POWER,atol=.001),
           centre_mm=list(face.center()),normal=list(face.normal_at()))
    power=cable_gauges()['Pi USB-C power']
    for idx,gauge in enumerate(power):
        clear(f'Pi USB-C gauge {idx} / socket',gauge,usb.shape)
        for key in ('chassis','right mount','right tread sweep','right hub with lead'):
            gap(f'Pi USB-C gauge {idx} / '+key,gauge,static[key],.5)
        for dy in (1.,3.,5.,7.):
            for key in ('chassis','right mount','right tread sweep','right hub with lead'):
                clear(f'Pi USB-C feed {idx} +{dy} / '+key,gauge.translate((0,dy,0)),static[key])
    plugs=[item('front cable '+k+str(i),q) for k,v in cable_gauges().items() for i,q in enumerate(v)]
    screen(plugs,objects+fast)
    screen([q for q in plugs if q.name.startswith('front cable Pi USB-C')],[
        i for group in boards.values() for i in group if i.name!=usb.name])
    for group,other in [('DDSM','servo_hat'),('servo','ddsm_hat')]:
        cables=[p for p in plugs if p.name.startswith('front cable '+group)]
        nearest(checks,group+' cable gauges / '+other,cables,boards[other])
    for a in plugs:
        if a.name.startswith('front cable DDSM'):
            pairs(a,[p for p in plugs if p.name.startswith('front cable servo')])
    if not source:
        for n,obj in parts.items():
            mesh,_=tessellate(obj);record(n+' closed tessellation',mesh.is_watertight)
    failed=[c for c in checks if not c['ok']]
    print(len(checks),'checks',len(failed),'failures')
    if not source:
        result=dict(physical_release=False,manifest_sha256=sha(OUT/'step-manifest.json'),module_step_sha256=sha(path),
            motor_axis_mm=LIFT.tolist(),roof_pitch_deg=math.degrees(PITCH),upper_tier_mm=UPPER_GAP,
            camera_face_mm=[0,CAM_FACE,CAM_Z],wall_mm=COWL_WALL,radial_play_mm=CAM_PLAY,
            wheel_wall_cm3=wheel_wall().volume/1000,rear_web_cm3=rear_wall().volume/1000,
            adapter_cm3=plate.volume/1000,main_braces_cm3=sum(s.volume for s in wheel_braces())/1000,
            limitations=['No proof of insulation, torque, cable flex, current capacity or cooling. Manufacturer requires acrylic insulating board.',
              'Empty-bay driver access uses an illustrative holder floor. Confirm actual ribs, screw access, pillar engagement and stiffness physically. No load rating inferred.',
              'Rear and side snap contact is a geometric allowance only. Check release, retention, wear and spring recovery on prints.',
              '15 mm upper tier reported dry-fit by owner. Side-exit first-turn allowances are not measured cable routes.',
              'The servo pocket has intentional 0.10 mm interference per case wall. Rigid overlap does not establish acceptable insertion force or retention.',
              'Wheel sockets are Ø11 straight gauges before UPS installation. Bolt tips are nominally flush; verify full nylon engagement on the actual hardware.',
              'Rearward dressed motor leads are constant-length design envelopes. Check the real four-wire bend, plug access and continuation before assembly.',
              'USB-C boot and cable are gauges. Check connector reach, jacket compression, flex and retention on real parts.',
              'Official module STEP omits underside component detail and panel hardware. Three 2 mm layers and 12 mm M2.5 overall length are unverified gauges. Measure engagement before assembly.',
              'Button and DC5521 bore sizes are specified; bodies, retainers, cable access and installation sequence require a physical dry fit. Remove both controls before lifting the shell.',
              'Upper arm samples are not a motion plan. No self-collision or optical or full harness qualification.'],
            failures=failed,checks=checks)
        (OUT/'mechanical-review.json').write_text(json.dumps(result,indent=2)+'\n')
    return int(bool(failed))

if __name__=='__main__':sys.exit(check(Path(sys.argv[1]),'--source' in sys.argv))
