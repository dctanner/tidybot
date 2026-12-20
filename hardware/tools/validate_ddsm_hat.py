"""Screen nominal mated stack against released robot STEP and vendor populated boards.

A positive distance between enclosing boxes is a *lower bound*. Refine
ambiguous cases with OCCT; do not accept co-located boxes as a fit proof.
"""
from dataclasses import dataclass
from itertools import combinations
import json
import numpy as np
import build123d as b

from cad_common import box, cyl, xf
from cad_ddsm_hat import SOURCES, ROOT, board_location, lead_allocations, vendor_board
from cad_hat_mount import hardware as bracket_hardware, TIE, TOWER_SEAT, HAT_SEAT, BEARING
from cad_custom import camera_envelope
from cad_gemini import HOLDER_ID
from cad_wheels import purchased_wheel, rotation_reservation
from cad_pi5 import DDSM_FACE, PI_HOLES, PI_SEAT, SERVO_TOP, stack_transforms
from params import PI_STACK_X, PI_STACK_Y, TAP_D, TAP_L
from panel_envelopes import volumes
from release_step import MANIFEST, bounds, sha


@dataclass
class Item:
    name: str
    shape: b.Shape
    bb: np.ndarray


def item(name, shape):
    return Item(name, shape, bounds(shape))


def box_for(bb):
    return box(*bb.T.flatten())


def enclose(items):
    return np.array([np.min([i.bb[0] for i in items],axis=0),np.max([i.bb[1] for i in items],axis=0)])


def components(name, pose):
    board = vendor_board(name)
    def at(s, loc):
        return item(name+'/'+s.label, b.Compound.cast(s.wrapped.Moved(loc.wrapped)))
    loc = board_location(pose)
    if name != 'pi5':
        return [at(c,loc) for c in board.children]
    # The Pi STEP has two populated strata. Children carry local placements.
    population, pcb = board.children
    return [at(pcb,loc)] + [at(c,loc*population.location*side.location)
                             for side in population.children for c in side.children]


def separation(a, b_):
    gap = np.maximum(0,np.maximum(a.bb[0]-b_.bb[1], b_.bb[0]-a.bb[1]))
    d = np.linalg.norm(gap)
    return float(d) if d > .25 else a.shape.distance_to(b_.shape)


def nearest(rows, label, first, second, omit=lambda a,b:False):
    best = (float('inf'),'','')
    for a in first:
        for b_ in second:
            if omit(a,b_):
                continue
            best = min(best,(separation(a,b_),a.name,b_.name))
    d,a,b_ = best
    rows.append(dict(check=label,clearance_at_least_mm=round(d,4),limiting_pair=[a,b_],ok=d>.01))


def outside(rows,label,items,obstacle):
    # Enclosing boxes against the actual shell or chassis.
    # Split only where a lumped bound would produce a false interference.
    bb=enclose(items)
    d=box_for(bb).distance_to(obstacle.shape)
    if d>.05 or len(items)==1:
        if len(items)==1 and d<=.05:
            d=items[0].shape.distance_to(obstacle.shape)
        return d
    # Split at the median of the longest-spread centre coordinates.
    mid=np.array([i.bb.mean(axis=0) for i in items]);axis=np.ptp(mid,axis=0).argmax()
    ordered=[items[i] for i in np.argsort(mid[:,axis])]; k=len(items)//2
    return min(outside(rows,label,ordered[:k],obstacle),outside(rows,label,ordered[k:],obstacle))


def validate():
    m=json.loads(MANIFEST.read_text()); parts={}; hashes={}
    for p in m['parts']:
        if p['id'] in ('body_shell','chassis',HOLDER_ID):
            path=ROOT/p['file']; hashes[p['id']]=sha(path)
            if hashes[p['id']]!=p['sha256']: raise ValueError('Stale STEP: '+str(path))
            parts[p['id']]=item(p['id'],xf(b.import_step(path),np.linalg.inv(p['bed_from_source'])))
    pose=stack_transforms();boards={k:components(k,t) for k,t in pose.items()}
    hardware=[item(k,s) for k,s in bracket_hardware().items()]
    holder=parts[HOLDER_ID]
    supports=[parts['chassis'],holder]
    wires={k:[item(k+f'/{i}',s) for i,s in enumerate(ss)] for k,ss in lead_allocations().items()}
    leads=sum(wires.values(),[]); rows=[]
    # Contact is intentional. Reject interpenetrating supports.
    collisions = []
    for a,c in combinations(hardware+supports,2):
        if np.all(np.minimum(a.bb[1],c.bb[1])-np.maximum(a.bb[0],c.bb[0]) > .001):
            shape = a.shape
            if a.name=='tower_screw' and c.name=='chassis':
                # The only intentional overlap is the pilot thread zone.
                # validate_pi5 checks its full expected interference volume.
                z=TOWER_SEAT-TAP_L
                shape=shape-cyl(TAP_D/2+.001,BEARING-z+.002,at=(*TIE,z-.001))
            common = shape.intersect(c.shape)
            vol = sum(s.volume for s in common.solids()) if common else 0.
            if vol > 1e-5:
                collisions.append([a.name,c.name,round(vol,6)])
    rows.append(dict(check='brass columns, fasteners / frame / floor excluding tower thread zone',overlaps_mm3=collisions,ok=not collisions))
    # Servo kit P2 is intentionally electrically mated ONLY to the Pi's GPIO
    # through a stacking header omitted from the two purchased STEP assemblies.
    nearest(rows,'Pi population / servo HAT',boards['pi5'],boards['servo_hat'])
    nearest(rows,'lower / upper populated boards',boards['servo_hat'],boards['ddsm_hat'])
    # Full published extents centred on the Pi STEP push-pin pair (local
    # 3.5,9.5 and 61.5,46.5). Even the 13.7 mm, which includes pin tails,
    # is reserved above the top PCB. Position remains a hardware fit gate.
    cooler=item('Active Cooler allocation',box(-50.75,12.75,-71.25,-28.75,PI_SEAT+1.276,PI_SEAT+1.276+13.7).translate((PI_STACK_X,PI_STACK_Y,0)))
    nearest(rows,'cooler / lower HAT', [cooler],boards['servo_hat'])
    nearest(rows,'cooler / upper HAT', [cooler],boards['ddsm_hat'])
    nearest(rows,'cooler / mounting hardware',[cooler],hardware)
    # Between the end of the Pi pins and the lower HAT receptacle; only the
    # occupied bridge between those mating parts is represented here.
    gpio=item('lower 2×20 coupler',box(-44.56,6.75,-28.05,-22.95,PI_SEAT+9.85,SERVO_TOP-6.8).translate((PI_STACK_X,PI_STACK_Y,0)))
    nearest(rows,'lower GPIO coupler / cooler',[gpio],[cooler])
    nearest(rows,'lower GPIO coupler / upper HAT',[gpio],boards['ddsm_hat'])
    nearest(rows,'lower GPIO coupler / mounting hardware',[gpio],hardware)
    # Bare PCB mounting surfaces intentionally contact their pillars and heads.
    pcb={'pi5':'OBJ8569','servo_hat':'Board','ddsm_hat':'Board'}
    for k,items in boards.items():
        nearest(rows,'mount hardware / '+k+' population',hardware,[i for i in items if i.name!=k+'/'+pcb[k]])
    nearest(rows,'leads / all mounting hardware',leads,hardware+supports)
    # Exclude only the intended plug's own receptacle, not its entire board.
    sockets={'servo H2 arm':'servo_hat/H2','servo XT60':'servo_hat/H1','servo Type_C1':'servo_hat/Type_C1',
             'DDSM XT60':'ddsm_hat/H1','DDSM ESP32 Type_C2':'ddsm_hat/Type_C2',
             'DDSM P3 TTL':'ddsm_hat/P3','DDSM P4 TTL':'ddsm_hat/P4'}
    for name,group in wires.items():
        own=sockets.get(name,'pi5/OBJ3719' if 'USB3' in name else 'pi5/OBJ3727')
        for k,items in boards.items():
            nearest(rows,name+' / '+k, group,items,lambda a,b_:b_.name==own)
    for (n,a),(n2,b_) in combinations(wires.items(),2):nearest(rows,n+' / '+n2,a,b_)
    # The holder bears on four washers; the +X rail also bolts to the tower.
    # the moving tyre reservation and the vendor hub with its dressed lead.
    fixed = {k:parts[k] for k in ('body_shell','chassis',HOLDER_ID)}
    fixed['Gemini'] = item('Gemini', camera_envelope())
    header, = [i for i in boards['ddsm_hat'] if i.name == 'ddsm_hat/P2']
    camera = fixed['Gemini']
    gap = camera.shape.distance_to(header.shape)
    rows.append(dict(check='Gemini / populated P2 header',clearance_at_least_mm=round(gap,4),
                     ok=gap>=1.0))
    # The camera slides in from the front with the bracket in place.
    sweep = camera.bb.copy()
    sweep[0,1] -= 60.
    nearest(rows,'level Gemini insertion / populated stack and leads',
            [item('housing sweep',box_for(sweep))],sum(boards.values(),[])+hardware+leads)
    wheels = {}
    for side in ('left','right'):
        wheels[side+' wheel sweep'] = item(side+' wheel sweep', rotation_reservation(side))
        wheels[side+' hub'] = item(side+' hub', purchased_wheel(side,'stationary'))
    for k,items in {**boards,'mount hardware':hardware,'plugs and first bends':leads,'cooler':[cooler]}.items():
        for name,obstacle in {**fixed,**wheels}.items():
            # Seats touch by design. Check support penetrations separately above
            # and test each bare board against the hardware below.
            if k=='mount hardware' and name in ('chassis',HOLDER_ID):
                continue
            candidates = [i for i in items if not (k=='pi5' and name=='chassis' and i.name=='pi5/OBJ8569')]
            d=outside(rows,k,candidates,obstacle)
            rows.append(dict(check=k+' / '+name,clearance_at_least_mm=round(d,4),ok=d>.01))
        for n,s in volumes().items():
            if n.startswith('S1 body'): nearest(rows,k+' / '+n,items,[item(n,s)])
    for name,wheel in wheels.items():
        nearest(rows,'camera holder / '+name,[holder],[wheel])
    nearest(rows,'tower screw / stack',[i for i in hardware if i.name=='tower_screw'],leads+sum(boards.values(),[]))
    # With the camera still off, bound the vertical approach of each head
    # and a slim, straight Ø5 driver against all components and plug bodies.
    for i,xy in enumerate((*PI_HOLES,TIE),1):
        z=TOWER_SEAT if xy==TIE else HAT_SEAT
        path=item('driver',cyl(3. if xy==TIE else 2.5,90.,at=(*xy,z)))
        nearest(rows,f'top driver {i} / populated stack',[path],leads+sum(boards.values(),[]))
    for k in boards:
        pcb_item=next(i for i in boards[k] if i.name == k+'/'+pcb[k]);board=pcb_item.shape
        bot=float(pcb_item.bb[0,2]);thick=float(pcb_item.bb[1,2]-bot);rad=1.35 if k=='pi5' else 1.5
        # Contact between support faces and PCB is intended, penetration isn't.
        overlaps=[]
        for i in hardware+supports:
            if np.all(i.bb[0]<pcb_item.bb[1]-.001) and np.all(i.bb[1]>pcb_item.bb[0]+.001):
                common=i.shape.intersect(board)
                overlaps.append(sum(s.volume for s in common.solids()) if common else 0.)
        worst=max(overlaps,default=0.)
        rows.append(dict(check=k+' PCB / support penetration',max_overlap_mm3=round(worst,6),ok=worst<1e-5))
        for x,y in PI_HOLES:
            at=(x,y,bot+.1)
            pin=cyl(rad-.01,thick-.2,at=at); ring=cyl(2.5,thick-.2,at=at)-cyl(rad+.005,thick-.2,at=at)
            v=(ring & board).volume/ring.volume
            d=pin.distance_to(board)
            rows.append(dict(check=f'{k} Ø{rad*2:g} bore and Ø5 spacer land {at[:2]}',radial_gauge_gap_mm=round(d,4),
                             bearing_fraction=round(v,5),ok=d>.005 and v>.99))
    # Compare the alternate face-up plug with the roof and holder.
    upright=pose['servo_hat'].copy();upright[2,3]=DDSM_FACE+1.6
    candidates={}
    # Same physical P3 cable first-turn allowance carried with the upper board.
    # Report OCCT overlap, not just a height compared with a nominal roof plane.
    trial_cable=xf(wires['DDSM P3 TTL'][0].shape,upright@np.linalg.inv(pose['ddsm_hat']))
    trial={}
    for key,name in [('roof','body_shell'),(HOLDER_ID,HOLDER_ID)]:
        cut=trial_cable.intersect(parts[name].shape)
        trial['P3_plug_to_'+key+'_overlap_mm3']=round(sum(s.volume for s in cut.solids()) if cut else 0.,4)
    candidates['upright, coaxial holes']=trial
    # Local section measurements (not the theoretical roof plane). Cast rays
    # into the actual shell STEP from limiting purchased-part/lead features.
    sections={}
    for label,p,vec in [('tower screw',(*TIE,TOWER_SEAT),(0,0,1)),
                         ('unmated DDSM GPIO socket',(-44.55+PI_STACK_X,-77.85+PI_STACK_Y,DDSM_FACE+6.8),(0,0,1)),
                         ('right USB-A wire exit',(69+PI_STACK_X,-49+PI_STACK_Y,PI_SEAT+13),(1,0,0)),
                         ('left wheel-lead exit',(-62+PI_STACK_X,-34+PI_STACK_Y,DDSM_FACE-14),(-1,0,0))]:
        hits=parts['body_shell'].shape.find_intersection_points(b.Axis(p,vec))
        forward=[(a-b.Vector(p)).dot(b.Vector(vec)) for a,_ in hits]
        sections[label]=round(min(q for q in forward if q>0),4)
    return dict(passed_nominal_geometry=all(r['ok'] for r in rows),physical_release=False,units='mm',
                revision=m['design_revision'],step_sha256=hashes,vendor_step_sha256={k:s['step_sha256'] for k,s in SOURCES.items()},
                transforms={k:t.tolist() for k,t in pose.items()},candidate_comparison=candidates,local_vertical_or_side_shell_gap_mm=sections,
                bounds_mm={k:enclose(it).round(4).tolist() for k,it in boards.items()},checks=rows,
                limits='Rigid board/nominal fit and local plug-body/first-turn allocations only. Pilot contact is intentional; verify plastic thread retention and pad isolation. Lower header seating, cable parts, full loom bends, service, tolerances, thermal/electrical behaviour and hardware untested.')


def main():
    report=validate();p=ROOT/'cad/generated/validation/ddsm_hat.json';p.write_text(json.dumps(report,indent=2)+'\n')
    bad=[r['check'] for r in report['checks'] if not r['ok']]
    print(f'{p.name}: {len(report["checks"])} checks, {len(bad)} failures',bad)
    return int(bool(bad))


if __name__=='__main__':raise SystemExit(main())
