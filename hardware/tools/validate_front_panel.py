"""Checks of the screwless +Y pack panel joint on the exported STEP files.

The panel hooks behind the main-shell lip and is swung shut about its top
exterior edge; two horizontal tabs close on the underside. The panel comes
off before the shell, leaving the pack seated. Swing, unhook and withdrawal are
sampled positions of the exact solids, not continuous sweeps. Not a fit, load
or creep qualification.
"""
import json
import math
import numpy as np
import datums as ref
from cad_common import box, union
from cad_front_panel import (FRONT_ID, INNER, OUTER, FACE, TOP, HALF_WIDTH, GAP, WEB, KEY_X, SWING_DEG,
                             robot, local, key_shapes, swing)
from cad_locks import SIDE_X, SIDE_BOSS_Y, SIDE_THROW, FRONT_THROW, NOSE_Y, panel_tab
from cad_hatch import pack, keeper, input_connector, balance_connector
from cad_wheels import purchased_wheel, rotation_reservation
from release_step import ROOT, bounds
from validate_liners import collision, exported_parts
from validate_step import overlap

EPS = 1e-5


def main():
    manifest, parts = exported_parts()
    shell, panel = parts['body_shell'],parts[FRONT_ID]
    checks=[]
    def empty(label,a,c):
        v=collision(a,c);checks.append(dict(check=label,overlap_mm3=v,passed=v<=EPS))
    def full(label,probe,shape):
        missing=probe.volume-overlap(probe,shape)
        checks.append(dict(check=label,missing_mm3=missing,passed=abs(missing)<=EPS))
    empty('main/panel separation',shell,panel)
    fixtures={n:s for n,s in parts.items() if n not in ('body_shell',FRONT_ID)}
    battery={'pack':pack(), 'keeper':keeper(), 'input':input_connector(),'balance':balance_connector()}
    fixtures.update(battery)
    for side in ('left','right'):
        fixtures[side+'_hub_stationary']=purchased_wheel(side,'stationary')
        fixtures[side+'_tyre_sweep']=rotation_reservation(side)
    for name,s in (('main',shell),('panel',panel)):
        for n,other in fixtures.items():empty('static '+name+'/'+n,s,other)
    frame=np.array(ref.PANEL_FRAME)
    def swung(shape,deg):return robot(swing(local(shape),deg))
    def shifted(shape,dy=0.,dz=0.,dx=0.):return shape.translate(tuple(frame[:3,0]*dx+frame[:3,1]*dy+frame[:3,2]*dz))
    def blocked(label,a,c):
        v=collision(a,c);checks.append(dict(check='negative '+label,overlap_mm3=v,passed=v>EPS))
    # No pillars or fixed wall across the service opening below the lip.
    empty('no main-shell pillars or wall below lip',robot(box(-HALF_WIDTH-.2,HALF_WIDTH+.2,-60,TOP,INNER+.05,6)),shell)
    empty('no main-shell material beside lower panel',robot(box(-HALF_WIDTH-.2,HALF_WIDTH+.2,-60,14.,-12,6)),shell)
    full('panel exterior upper band unbroken',robot(box(-HALF_WIDTH+.5,HALF_WIDTH-.5,15,TOP-.2,OUTER-.6,OUTER-.3)),panel)
    full('solid pack cover',robot(box(-52,52,-34,10,FACE-2.39,FACE-.01)),panel)
    # Bearing: closed panel inner face lies on the backed web (zero nominal gap).
    full('main bearing web behind panel',robot(box(WEB[0]+1,WEB[1]-1,19.2,TOP-1.5,INNER-.3,INNER-.05))-union([robot(k) for k in key_shapes(.21)]),shell)
    full('panel bearing face on web',robot(box(WEB[0]+1,WEB[1]-1,16,TOP-.2,INNER+.05,INNER+.3)),panel)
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
    # Release the two arms only. The pack stays seated.
    floor=parts['chassis']
    tabs=union([panel_tab(sign) for sign in (-1,1)])
    full('both tabs on panel',tabs,panel)
    released=(panel-tabs)+union([panel_tab(sign,FRONT_THROW) for sign in (-1,1)])
    fixed={'main':shell,'chassis':floor,**battery}
    # Keep both tabs depressed until the panel has moved about 4 mm at
    # the floor. Releasing the longer arms at 1 degree still catches.
    blocked('negative: early release at 1 degree',swung(panel,1.),floor)
    for deg in [0,.1,.25,*angles]:
        moving=swung(released if deg<3 else panel,deg)
        for name,stationary in fixed.items():
            empty(f'detached tab swing {deg}/{name}',moving,stationary)
    a=math.radians(SWING_DEG)
    down=-(frame[:3,1]*math.cos(a)-frame[:3,2]*math.sin(a))   # swung panel -Y
    out=frame[:3,1]*math.sin(a)+frame[:3,2]*math.cos(a)       # swung panel normal
    open_=swung(panel,SWING_DEG)
    for n,s in fixed.items():
        for step in (1,2,3,4):
            empty(f'unhook {step}mm /{n}',open_.translate(tuple(down*step)),s)
        for step in (2,5,10,20,40,60):
            empty(f'withdraw {step}mm /{n}',open_.translate(tuple(down*4+out*step)),s)
    blocked('between-sample obstruction is detected by swing samples',swung(panel,10.),swung(robot(box(-2,2,-30,-28,FACE-2,FACE)),10.))
    relieved=floor
    for sign in (-1,1):
        u,y=sign*SIDE_X,SIDE_BOSS_Y
        hook=shell & box(u-4,u+4,y-3,y+3,17,23)
        blocked(f'floor catches lifted hook {u}',hook.translate((0,0,1)),floor)
        empty(f'floor release slot {u}',box(u-sign*4.7-.45,u-sign*4.7+.45,y-2,y+2,5,22.9),floor)
        full(f'hook web {u}',box(u-1,u+1,y-2,y+2,20,24),shell)
        relieved-=box(*sorted((u-sign*(1.95+SIDE_THROW),u-sign*1.95)),y-3,y+3,19,24)
        tab=panel_tab(sign)
        blocked(f'panel tab blocks opening {sign}',swung(tab,.5),floor)
        blocked(f'panel tab blocks lateral shift {sign}',tab.translate((sign*.1,0,0)),floor)
        seat=shell & box(*sorted((sign*60.9,sign*67.1)),NOSE_Y-1,NOSE_Y+2,22,29)
        blocked(f'tail stop takes inward pull {sign}',seat.translate((0,-.1,0)),floor)
        blocked(f'tail landing takes downforce {sign}',seat.translate((0,0,-.1)),floor)
    for h in (0,.25,.5,1,2,3,4,5,10,20,30,40,50,60,65):
        empty(f'shell lowering, side springs released {h}',shell.translate((0,0,h)),relieved)
    blocked('opening swing with chassis on',swung(panel,.5),floor)
    result=dict(passed=False,passed_joint=all(c['passed'] for c in checks),
                failed=sum(not c['passed'] for c in checks),checks=checks,
                design_revision=manifest['design_revision'],
                step_sha256={p['id']:p['sha256'] for p in manifest['parts']},
                visible_panel_fasteners=0,hold_release_to_deg=3.,swing_deg=SWING_DEG,swing_sample_deg=.5,seam_mm=GAP,half_width_mm=HALF_WIDTH,
                panel_lower_edge_robot_z_mm=float(bounds(panel)[0,2]),
                limitations=['Swing, unhook and withdrawal are sampled positions; the pack remains seated.',
                             'Nominal zero-play keys and flare. PETG tolerance, elephant foot on the tongue, creep and rattle are untested.',
                             'Closure relies on the two tail floor catches; no force, fatigue or impact qualification.',
                             'Idealized 0.70 mm panel tab travel and 0.725 mm lateral tongue clearance, not elastic simulation.',
                             'Input plug allowance excludes cable bends and strain relief.',
                             'No hand or tool model. passed is always false: this is a prototype check, not a release.'])
    (ROOT/'cad/generated/validation/front_panel.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Pack cover joint checks',len(checks),'failures',result['failed'])
    for r in checks:
        if not r['passed']:print(r)
    return 0 if result['passed_joint'] else 1

if __name__=='__main__':raise SystemExit(main())
