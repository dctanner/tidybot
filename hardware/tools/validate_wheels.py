"""Nominal DDSM210 mounting, service, sweep, wiring and caster fit in robot mm."""
import json
import numpy as np
from cad_common import box, cyl, xf, hull_points
from release_step import ROOT, sha, bounds
from validate_liners import collision, exported_parts, EPS
from cad_custom import camera_envelope, caster_envelopes
from cad_hatch import pack_sweep, input_connector, keeper
from cad_fixings import wheel_joints, caster_screws, caster_seats
from datums import CAMT, CASTER_PTS
from cad_hat_mount import ANCHORS, TOP, hardware
from cad_gemini import HOLDER_ID
from params import (MOUNT_WEB_Z, MOUNT_WEB_CHANNEL, MOUNT_WEB_T, MOUNT_PAD_W,
                    TAP_PILOT_R, TAP_D, CASTER_GRIP, CASTER_PLATE_T)
from params import FLOOR_Z0, FLOOR_TOP, CASTER_MOUNT_Z, CASTER_H, ANTITIP_MOUNT_Z, ANTITIP_H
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
              'XT60':input_connector()}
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
        # A flat, high stop on each side of the slot, not an edge touching
        # the floor. Check both mating solids over the *whole* contact patch.
        z0,z1=MOUNT_WEB_Z
        x=w.BACK_X
        for d in (-1,1):
            y0,y1=sorted((w.AXLE_Y+d*MOUNT_WEB_CHANNEL/2,
                          w.AXLE_Y+d*(MOUNT_WEB_CHANNEL/2+MOUNT_PAD_W)))
            edge=w.AXLE_Y+d*MOUNT_WEB_CHANNEL/2
            # The pads taper over 8 mm inboard. Gauge that complete wedge,
            # and measure its actual exposed face independently of the probe.
            pad=w.handed(hull_points([(u,v,z) for u,v in
                        [(x,edge),(x,edge+d*MOUNT_PAD_W),(x-8,edge+d*MOUNT_WEB_T),(x-8,edge)]
                        for z in (z0,z1)]),side)
            seat=w.handed(box(x,x+.6,y0,y1,z0,z1),side)
            tag=f'{side} brace {d:+d}'
            faces=[f for f in parts['chassis'].faces() if abs(f.center().X-sign*x)<1e-5
                   and abs(f.center().Y-(y0+y1)/2)<1e-5]
            contact=sum(f.area for f in faces)
            value(tag+' actual upright face, mm²',contact,len(faces)==1 and abs(contact-MOUNT_PAD_W*(z1-z0))<.01)
            full(tag+' integral land',pad,parts['chassis'])
            full(tag+' stationary seat',seat,mount)
            empty(tag+' no preload',pad,mount)
            probe=w.handed(box(x-.6,x,y0,y1,z0,z1),side)
            area=collision(probe,mount.translate((-sign*.05,0,0)))/.05
            value(tag+' bearing probe, mm²',area,abs(area-MOUNT_PAD_W*(z1-z0))<.01)
        lane=w.handed(box(32,x,w.AXLE_Y-MOUNT_WEB_CHANNEL/2,
                          w.AXLE_Y+MOUNT_WEB_CHANNEL/2,FLOOR_TOP+1.6,63),side)
        empty(side+' clear lead lane between braces',lane,parts['chassis'])
        # The axial insertion sweep of each lead solid is contained in
        # its extended box, including the plug at the top of the bend.
        for i,lead in enumerate(w.dressed_lead(side).solids()):
            lo,hi=bounds(lead)
            if sign>0: hi[0]+=50
            else: lo[0]-=50
            sweep=box(*np.column_stack((lo,hi)).ravel())
            gap=sweep.distance_to(parts['chassis'])
            value(f'{side} lead {i} insertion clearance, mm',gap,gap>=.69)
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
        # with the shell, pack and boards off. Samples, not a continuous proof.
        for dx in (.25,.5,1.,2.,4.,6.,8.,10.,12.,20.,40.):
            for n,s in [('rotor',rotor),('fixed',fixed),('mount',mount)]:
                empty(f'{side} installation {dx} mm {n}/chassis',
                      s.translate((sign*dx,0,0)),parts['chassis'])
        for k in ('body_shell','chassis','camera',HOLDER_ID):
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
            # Check the inboard insertion path before mounting the hub.
            empty('nut insertion '+tag,w.handed(box(w.FOOT_X-10,w.FOOT_X+3.18,y-2.75,y+2.75,
                  FLOOR_TOP+3.,FLOOR_TOP+7.),side),mount)
            for n,s in [('mount',mount),('chassis',parts['chassis'])]:
                z=FLOOR_TOP if n=='mount' else FLOOR_TOP-1
                full('mount contact '+tag+'/'+n,foot(4.,1,z)-foot(3.,1,z),s)
            driver=foot(2.8,80,FLOOR_Z0-80)
            for n,s in {**fixtures,'wheel reserve':rotor,'fixed':fixed}.items():empty('floor driver '+tag+'/'+n,driver,s)
        for x,y in ANCHORS:
            if sign*x>0:
                empty(f'{side} bracket screw approach {x},{y}/wheel',cyl(4.,45,at=(x,y,TOP)),rotor)
    for n,s in caster_envelopes().items():
        empty(n+'/chassis',s,parts['chassis'])
    for x,y in CASTER_PTS:
        empty(f'caster flange pilot {x}',cyl(TAP_PILOT_R-.01,5,at=(x,y,CASTER_MOUNT_Z)),parts['chassis'])
        full(f'caster thread stock {x}',cyl(3,4.7,at=(x,y,CASTER_MOUNT_Z))-
             cyl(TAP_PILOT_R+.01,4.7,at=(x,y,CASTER_MOUNT_Z)),parts['chassis'])
    # The purchased caster envelope is solid at the flange. Check its actual
    # grip separately on receipt, not against that placeholder.
    obstacles = {**parts,**{k:v for k,v in hardware().items() if k.startswith('pi_screw')},
                 'XT60':input_connector(),'pack strap':keeper(),
                 'pack withdrawal':pack_sweep()}
    for side in ('left','right'):
        obstacles[side+' rotor'] = w.rotation_reservation(side)
        obstacles[side+' hub'] = w.purchased_wheel(side,'stationary')
    for i,(bolt,seat) in enumerate(zip(caster_screws(),caster_seats(),strict=True)):
        tip = bounds(bolt)[1,2]-CASTER_MOUNT_Z
        value(f'caster {i} nominal entry incl lead',float(tip),4 <= tip <= 4.5)
        value(f'caster {i} tip reserve',float(CASTER_PLATE_T-tip),CASTER_PLATE_T-tip>=.3)
        empty(f'caster {i} head / metal seat',bolt,seat)
        v=collision(bolt.translate((0,0,.1)),seat)
        value(f'caster {i} countersink bears',v,v>1.)
        value(f'caster {i} washer flat to housing',float(bounds(seat)[1,2]),
              abs(bounds(seat)[1,2]-(CASTER_MOUNT_Z-CASTER_GRIP))<1e-5)
        v=collision(bolt,parts['chassis'])
        value(f'caster {i} thread-forming zone only',v,
              abs(v-np.pi*((TAP_D/2)**2-TAP_PILOT_R**2)*tip)<.001)
        for k,s in obstacles.items():
            empty(f'caster {i} metal seat/{k}',seat,s)
        for k,s in obstacles.items():
            if k != 'chassis':  # thread-forming overlap checked by the pilot and stock probes
                empty(f'caster {i} screw/{k}',bolt,s)
    for i,(bolt,nut) in enumerate(wheel_joints()):
        tip=bounds(bolt)[1,2]-bounds(nut)[1,2]
        value(f'wheel {i} beyond nut, mm',float(tip),tip>=1.)
        for k,s in obstacles.items():
            empty(f'wheel {i} bolt/{k}',bolt,s)
            empty(f'wheel {i} nut/{k}',nut,s)
    ground=nominal_ground();value('loaded geometry not simulated: nominal caster contact',ground,abs(ground['rear_contact_error_mm'])<1e-6 and 1<=ground['anti_tip_gap_mm']<=2)
    return rows


def main():
    m,parts=exported_parts();rows=wheel_checks(parts);failed=sum(not r['passed'] for r in rows)
    r=dict(wheel='Waveshare DDSM210, February 2025 model',design_revision=m['design_revision'],
           step_sha256={p['id']:p['sha256'] for p in m['parts']},vendor_sha256=sha(w.VENDOR_STEP),
           checks=rows,failed=failed,passed_geometry=not failed,ground=nominal_ground(),
           datums=dict(wheel_radius_m=w.WHEEL_RADIUS/1000,track_m=2*w.WHEEL_CENTER_X/1000,axle_y_mm=w.AXLE_Y,
                       axle_z_mm=w.AXLE_Z,ground_z_mm=w.GROUND_Z,mount_face_x_mm=w.WHEEL_MOUNT_X),
           holds=['Check the #2692 base, 1.6 mm grip and Ø6 x 2 metal seat clearance on the actual caster. Confirm screw head, pilot, lead length and retention. Small caster hardware deferred to physical fit.',
                  'Brace faces are nominal compression stops, not a load rating. Check both contacts per side and camber under a supported load; never force the mounts.',
                  'Confirm motor revision, tyre runout and loaded radius; sweep allowance 0.5 mm axial/radial is not measured.',
                  'KA2.5 × 12 from Waveshare UGV Suspension B CAD. Check actual head, 5 mm projection including point, pilot depth and retention. Smooth screw envelopes cannot qualify thread engagement or torque.',
                  '14 mm bend radius and 6.4 × 4 mm bend section are reservations, not vendor limits. Drive screws before bending the lead up. Confirm floor clearance, pigtail length, strain relief and mated extension.',
                  'Axial wheel installation sampled on bare chassis. No print, strength, fatigue, tip stability, traction, hand access, or ingress qualification.'])
    (ROOT/'cad/generated/validation/wheels.json').write_text(json.dumps(r,indent=2)+'\n')
    print('wheel checks:',len(rows),'failed:',failed,[x for x in rows if not x['passed']]);return int(bool(failed))


if __name__=='__main__': raise SystemExit(main())
