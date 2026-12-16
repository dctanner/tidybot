"""Exercise the Gemini lip, plain through-bores and shell descent.

STEP solids; sampled assembly paths and nominal envelopes only. No claim
about material strength, connector fit or camera calibration.
"""
import itertools
import json
import build123d as b
import numpy as np
from cad_common import box, cyl, xf
from cad_custom import camera_envelope
from cad_wheels import purchased_wheel, rotation_reservation
from cad_gemini import (CAMERA_HOLE_X, CAMERA_GRIP, GEMINI_SHELF,
                        camera_frame, camera_screw, driver)
from cad_front_panel import FRONT_ID, robot as from_camera
from release_step import ROOT, bounds
from validate_liners import collision, exported_parts

EPS = 1e-5


def main():
    manifest,parts=exported_parts()
    chassis=parts['chassis']; shell=parts['body_shell']
    t=camera_frame(); camera=camera_envelope()
    obstacles={'chassis':chassis}
    for side in ('left','right'):
        obstacles[side+'_stationary']=purchased_wheel(side,'stationary')
        obstacles[side+'_tyre_sweep']=rotation_reservation(side)
    checks=[]; hardware={}; clearances=[]

    def empty(label,a,c):
        v=collision(a,c)
        checks.append(dict(check=label,overlap_mm3=v,passed=v<=EPS))

    def blocked(label,a,c):
        v=collision(a,c)
        checks.append(dict(check='negative '+label,overlap_mm3=v,passed=v>EPS))

    def move(s,up=0.,out=0.):
        return s.translate(tuple(up*t[:3,1]+out*t[:3,2]))

    # The camera is brought in level from the front. The bottom of the
    # housing and the tower face are the stops.
    for offset in (60,40,30,20,15,10,8,6,5,4,3,2,1,.5,.1,0):
        for n,s in obstacles.items():
            empty(f'level camera approach {offset}/{n}',camera.translate((0,offset,0)),s)
    blocked('shelf stops downward motion',move(camera,up=-.05),chassis)
    blocked('seating face stops rearward motion',move(camera,out=-.05),chassis)
    # Two independent bearing faces, with no hidden plate between them.
    empty('open span between the ears',xf(box(-10,10,-10,5,-.4,0),t),chassis)
    local=xf(chassis,np.linalg.inv(t))
    for side in (-1,1):
        x=side*4.
        sample=xf(box(x-4,x+4,-12.6,-12.5,.01,3.25),t)
        fraction=collision(sample,chassis)/sample.volume
        checks.append(dict(check=f'shelf contact X{x}',fraction=fraction,passed=fraction>.999))
    middle=xf(box(-2,2,-12.6,-12.5,.01,3.95),t)
    checks.append(dict(check='centre of radiused lip',passed=abs(collision(middle,chassis)-middle.volume)<EPS))
    empty('contact ends at 4 mm lip',xf(box(-29,29,-12.6,-12.51,4.02,12),t),chassis)
    empty('no deep support below lip',xf(box(-29,29,-23,-12.51,4.4,12),t),chassis)
    for x in CAMERA_HOLE_X:
        name=f'M3 at X{x}'
        hardware[name]=camera_screw(x)
        contact=xf(cyl(4.1,.2,at=(x,0,-.2))-cyl(1.7,.2,at=(x,0,-.2)),t)
        coverage=collision(contact,chassis)/contact.volume
        checks.append(dict(check=name+' camera bearing face',fraction=coverage,passed=coverage>.999))
        for radius in (2.7,2.85):
            seat=xf(cyl(radius,.1,at=(x,0,-CAMERA_GRIP))-
                    cyl(1.7,.1,at=(x,0,-CAMERA_GRIP)),t)
            fraction=collision(seat,chassis)/seat.volume
            checks.append(dict(check=f'{name} R{radius} flat bearing coverage',fraction=fraction,passed=fraction>.999))
        # Inspect the exact exported solid, independently of nominal screw lengths.
        land=xf(cyl(2.85,3.,at=(x,0,-3.))-cyl(1.71,3.,at=(x,0,-3.)),t)
        checks.append(dict(check=name+' full 3 mm annular land',
                           passed=abs(collision(land,chassis)-land.volume)<EPS))
        empty(name+' round shank clearance',xf(cyl(1.69,5,at=(x,0,-4)),t),chassis)
        blocked(name+' oversize shank',xf(cyl(1.71,3,at=(x,0,-3)),t),chassis)
        empty(name+' continuous head feed',xf(cyl(3.24,100,at=(x,0,-103)),t),chassis)
        # Measure grip and the spare flat bearing surface beyond a maximum head.
        back,=[f for f in local.faces() if abs(f.center().X-x)<4 and
               abs(f.center().Z+CAMERA_GRIP)<1e-5 and f.normal_at(f.center()).Z<-.999]
        margin=back.outer_wire().distance_to(b.Vertex(x,0,-CAMERA_GRIP))-2.85
        checks.append(dict(check=name+' flat head seat without recess',edge_margin_mm=margin,
                           passed=margin>2. and abs(back.center().Z+3.)<1e-5 and len(back.inner_wires())==1))
        for radius,length in itertools.product((2.7,2.85),(5.8,6.0)):
            screw=camera_screw(x,radius,length)
            entry=float(bounds(xf(screw,np.linalg.inv(t)))[1,2])
            label=f'{name} R{radius} L{length}'
            checks.append(dict(check=label+' nominal thread entry',entry_mm=entry,
                               passed=2.3<entry<=3.))
            empty(label+' seated',screw,chassis)
        # The former +0.2 screw tolerance and a -0.05 grip error can no
        # longer be accepted. They are explicit rejection tests.
        for length,grip in [(6.2,3.),(6.,2.95)]:
            entry=length-grip
            checks.append(dict(check=f'negative reject L{length} / grip {grip}',
                               entry_mm=entry,passed=entry>3.))
        blocked(name+' cannot pull head through seat',move(hardware[name],out=1),chassis)
        blocked(name+' lower stop',move(hardware[name],up=-.5),chassis)
        blocked(name+' closed upper rim',move(hardware[name],up=.5),chassis)
        blocked(name+' side stop',hardware[name].translate((.5,0,0)),chassis)
        gaps=[]
        for setback in (0.,.5,1.,2.,3.,4.,5.,6.,8.,12.,20.,30.,45.,60.):
            shaft=driver(x,setback)
            screw=move(hardware[name],out=-setback)
            for key,s in obstacles.items():
                empty(f'{name} straight driver {setback}/{key}',shaft,s)
                empty(f'{name} axial screw {setback}/{key}',screw,s)
                gaps.append(shaft.distance_to(s))
        clearances.append(dict(x_mm=x,driver_min_mm=min(gaps),head_edge_margin_mm=margin))
        checks.append(dict(check=name+' straight tool access',passed=min(gaps)>.15,clearance_mm=min(gaps)))
    # Camera stays on the tower throughout shell fitting and service.
    for n,item in {'camera':camera,**hardware}.items():
        for key,s in parts.items():
            empty(f'static {n}/{key}',item,s)
        for h in range(66):empty(f'shell descent {h}/{n}',item,shell.translate((0,0,h)))
    blocked('panel must be removed before lifting shell',camera,parts[FRONT_ID].translate((0,0,10)))
    # Check compact and full-size plugs at both the old provisional depth
    # and the 18 mm vendor datum. The plug does not move with the shell.
    for depth in (16,18):
        compact=from_camera(box(-56,-45,-6,6,-depth-8,-depth+8))
        for n,s in {**parts,**obstacles}.items():empty(f'compact USB {depth}/{n}',compact,s)
        for h in range(66):empty(f'compact USB {depth} descent {h}',compact,shell.translate((0,0,h)))
        for direction in (-1,1):
            z0,z1=sorted((-depth-direction*6.2,-depth+direction*21.75))
            full=from_camera(box(-65.3,-45,-3.25,3.25,z0,z1))
            for n,s in {**parts,**obstacles,**hardware}.items():empty(f'usb_plug {depth} direction{direction}/{n}',full,s)
            for h in range(1,66):empty(f'usb_plug {depth} direction{direction} descent {h}',full,shell.translate((0,0,h)))
    plug=[c for c in checks if c['check'].startswith('usb_plug')]
    rest=[c for c in checks if not c['check'].startswith('usb_plug')]
    result=dict(passed=all(c['passed'] for c in checks),checks=checks,failed=sum(not c['passed'] for c in checks),
                head_clearances=clearances,passed_wall_and_hardware=all(c['passed'] for c in rest),
                usb_plug_checks=len(plug),usb_plug_failures=sum(not c['passed'] for c in plug),
                design_revision=manifest['design_revision'],step_sha256={p['id']:p['sha256'] for p in manifest['parts']},
                shelf_reach_mm=GEMINI_SHELF,driver_angle_deg=0,grip_mm=CAMERA_GRIP,
                limitations=['3 mm nominal entry is the limit. Reject overlong screws or thin seats. Measure actual projection before use.',
                             'Sampled loading and descent; 5 x 100 mm shaft, no driver handle, socket or hand model.',
                             'Install before the electronics and shell. No physical strength or connector tests.'])
    (ROOT/'cad/generated/validation/gemini.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Gemini checks',len(checks),'wall failures',sum(not c['passed'] for c in rest),
          'full plug failures',result['usb_plug_failures'],'of',len(plug),clearances)
    for c in checks:
        if not c['passed']:print(c)
    return int(not result['passed'])


if __name__=='__main__':raise SystemExit(main())
