"""Checks of the screwless front panel joint on the exported STEP files.

The panel hooks behind the main-shell lip and is swung shut about its top
exterior edge; the two underside front chassis screws close the swing. It can
only be opened with the shell off the chassis. Swing, unhook and withdrawal are
sampled positions of the exact solids, not continuous sweeps. Not a fit, load
or creep qualification.
"""
import json
import math
import numpy as np
import build123d as b
import datums as ref
from cad_common import box, cyl, xf, union, hull_points
from cad_front_panel import (FRONT_ID, INNER, OUTER, TOP, HALF_WIDTH, GAP, WEB, KEY_X, SWING_DEG,
                             robot, local, key_shapes, swing)
from cad_shell import shell_bosses, bracket_bosses
from cad_custom import camera_envelope
from cad_hatch import pack
from cad_gemini import GEMINI_IDS, camera_screw
from cad_wheels import purchased_wheel, rotation_reservation
from release_step import ROOT, sha, bounds
from validate_liners import collision
from validate_step import overlap

EPS = 1e-5


def main():
    manifest = json.loads((ROOT/'cad/generated/step-manifest.json').read_text())
    parts = {}
    for p in manifest['parts']:
        assert sha(ROOT/p['file']) == p['sha256'],p['id']
        if p['source_frame']=='robot':
            parts[p['id']] = xf(b.import_step(ROOT/p['file']),np.linalg.inv(p['bed_from_source']))
    shell, panel = parts['body_shell'],parts[FRONT_ID]
    checks=[]; plugs=[]
    def empty(label,a,c,rows=checks):
        v=collision(a,c);rows.append(dict(check=label,overlap_mm3=v,passed=v<=EPS))
    def full(label,probe,shape):
        missing=probe.volume-overlap(probe,shape)
        checks.append(dict(check=label,missing_mm3=missing,passed=abs(missing)<=EPS))
    empty('main/panel separation',shell,panel)
    for group,z in ((shell_bosses(),22.),(bracket_bosses(),26.)):
        for i,(x,y) in enumerate(group[2]):
            boss = panel if i < 2 else shell
            empty(f'M3 pilot {x}/{z}',cyl(1.24,8.8,'z',(x,y,z)),boss)
            ring=cyl(3.2,8.8,'z',(x,y,z))-cyl(1.26,8.8,'z',(x,y,z))
            full(f'M3 thread stock {x}/{z}',ring,boss)
    fixtures={n:s for n,s in parts.items() if n not in ('body_shell',FRONT_ID)}
    fixtures['camera']=camera_envelope()
    fixtures['battery_wrap']=pack()
    for side in ('left','right'):
        fixtures[side+'_hub_stationary']=purchased_wheel(side,'stationary')
        fixtures[side+'_tyre_sweep']=rotation_reservation(side)
    for name,s in (('main',shell),('panel',panel)):
        for n,other in fixtures.items():empty('static '+name+'/'+n,s,other)
    cam=np.array(ref.CAMT)
    def swung(shape,deg):return robot(swing(local(shape),deg))
    def shifted(shape,dy=0.,dz=0.,dx=0.):return shape.translate(tuple(cam[:3,0]*dx+cam[:3,1]*dy+cam[:3,2]*dz))
    def blocked(label,a,c):
        v=collision(a,c);checks.append(dict(check='negative '+label,overlap_mm3=v,passed=v>EPS))
    # No free-standing nose pillars: nothing of the main shell remains in the
    # flat nose below the lip, across the complete arch-to-arch width.
    empty('no main-shell nose pillars or wall below lip',robot(box(-HALF_WIDTH-.2,HALF_WIDTH+.2,-60,TOP,INNER+.05,6)),shell)
    empty('no main-shell material beside lower panel',robot(box(-HALF_WIDTH-.2,HALF_WIDTH+.2,-60,14.,-12,6)),shell)
    full('panel exterior upper band unbroken',robot(box(-HALF_WIDTH+.5,HALF_WIDTH-.5,15,TOP-.2,OUTER-.6,OUTER-.3)),panel)
    # Bearing: closed panel inner face lies on the backed web (zero nominal gap).
    full('main bearing web behind panel',robot(box(WEB[0]+1,WEB[1]-1,19.2,TOP-1.5,INNER-.3,INNER-.05))-union([robot(k) for k in key_shapes(.21)]),shell)
    full('panel bearing face on web',robot(box(WEB[0]+1,WEB[1]-1,15,TOP-.2,INNER+.05,INNER+.3)),panel)
    # Hook: the closed panel cannot leave along its outward normal, sink, lift
    # or slide. Each negative control displaces the exported panel solid.
    blocked('hooked tongue: 0.6mm straight outward pull',shifted(panel,dz=.6),shell)
    blocked('web: 0.3mm inward push',shifted(panel,dz=-.3),shell)
    blocked('lip/keys: 0.6mm upward slide',shifted(panel,dy=.6),shell)
    blocked('keys: 0.6mm downward slide',shifted(panel,dy=-.6),shell)
    for sign in (-1,1):blocked(f'keys/sides: 0.6mm sideways {sign}',shifted(panel,dx=.6*sign),shell)
    for i,(key,x) in enumerate(zip(key_shapes(),KEY_X)):
        empty(f'key/socket {i}',robot(key),shell)
        full(f'key {i} belongs to panel',robot(key),panel)
        blocked(f'shifted key {i}',robot(key.translate((.7,0,0))),shell)
        blocked(f'radially shifted key {i}',robot(key.translate((0,-.6,0))),shell)
    without_keys=panel-union([robot(k) for k in key_shapes(.01)])
    v=collision(shifted(without_keys,dy=-.6),shell)
    checks.append(dict(check='negative control: keyless panel is NOT held against downward slide',overlap_mm3=v,passed=v<=EPS))
    # Installation swing about the top exterior edge, sampled every 0.5 degrees.
    angles=[round(a,2) for a in np.arange(.5,SWING_DEG+.01,.5)]
    for a in angles:empty(f'panel swing {a}deg/main',swung(panel,a),shell)
    # Underside chassis screw driver access. Drivers end below the chassis.
    for x,y in shell_bosses()[2][:2]:
        driver=cyl(2.5,99.9,'z',(x,y,-80))
        for n,s in {**parts}.items():empty(f'front chassis driver {x}/{n}',driver,s)
    # Bench service with the shell off the chassis: camera, arms and base screws
    # stay on the panel, cable unplugged. The panel swings open, unhooks along
    # its own (swung) plane and leaves outward.
    moving={'camera':camera_envelope(),**{n:parts[n] for n in GEMINI_IDS}}
    for x in (-22.5,22.5):moving[f'camera_screw_{x}']=camera_screw(x)
    for x,y in bracket_bosses()[2]:
        moving[f'base_screw_{x}']=cyl(2.85,2,'z',(x,y,21.2))+cyl(1.5,8,'z',(x,y,23.2))
    moving['compact_usb_plug']=robot(box(-56,-45,-6,6,-24,-8))
    for n,s in moving.items():
        empty(f'closed bench assembly {n}/main',s,shell)
        for a in angles[1::2]:
            empty(f'bench swing {a}deg {n}/body_shell',swung(s,a),shell)
    moving[FRONT_ID]=panel
    a=math.radians(SWING_DEG)
    down=-(cam[:3,1]*math.cos(a)-cam[:3,2]*math.sin(a))   # swung panel -Y
    out=cam[:3,1]*math.sin(a)+cam[:3,2]*math.cos(a)       # swung panel normal
    for n,s in moving.items():
        open_=swung(s,SWING_DEG)
        for step in (1,2,3,4):
            empty(f'bench unhook {step}mm {n}/main',open_.translate(tuple(down*step)),shell)
        for step in (2,5,10,20,40,60):
            empty(f'bench withdraw {step}mm {n}/body_shell',open_.translate(tuple(down*4+out*step)),shell)
    blocked('between-sample obstruction is detected by swing samples',swung(panel,10.),swung(robot(box(-2,2,-30,-28,-1,5)),10.))
    # With the chassis fitted, the panel's two shell bosses sit on the chassis
    # screw axes: those two underside screws retain the panel (nominal geometry).
    for x,y in shell_bosses()[2][:2]:
        full(f'front chassis screw boss on panel {x}',cyl(3.2,8.8,'z',(x,y,22.))-cyl(2.01,8.8,'z',(x,y,22.)),panel)
        blocked(f'chassis under front boss {x}',cyl(3.,1.,'z',(x,y,21.)),parts['chassis'])
    # Full-size right-angle USB-C plug envelope, both boot directions: seated,
    # and whether it could ride the swing (it is unplugged for service).
    for direction in (-1,1):
        z0,z1=sorted((-16-direction*6.2,-16+direction*21.75))
        plug=robot(box(-65.3,-45,-3.25,3.25,z0,z1))
        for n,s in (('main',shell),('panel',panel)):
            empty(f'usb plug seated direction{direction}/{n}',plug,s,plugs)
        for deg in (5.,10.,15.,20.,25.):
            empty(f'usb plug swing {deg}deg direction{direction}/main',swung(plug,deg),shell,plugs)
    # Depth field of view 90 x 65 degrees, 50 mm baseline, 5 mm lens entrance radius.
    for x in (-25.,25.):
        points=[(x+sx*(5+z),sy*(5+z*math.tan(math.radians(32.5))),z)
                for z in (0.,150.) for sx in (-1,1) for sy in (-1,1)]
        fov=robot(hull_points(points))
        for n,s in parts.items():
            empty(f'depth FOV {x}/{n}',fov,s)
    blocked=panel+robot(box(-2,2,-2,2,.8,3.2))
    probe=robot(cyl(1,4,'z',(0,0,0)))
    empty('window centre clear',probe,panel)
    checks.append(dict(check='negative blocked aperture',passed=collision(probe,blocked)>EPS))
    result=dict(passed=False,passed_joint=all(c['passed'] for c in checks),
                failed=sum(not c['passed'] for c in checks),checks=checks,
                usb_plug_checks=plugs,usb_plug_failures=sum(not c['passed'] for c in plugs),
                design_revision=manifest['design_revision'],
                step_sha256={p['id']:p['sha256'] for p in manifest['parts']},
                visible_front_fasteners=0,swing_deg=SWING_DEG,swing_sample_deg=.5,seam_mm=GAP,half_width_mm=HALF_WIDTH,
                panel_lower_edge_robot_z_mm=float(bounds(panel)[0,2]),
                limitations=['Swing, unhook and withdrawal are sampled positions of the exact solids (0.5 deg panel, 1 deg carried parts, 1-20 mm steps), not continuous sweeps.',
                             'Hook and key retention is nominal geometry: 0.2 mm key clearance, 0.15 mm hook play, zero-gap web bearing. PETG tolerance, elephant foot on the tongue, creep and rattle are untested.',
                             'Closure relies on the two front chassis screws through the panel bosses; no load or impact qualification.',
                             'The panel can only be opened with the shell off the chassis and the camera unplugged.',
                             'The full-size USB plug envelope is provisional; no cable is selected.',
                             'Depth field of view uses nominal 90 x 65 degrees, not measured optical centres.',
                             'No hand or tool model. passed is always false: this is a prototype check, not a release.'])
    (ROOT/'cad/generated/validation/front_panel.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Front panel joint checks',len(checks),'failures',result['failed'])
    print('USB plug checks',len(plugs),'failures',result['usb_plug_failures'])
    for r in checks+plugs:
        if not r['passed']:print(r)
    return 0 if result['passed_joint'] else 1

if __name__=='__main__':raise SystemExit(main())
