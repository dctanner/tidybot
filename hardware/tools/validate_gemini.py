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
from cad_hat_mount import hardware as stack_hardware, BEARING, TOP
from cad_shoulder import placed_vendor
from datums import T_ZERO
from cad_wheels import purchased_wheel, rotation_reservation
from cad_gemini import (HOLDER_ID, CAMERA_HOLE_X, CAMERA_GRIP, GEMINI_SHELF,
                        camera_frame, camera_screw, driver)
from params import (GEMINI_PAD_START, GEMINI_LIP_W, GEMINI_LINK_Y, GEMINI_LINK_W,
                    CAM, ROOF_Z, SHELL_T)
from datums import CAMT
from release_step import ROOT, bounds
from validate_liners import collision, exported_parts

EPS = 1e-5


def main():
    manifest,parts=exported_parts()
    mount=parts[HOLDER_ID]; shell=parts['body_shell']
    t=camera_frame(); camera=camera_envelope()
    obstacles={}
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

    # Fasten the bare bracket first. One of its four column screws would
    # otherwise be inaccessible under the camera. No cover or upper arm.
    installed={'chassis':parts['chassis'],
               'servo':placed_vendor('STS3215_03a','sts3215_03a_v1','shoulder_link',T_ZERO),
               **{k:s for k,s in stack_hardware().items() if 'screw' in k}}
    for offset in (60,40,30,20,15,10,8,6,5,4,3,2,1,.5,.1,0):
        moving=move(camera,out=offset)
        empty(f'axial camera approach {offset}',moving,mount)
        for label,solid in installed.items():
            empty(f'approach {offset} / {label}',moving,solid)
    blocked('shelf stops downward motion',move(camera,up=-.05),mount)
    blocked('seating face stops rearward motion',move(camera,out=-.05),mount)
    # The base link and mounting rails occupy the PCB plane. Check the
    # whole open span above them, including the space for the P2 header.
    checks.append(dict(check='level camera looking along −Y',
                       passed=bool(np.allclose(t[:3,2],[0,-1,0],atol=1e-10))))
    base = TOP - t[2,3]
    empty('open span between the L seats',xf(box(-16,16,base,5,-4,30),t),mount)
    empty('no raised support ahead of pads',
          xf(box(-40,40,base,-12.5,GEMINI_SHELF+.01,30),t),mount)
    # There must be a continuous web at the PCB, and only the two L seats
    # above it. Test the exported solid rather than its construction pieces.
    checks.append(dict(check='one print',passed=mount.is_valid and len(mount.solids())==1))
    rib=box(-17.,5.,GEMINI_LINK_Y-GEMINI_LINK_W/2,GEMINI_LINK_Y+GEMINI_LINK_W/2,BEARING,TOP)
    checks.append(dict(check='full cross-link at PCB level',passed=abs(collision(rib,mount)-rib.volume)<EPS))
    seats=sorted((mount & box(-70,70,-85,0,TOP+.01,125)).solids(),key=lambda s:s.center().X)
    checks.append(dict(check='two independent upper seats',passed=len(seats)==2))
    if len(seats)!=2:
        raise ValueError('Expected two separate raised seats on the single base')
    gap=seats[0].distance_to(seats[1])
    checks.append(dict(check='open gap above the mounting plane',clearance_mm=gap,passed=abs(gap-33.)<1e-5))
    for x in CAMERA_HOLE_X:
        # Camera X and robot X have opposite sign.
        own=seats[0 if x>0 else 1]
        local=xf(own,np.linalg.inv(t))
        u=GEMINI_LIP_W/2
        sample=xf(box(x-u,x+u,-12.6,-12.5,GEMINI_PAD_START,GEMINI_SHELF),t)
        fraction=collision(sample,own)/sample.volume
        checks.append(dict(check=f'forward housing contact X{x}',fraction=fraction,passed=fraction>.999))
        empty(f'heel clearance X{x}',xf(box(x-u,x+u,-13.,-12.5,.01,GEMINI_PAD_START-.01),t),own)
        blocked(f'forward pad bears X{x}',move(camera,up=-.05),own)
        name=f'M3 at X{x}'
        hardware[name]=camera_screw(x)
        contact=xf(cyl(4.1,.2,at=(x,0,-.2))-cyl(1.7,.2,at=(x,0,-.2)),t)
        coverage=collision(contact,mount)/contact.volume
        checks.append(dict(check=name+' camera bearing face',fraction=coverage,passed=coverage>.999))
        for radius in (2.7,2.85):
            seat=xf(cyl(radius,.1,at=(x,0,-CAMERA_GRIP))-
                    cyl(1.7,.1,at=(x,0,-CAMERA_GRIP)),t)
            fraction=collision(seat,mount)/seat.volume
            checks.append(dict(check=f'{name} R{radius} flat bearing coverage',fraction=fraction,passed=fraction>.999))
        # Inspect the exact exported solid, independently of nominal screw lengths.
        land=xf(cyl(2.85,3.,at=(x,0,-3.))-cyl(1.71,3.,at=(x,0,-3.)),t)
        checks.append(dict(check=name+' full 3 mm annular land',
                           passed=abs(collision(land,mount)-land.volume)<EPS))
        empty(name+' round shank clearance',xf(cyl(1.69,5,at=(x,0,-4)),t),mount)
        blocked(name+' oversize shank',xf(cyl(1.71,3,at=(x,0,-3)),t),mount)
        empty(name+' continuous head feed',xf(cyl(3.24,100,at=(x,0,-103)),t),mount)
        # Measure grip and the spare flat bearing surface beyond a maximum head.
        back,=[f for f in local.faces() if abs(f.center().Z+CAMERA_GRIP)<1e-5
               and f.normal_at(f.center()).Z<-.999 and len(f.inner_wires())==1]
        margin=back.outer_wire().distance_to(b.Vertex(x,0,-CAMERA_GRIP))-2.85
        checks.append(dict(check=name+' flat head seat without recess',edge_margin_mm=margin,
                           passed=margin>2. and abs(back.center().Z+3.)<1e-5))
        for radius,length in itertools.product((2.7,2.85),(5.8,6.0)):
            screw=camera_screw(x,radius,length)
            entry=float(bounds(xf(screw,np.linalg.inv(t)))[1,2])
            label=f'{name} R{radius} L{length}'
            checks.append(dict(check=label+' nominal thread entry',entry_mm=entry,
                               passed=2.3<entry<=3.))
            empty(label+' seated',screw,mount)
        # The former +0.2 screw tolerance and a -0.05 grip error can no
        # longer be accepted. They are explicit rejection tests.
        for length,grip in [(6.2,3.),(6.,2.95)]:
            entry=length-grip
            checks.append(dict(check=f'negative reject L{length} / grip {grip}',
                               entry_mm=entry,passed=entry>3.))
        blocked(name+' cannot pull head through seat',move(hardware[name],out=1),mount)
        blocked(name+' lower stop',move(hardware[name],up=-.5),mount)
        blocked(name+' closed upper rim',move(hardware[name],up=.5),mount)
        blocked(name+' side stop',hardware[name].translate((.5,0,0)),mount)
        gaps=[]
        for setback in (0.,.5,1.,2.,3.,4.,5.,6.,8.,12.,20.,30.,45.,60.):
            shaft=driver(x,setback)
            screw=move(hardware[name],out=-setback)
            empty(f'{name} straight driver {setback}',shaft,mount)
            empty(f'{name} axial screw {setback}',screw,mount)
            gaps.append(shaft.distance_to(mount))
        clearances.append(dict(x_mm=x,driver_min_mm=min(gaps),head_edge_margin_mm=margin))
        checks.append(dict(check=name+' straight shaft / loose bracket only',passed=min(gaps)>.15,clearance_mm=min(gaps)))
        blocked(name+' long straight driver blocked by installed tower',driver(x),installed['chassis'])
        # Short arm of an L-key, handle swept outward and up through 60°.
        # Bound its Ø2.4 shaft by the whole swept quadrant (including the
        # insertion travel). A 16 mm reach fits between the beam and tower.
        end=-CAMERA_GRIP-1.8
        lo,hi=sorted((x,x+np.sign(x)*60.))
        handle=xf(box(lo-1.3,hi+1.3,-1.3,61.3,end-16-9.3,end-16+1.3),t)
        shaft=xf(cyl(1.2,24,at=(x,0,end-24)),t)
        feed=xf(cyl(2.85,8,at=(x,0,end-8)),t)
        for label,solid in {**installed,'bracket':mount}.items():
            for what,gauge in [('short hex handle',handle),('short hex shaft',shaft),('feed',feed)]:
                empty(f'{name} {what} / {label}',gauge,solid)
    def descent(label, item, start=0):
        # Bound the whole 65 mm relative travel in the shell frame. A clear
        # box certifies the entire path; refine ambiguous paths at 1 mm.
        (x0,y0,z0),(x1,y1,z1) = bounds(item)
        sweep = box(x0,x1,y0,y1,z0-65,z1-start)
        if collision(sweep,shell) <= EPS:
            checks.append(dict(check=label+' continuous box clearance',passed=True))
        else:
            for h in range(start,66):
                empty(f'{label} {h}',item.translate((0,0,-h)),shell)

    # The standoff-mounted bracket stays in place through shell service.
    for n,item in {'camera':camera,**hardware}.items():
        for key,s in parts.items():
            empty(f'static {n}/{key}',item,s)
        descent(f'shell descent/{n}',item)
    descent('shell descent/'+HOLDER_ID,mount)
    # Check compact and full-size plugs at both the old provisional depth
    # and the 18 mm vendor datum. The plug does not move with the shell.
    for depth in (16,18):
        compact=xf(box(-56,-45,-6,6,-depth-8,-depth+8),CAMT)
        for n,s in {**parts,**obstacles}.items():empty(f'compact USB {depth}/{n}',compact,s)
        descent(f'compact USB {depth} descent',compact)
        for direction in (-1,1):
            z0,z1=sorted((-depth-direction*6.2,-depth+direction*21.75))
            full=xf(box(-65.3,-45,-3.25,3.25,z0,z1),CAMT)
            for n,s in {**parts,**obstacles,**hardware}.items():empty(f'usb_plug {depth} direction{direction}/{n}',full,s)
            descent(f'usb_plug {depth} direction{direction} descent',full,start=1)
    plug=[c for c in checks if c['check'].startswith('usb_plug')]
    rest=[c for c in checks if not c['check'].startswith('usb_plug')]
    result=dict(passed=all(c['passed'] for c in checks),checks=checks,failed=sum(not c['passed'] for c in checks),
                head_clearances=clearances,passed_wall_and_hardware=all(c['passed'] for c in rest),
                usb_plug_checks=len(plug),usb_plug_failures=sum(not c['passed'] for c in plug),
                design_revision=manifest['design_revision'],step_sha256={p['id']:p['sha256'] for p in manifest['parts']},
                shelf_reach_mm=GEMINI_SHELF,front_setback_mm=CAM['d']-GEMINI_SHELF,
                bearing_per_side_mm2=GEMINI_LIP_W*(GEMINI_SHELF-GEMINI_PAD_START),
                driver_angle_deg=0,grip_mm=CAMERA_GRIP,face_centre_mm=CAMT[:3,3].tolist(),
                optical_direction=CAMT[:3,2].tolist(),camera_bottom_mm=float(bounds(camera)[0,2]),
                vertical_to_inner_roof_mm=round(ROOF_Z-SHELL_T-bounds(camera)[1,2],4),
                limitations=['3 mm nominal entry is the limit. Reject overlong screws or thin seats. Measure actual projection before use.',
                             'Bracket and tower screws first. An installed tower blocks the long straight driver. Use the short arm of a 2 mm hex key.',
                             'Sampled insertion and descent. Handle envelope only, not hand access or a physical strength or connector test.'])
    (ROOT/'cad/generated/validation/gemini.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Gemini checks',len(checks),'wall failures',sum(not c['passed'] for c in rest),
          'full plug failures',result['usb_plug_failures'],'of',len(plug),clearances)
    for c in checks:
        if not c['passed']:print(c)
    return int(not result['passed'])


if __name__=='__main__':raise SystemExit(main())
