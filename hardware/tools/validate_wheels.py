"""Nominal DDSM210 mounting, service, sweep, wiring and caster fit in robot mm."""
import json
import numpy as np
from cad_common import box, cyl, xf, hull_points
from release_step import ROOT, sha, bounds
from validate_liners import collision, exported_parts, EPS
from cad_custom import camera_envelope, caster_envelopes
from cad_hatch import pack_sweep, door_open, keeper
from cad_fixings import bolted_joints
from datums import CAMT, DECK_POSTS, CASTER_PTS, CASTER_LEGS
from params import FLOOR_Z0, FLOOR_TOP, DECK_Z, DECK_T, CASTER_MOUNT_Z, CASTER_H, ANTITIP_MOUNT_Z, ANTITIP_H
import cad_wheels as w


def nominal_ground(radius=w.WHEEL_RADIUS, rear_mount_z=CASTER_MOUNT_Z, front_mount_z=ANTITIP_MOUNT_Z):
    ground=w.AXLE_Z-radius
    return dict(ground_z=ground,rear_contact_error_mm=round(rear_mount_z-CASTER_H-ground,6),
                anti_tip_gap_mm=round(front_mount_z-ANTITIP_H-ground,6),floor_clearance_mm=FLOOR_Z0-ground)


def wheel_checks(parts):
    rows=[]
    def value(label,v,ok): rows.append(dict(check=label,value=v,passed=bool(ok)))
    def empty(label,shape,other):
        v=collision(shape,other);rows.append(dict(check=label,overlap_mm3=v,passed=v<=EPS))
    def full(label,shape,other):
        fraction=collision(shape,other)/shape.volume
        value(label,fraction,fraction>.9999)

    fixtures={**parts,**caster_envelopes(),'camera':camera_envelope(),'pack withdrawal':pack_sweep(),
              'open hatch':door_open(parts['battery_hatch'])}
    plugs={'compact':xf(box(-56,-45,-6,6,-24,-8),CAMT)}
    for d in (-1,1):
        z0,z1=sorted((-16-d*6.2,-16+d*21.75));plugs[f'full {d}']=xf(box(-65.3,-45,-3.25,3.25,z0,z1),CAMT)
    plug_paths={k:hull_points([list(np.array(tuple(v))+[0,0,h]) for v in p.vertices() for h in (0.,65.)])
                for k,p in plugs.items()}
    for side,sign in (('left',-1),('right',1)):
        mount=parts['wheel_mount_'+side];fixed=w.purchased_wheel(side,'stationary'); rotor=w.rotation_reservation(side)
        def axial(r,h,x,y,z):return w.handed(cyl(r,h,'x',(x,y,z)),side)
        for n,s in {'rotor reserve':rotor,'fixed hub + dressed cable':fixed,'mount':mount}.items():
            for k,p in fixtures.items():
                if s is not p: empty(f'{side}: {n}/{k}',s,p)
            for k,p in plugs.items():
                empty(f'{side}: {n}/seated {k} plug',s,p)
                empty(f'{side}: {n}/continuous lowering {k} plug',s,plug_paths[k])
        empty(side+' dressed cable/rotor reserve',w.dressed_lead(side),rotor)
        gap=w.dressed_lead(side).distance_to(mount)
        value(side+' cable bend to printed mount, mm',gap,gap>=1.)
        gap=w.dressed_lead(side).distance_to(parts['chassis'])
        value(side+' cable bend to chassis, mm',gap,gap>=.69)
        hub=fixed.solids()[0]
        for d in (-1,1):
            stop=w.handed(w.hub_stop(d),side)
            full(f'{side} stop {d} on print',stop,mount)
            gap=stop.distance_to(hub)
            value(f'{side} stop {d} to fixed flat, mm',gap,gap<.001)
            # A 0.02 mm downward probe closes 0.01 mm normal to each flat.
            # Require broad bearing, not just a point touching a corner.
            area=collision(stop.translate((0,0,-.02)),hub)/.01
            value(f'{side} stop {d} vertical bearing probe, mm²',area,area>17.)
            gap=stop.distance_to(rotor)
            value(f'{side} stop {d} to rotor reserve, mm',gap,gap>=.849)
        # Fit each preassembled wheel unit from outboard to its floor seats
        # with the shell, pack and decks off. Samples, not a continuous proof.
        for dx in (2.,5.,10.,20.,40.):
            for n,s in [('rotor',rotor),('fixed',fixed),('mount',mount)]:
                empty(f'{side} installation {dx} mm {n}/chassis',
                      s.translate((sign*dx,0,0)),parts['chassis'])
        for k in ('body_shell','chassis','camera','battery_deck','electronics_deck'):
            gap=rotor.distance_to(fixtures[k]);value(f'{side} reserved running clearance to {k}, mm',gap,gap>.25)
        # Proof of actual Ø2.3 pilot material, depth and full flat seat, not
        # just nominal clearance in the printed plate. Self-tappers form threads.
        # Drive on the bench with the lead straight; the dressed stem
        # crosses the top driver's path and is formed after tightening.
        bench=w.purchased_wheel(side,'vendor_straight')
        empty(side+' straight bench lead and hub/mount',bench,mount)
        for y,z in w.MOUNT_YZ:
            tag=f'{side} {y:.2f},{z:.2f}';x=w.WHEEL_MOUNT_X
            empty('vendor 6mm pilot '+tag,axial(1.14,5.98,x+.01,y,z),fixed)
            full('pilot bottom '+tag,axial(1.1,.15,x+6.04,y,z),fixed)
            # Material all around the 90-degree bearing flank, not a flat pan seat.
            def flank(radius):
                return w.handed(w.taper(x-6.4,y,z,radius,radius-.3,.3),side)
            full('mount bearing land '+tag,flank(2.15)-flank(1.86),mount)
            full('hub clamp land '+tag,axial(2.4,.25,x,y,z)-axial(1.16,.25,x,y,z),fixed)
            empty('plate screw bore '+tag,axial(1.44,w.PLATE_T,w.BACK_X,y,z),mount)
            empty('head access '+tag,axial(2.64,4.8,w.BACK_X,y,z),mount)
            # 6 mm extension stays outside; specify a slim 4 mm shaft for the
            # last 8 mm. A blunt 5 mm bit fouls the cone at the seated head.
            driver=axial(3.,80,w.KA_TOP_X-88,y,z)+axial(2.,8,w.KA_TOP_X-8,y,z)
            for n,s in [('bench bracket',mount),('hub + straight lead',bench)]:empty('hub driver '+tag+'/'+n,driver,s)
            screw=w.handed(w.hub_screw(y,z),side)
            entry=float(max(abs(bounds(screw)[:,0]))-x)
            value('KA2.5 entry including point '+tag,entry,abs(entry-5.)<.001)
            value('KA2.5 bottom clearance '+tag,6.-entry,6.-entry>=.999)
            value('KA2.5 straight shank in pilot '+tag,entry-w.KA_POINT,entry-w.KA_POINT>=1.999)
            # A screw advanced past its seated position must engage the printed cone.
            contact=collision(screw.translate((sign*.1,0,0)),mount)
            value('KA2.5 positive seat '+tag,contact,contact>.1)
            for n,s in fixtures.items():empty('installed KA2.5 '+tag+'/'+n,screw,s)
        for y in w.FOOT_Y:
            x=sign*w.FOOT_X;tag=f'{side} {y}'
            def foot(r,h,z):return cyl(r,h,at=(x,y,z))
            empty('floor clearance hole '+tag,foot(1.69,3,FLOOR_Z0),parts['chassis'])
            full('floor screw bearing '+tag,foot(3.,2.99,FLOOR_Z0)-foot(1.71,2.99,FLOOR_Z0),parts['chassis'])
            empty('mount bolt clearance '+tag,foot(1.69,9,FLOOR_TOP),mount)
            full('mount nut bearing '+tag,foot(2.7,2.99,FLOOR_TOP)-foot(2.41,2.99,FLOOR_TOP),mount)
            # Nut slides straight in from the open edge before hub installation.
            empty('nut insertion '+tag,w.handed(box(w.FOOT_X-10,w.FOOT_X+3.18,y-2.75,y+2.75,
                  FLOOR_TOP+3.,FLOOR_TOP+7.),side),mount)
            for n,s in [('mount',mount),('chassis',parts['chassis'])]:
                z=FLOOR_TOP if n=='mount' else FLOOR_TOP-1
                full('mount contact '+tag+'/'+n,foot(4.,1,z)-foot(3.,1,z),s)
            driver=foot(2.8,80,FLOOR_Z0-80)
            for n,s in {**fixtures,'wheel reserve':rotor,'fixed':fixed}.items():empty('floor driver '+tag+'/'+n,driver,s)
        for x,y in DECK_POSTS:
            if sign*x>0:
                empty(f'{side} deck driver {x},{y}/wheel',cyl(2.85,45,at=(x,y,DECK_Z+DECK_T)),rotor)
    for n,s in caster_envelopes().items():
        for target in ('chassis','caster_mount'):empty(n+'/'+target,s,parts[target])
    for x,y in CASTER_LEGS:
        empty(f'caster leg pilot {x}',cyl(1.24,5.6,at=(x,y,FLOOR_TOP)),parts['caster_mount'])
        full(f'caster thread stock {x}',cyl(3,5,at=(x,y,FLOOR_TOP))-
             cyl(1.26,5,at=(x,y,FLOOR_TOP)),parts['caster_mount'])
    for x,y in CASTER_PTS:
        empty(f'caster flange bolt clearance {x}',cyl(1.69,1.6,at=(x,y,CASTER_MOUNT_Z)),parts['caster_mount'])
        full(f'caster nut bearing {x}',cyl(3,1.6,at=(x,y,CASTER_MOUNT_Z))-
             cyl(1.71,1.6,at=(x,y,CASTER_MOUNT_Z)),parts['caster_mount'])
    # The purchased caster envelope is solid at the flange. Check its actual
    # grip separately on receipt, not against that placeholder.
    obstacles = {**parts,'open hatch':door_open(parts['battery_hatch']),'pack strap':keeper(),
                 'pack withdrawal':pack_sweep()}
    for side in ('left','right'):
        obstacles[side+' rotor'] = w.rotation_reservation(side)
        obstacles[side+' hub'] = w.purchased_wheel(side,'stationary')
    for joint,pairs in bolted_joints().items():
        for i,(bolt,nut) in enumerate(pairs):
            tip = (bounds(nut)[0,2]-bounds(bolt)[0,2] if joint=='deck'
                   else bounds(bolt)[1,2]-bounds(nut)[1,2])
            value(f'{joint} {i} beyond nut, mm',float(tip),tip>=(1. if joint=='wheel' else .35))
            for k,s in obstacles.items():
                empty(f'{joint} {i} bolt/{k}',bolt,s)
                empty(f'{joint} {i} nut/{k}',nut,s)
    ground=nominal_ground();value('loaded geometry not simulated: nominal caster contact',ground,abs(ground['rear_contact_error_mm'])<1e-6 and 1<=ground['anti_tip_gap_mm']<=2)
    return rows


def main():
    m,parts=exported_parts();rows=wheel_checks(parts);failed=sum(not r['passed'] for r in rows)
    r=dict(wheel='Waveshare DDSM210, February 2025 model',design_revision=m['design_revision'],
           step_sha256={p['id']:p['sha256'] for p in m['parts']},vendor_sha256=sha(w.VENDOR_STEP),
           checks=rows,failed=failed,passed_geometry=not failed,ground=nominal_ground(),
           datums=dict(wheel_radius_m=w.WHEEL_RADIUS/1000,track_m=2*w.WHEEL_CENTER_X/1000,axle_y_mm=w.AXLE_Y,
                       axle_z_mm=w.AXLE_Z,ground_z_mm=w.GROUND_Z,mount_face_x_mm=w.WHEEL_MOUNT_X),
           holds=['Confirm motor revision, tyre runout and loaded radius; sweep allowance 0.5 mm axial/radial is not measured.',
                  'KA2.5 × 12 from Waveshare UGV Suspension B CAD. Check actual head, 5 mm projection including point, pilot depth and retention. Smooth screw envelopes cannot qualify thread engagement or torque.',
                  '14 mm bend radius and 6.4 × 4 mm bend section are reservations, not vendor limits. Drive screws before bending the lead up. Confirm floor clearance, pigtail length, strain relief and mated extension.',
                  'Axial wheel installation sampled on bare chassis. No print, strength, fatigue, tip stability, traction, hand access, or ingress qualification.'])
    (ROOT/'cad/generated/validation/wheels.json').write_text(json.dumps(r,indent=2)+'\n')
    print('wheel checks:',len(rows),'failed:',failed,[x for x in rows if not x['passed']]);return int(bool(failed))


if __name__=='__main__': raise SystemExit(main())
