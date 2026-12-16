"""Reload STEP in robot coordinates. Screen hinge installation, flap swing and pack access."""
import json
import numpy as np,build123d as b
from cad_common import box,cyl,xf
from release_step import ROOT,MANIFEST,bounds,sha
from validate_step import overlap
from cad_custom import camera_envelope,caster_envelopes
from cad_wheels import purchased_wheel, rotation_reservation
from panel_envelopes import volumes
from params import DECK_Z, PI_STACK_X, PI_STACK_Y, PI_POST_HEIGHT

def fixtures():
    m=json.loads(MANIFEST.read_text()); f={}
    for p in m['parts']:
        if p['source_frame']!='robot':continue
        path=ROOT/p['file'];assert sha(path)==p['sha256'];f[p['id']]=xf(b.import_step(path),np.linalg.inv(p['bed_from_source']))
    f.update(camera=camera_envelope(),**caster_envelopes(),**volumes());f['pack_service']=H.pack_sweep()
    for side in ('left','right'):
        f['hub_sweep_'+side]=rotation_reservation(side)
        f['hub_stationary_'+side]=purchased_wheel(side,'stationary')
    # Pi, lower HAT and boots follow the common stack datum. Upper board,
    # combs and mated plugs are screened in validate_ddsm_hat.
    dz=DECK_Z-74
    for n,x0,x1,y0,y1,z0,z1 in [('Pi 5',-51.95,36.55,-79.64,-22,78.55,97.53),('HAT',-51.52,13.65,-78.60,-20.98,92.40,113.56),('Pi USB plugs',36.5,58.,-57.7,-22.2,80.5,96.5),('HAT XT60 plug',11.5,32.7,-70.3,-54.4,99.45,107.55)]:
        shift = dz + (PI_POST_HEIGHT-18 if n in ('HAT','HAT XT60 plug') else 0)
        f[n]=box(x0+PI_STACK_X,x1+PI_STACK_X,y0+PI_STACK_Y,y1+PI_STACK_Y,z0+shift,z1+shift)
    return f,m
import cad_hatch as H
from datums import LIFT
from params import GROUND,SHELL_Y0,SHELL_Y1,SHELL_W,ROOF_REAR,ROOF_FRONT,SHELL_ZB
BASE='36034ce7deffff99330efef01db4ff42149d9ffc'
# Archived reference from the published hatch report. The private commit
# and its pre-compact guide do not exist in the public repository.
ORIGINAL_HEIGHT = 132.1630719880678
def main():
    f,m=fixtures();del f['pack_service'];door=f.pop('battery_hatch');tray=f.pop('battery_deck');shell=f['body_shell'];rows=[]
    def vol(a,b):
        aa,bb=bounds(a),bounds(b);return 0. if np.any(aa[1]<bb[0]) or np.any(bb[1]<aa[0]) else float(overlap(a,b))
    def clear(n,a,b):
        v=vol(a,b);rows.append(dict(check=n,overlap_mm3=round(v,6),ok=v<1e-5))
    def check(n,k):rows.append(dict(check=n,ok=bool(k)))
    pack=H.pack()
    # Remove only the actual compliant features for their respective motion
    # gauges. The rest of each part comes from the released STEP.
    rigid, base = door, tray
    for side in (-1,1):
        latch, ear = H.catch(side), H.ear(side)
        check(f'released catch matches gauge {side}',abs(vol(door,latch)-latch.volume)<1e-5)
        check(f'released ear matches gauge {side}',abs(vol(tray,ear)-ear.volume)<1e-5)
        rigid, base = rigid-latch, base-ear
    face=H.face_profile(-55.1,55.1,H.FLOOR_Z0,H.DOOR_TOP,2.,H.DOOR_FACE,H.DOOR_IN)
    check('unbroken face across entire hatch',abs(vol(door,face)-face.volume)<1e-5)
    released=rigid+H.catch(-1,H.DROP)+H.catch(1,H.DROP)
    # Require solid wall across the entire former inlet, not just its centre.
    # The edge of this footprint reaches the corner blend, not a flat slab.
    from cad_shell import envelopes
    outer,inner,_=envelopes()
    wall=cyl(4.1,8,'y',(-59,H.EDGE_Y-2,84))
    check('continuous left rear wall',abs(vol(wall,shell)-vol(wall,outer-inner))<1e-5)
    sx,sz=H.ROCKER_XZ
    rocker=cyl(10.1,8,'y',(sx,-88,sz))
    tab=box(sx-1.1,sx+1.1,-88,-80,sz-11,sz-9.5)
    clear('20.2 mm round rocker gauge through shell',rocker,shell)
    check('negative: 20.3 mm oversize gauge contacts shell',vol(cyl(10.15,8,'y',(sx,-88,sz)),shell)>1)
    clear('six o’clock anti-rotation key passes',tab,shell)
    check('negative: key at twelve o’clock hits wall',vol(tab.translate((0,0,20.4)),shell)>.25)
    check('negative: former square corners now solid',vol(box(sx+8,sx+9.5,-88,-80,sz+8,sz+9.5),shell)>2)
    check('negative: offset rocker contacts jamb',vol(rocker.translate((1,0,0)),shell)>1)
    for name,reserve in volumes().items():
        for k in ('Pi 5','HAT','Pi USB plugs','HAT XT60 plug','electronics_deck','chassis'):
            clear(name+'/'+k,reserve,f[k])
    clear('open U extends through the entire original shell rim',box(-55.8,55.8,-87,-79,18,58.8),shell)
    clear('U ceiling clears pack top through wall thickness',box(-50.5,50.5,-87,-79,58,60.4),shell)
    check('negative: notch shifted sideways reaches original jamb',vol(box(56.6,58.4,-87,-79,24,54),shell)>20)
    clear('relaxed detents fit pockets',tray,door);check('pack seated on tray',pack.distance_to(tray)<1e-5)
    for x in (-1,1):check('pack has side stop '+str(x),vol(pack.translate((x*2,0,0)),tray)>1)
    # Press the hinge onto the bare shelf, bottom tilted out to keep the
    # detents disengaged. The shell must be off for the ears to spread.
    fit_angle=-25.
    fitting=H.door_open(door,fit_angle)
    spread=base+H.ear(-1,H.SPREAD)+H.ear(1,H.SPREAD)
    for i in range(25):
        mm=i/4
        candidate=fitting.translate((0,-mm,0))
        clear(f'push-fit at {mm} mm with ears spread',candidate,spread)
    clear('free approach to hinge',fitting.translate((0,-6,0)),tray)
    engagement=H.PEG_L-(H.EAR_X-H.JOURNAL_X)
    check('at least 1.5 mm axial engagement per pivot',engagement>=1.5)
    for sign in (-1,1):
        peg=H.pivot(sign)
        check(f'integral pivot {sign}',abs(vol(peg,tray)-peg.volume)<1e-5)
        check(f'negative: pivot resists straight pull {sign}',vol(peg,fitting.translate((0,-2,0)))>1.)
        for offset in (0.,.45,.9,1.35,H.SPREAD):
            clear(f'ear {sign} returns into bearing at {offset} mm',H.ear(sign,offset),fitting)
        check(f'negative: jamb blocks splay {sign}',vol(H.ear(sign,engagement),shell)>1.)
        check(f'lower detent retains flap {sign}',vol(H.door_open(H.catch(sign),-5),tray)>.5)
        x=sign*32
        pull=box(x-9,x+9,H.DOOR_IN+.1,H.DOOR_IN+8,12,27)
        for n,b in {**f,'cover':door,'tray':tray}.items():
            clear(f'lower edge grip gauge {sign}/'+n,pull,b)
        check(f'negative: gauge catches lower lip {sign}',vol(pull.translate((0,-1,0)),door)>10)
    # Hinge stays engaged. Only the two hidden lower catches can yield as
    # they ride over the lips. Require completely relaxed travel past 10°.
    checks=[]; gaps=[]
    fixtures_in_use={**f,'pack':pack,'keeper':H.keeper()}
    for deg in [0,-.5,-1,-1.5,*range(-2,-11,-1),*range(-12,int(H.OPEN_DEG)-1,-2)]:
        d=H.door_open(door,deg)
        for n,b in fixtures_in_use.items():clear(f'swing {deg}/{n}',d,b)
        gaps.append(d.distance_to(f['S1 external rocker sweep']))
        checks.append([deg,round(vol(d,tray),6)])
        if deg>=-10:
            clear(f'rigid hinge and face {deg}',H.door_open(rigid,deg),tray)
            flex=H.door_open(released,deg)
            for n,b in {'tray':tray,**fixtures_in_use}.items():
                clear(f'deflected catches {deg}/{n}',flex,b)
        if deg<=-10:clear(f'free swing {deg}',d,tray)
    check('flap clears rocker throughout travel by at least 1 mm',min(gaps)>=1.)
    opened=H.door_open(door)
    check('open flap clearance to wrapped pack',opened.distance_to(H.pack_sweep())>.35)
    w=H.keeper()
    for n,b in {**f,'tray':tray,'pack':pack}.items():clear('keeper/'+n,w,b)
    for sign in (-1,1):
        check(f'pad captures keeper {sign}',vol(w.translate((0,sign*3,0)),tray)>1)
    f['keeper']=w
    travel=H.pack_sweep();paths={'flat pack plus wrap pulled aft':travel,'oriented XT60 pair brought out first':box(-27,15,-150,-63.4,37.5,54.),'capped balance lead':box(19,38,-150,-63.4,38,46)}
    for n,a in paths.items():
        for k,b in {**f,'operating tray':tray,'attached open flap':opened}.items():clear(n+'/'+k,a,b)
    check('negative: closed door blocks exit',vol(door,travel)>10)
    oldheight=ORIGINAL_HEIGHT;htop=bounds(shell)[1,2]-GROUND
    j=dict(check_count=len(rows),failures=[r for r in rows if not r['ok']],passed_geometry=all(r['ok'] for r in rows),physical_release=False,units='mm',v1_commit=BASE,step_sha256={p['id']:p['sha256'] for p in m['parts']},
      v1_shell_top_above_ground_mm=oldheight,compact_shell_top_above_ground_mm=round(htop,3),shell_height_reduction_mm=round(oldheight-htop,3),shell_width_mm=SHELL_W,rear_wall_y_mm=SHELL_Y0,nose_roof_y_mm=SHELL_Y1,rear_roof_reference_mm=ROOF_REAR,nose_roof_reference_mm=ROOF_FRONT,shoulder_lift_axis_mm=LIFT.tolist(),
      hinge_axis='robot X',hinge_center_mm=H.PIN,door_open_deg=H.OPEN_DEG,fit_angle_deg=fit_angle,
      pack_section_mm=[100,21],opening_mm=[H.AP_W,H.AP_H],open_through_bottom=True,
      door_skin_and_tabs_bounds_mm=bounds(door).tolist(),ear_spread_screen_mm=H.SPREAD,
      pivot_engagement_mm=round(engagement,3),catch_deflection_screen_mm=H.DROP,
      open_flap_to_pack_sweep_mm=round(opened.distance_to(travel),3),
      relaxed_snap_interference_by_angle_deg_mm3=checks,min_hatch_to_rocker_mm=round(min(gaps),3),
      scope='Sampled push-on hinge fit, ideal ear and catch flex, swing and service with flap attached. No proof of elastic recovery, life, force or hand access.',checks=rows)
    (ROOT/'cad/generated/validation/hatch.json').write_text(json.dumps(j,indent=2)+'\n');print(j['check_count'],len(j['failures']),j['failures'][:15],flush=True);return int(not j['passed_geometry'])
if __name__=='__main__':raise SystemExit(main())
