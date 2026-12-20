"""Static checks on the two L seats and the five top and four bottom screws."""
import json
from math import pi

from cad_common import cyl
from cad_custom import camera_envelope, caster_envelopes
from cad_gemini import HOLDER_ID
from cad_fixings import caster_screws
from cad_hat_mount import (ANCHORS, TIE, BEARING, TOP, bottom_fixing,
                           TIE_DRILL, HEAD_R, CLEAR_R, HEAD_H,
                           SCREW_L, STUD_L, FEMALE_DEPTH, hardware, HAT_SEAT,
                           TOWER_SEAT, HEAD_POCKET_R, PI_LAND)
from cad_pi5 import DDSM_FACE, PI_SEAT, PI_STEP_TOP, PI_STEP_BOTTOM
from params import TAP_D, TAP_L, TAP_PILOT_R, TAP_HEAD_R, M3_CLEAR_R
from release_step import ROOT
from validate_liners import exported_parts, collision, EPS


def check_bracket(parts):
    chassis = parts['chassis']
    bracket = parts[HOLDER_ID]
    caster = caster_envelopes()['rear_caster']
    bought = hardware()
    rows=[]
    def check(name, ok, **detail):
        rows.append(dict(check=name, passed=bool(ok), **detail))
    def clear(name, a, b):
        v=collision(a,b)
        check(name, v<EPS, overlap_mm3=v)
    def full(name, stock, gauge):
        frac=collision(stock,gauge)/gauge.volume
        check(name, frac>.999, bearing_fraction=frac)
    check('single connected Gemini holder',bracket.is_valid and len(bracket.solids())==1)
    check('no dedicated towers or printed spacers',not any(k.startswith('pcb_spacer') for k in parts))
    screws=[s for name,s in bought.items() if name.startswith(('stack_screw','pi_screw'))]
    check('eight M2.5 x 6 fasteners',len(screws)==8 and
          all(abs(s.bounding_box().size.Z-HEAD_H-6.)<1e-5 for s in screws))
    check('tower 3 x 8 head included',abs(bought['tower_screw'].bounding_box().size.Z-8)<EPS)
    for i,(x,y) in enumerate(ANCHORS,1):
        tie=(x,y)==TIE
        name='tower' if tie else f'column {i}'
        def at(r,z0,z1):
            return cyl(r,z1-z0,at=(x,y,z0))
        if tie:
            seat=BEARING
            clear(name+' screw pilot',chassis,at(TAP_PILOT_R-.01,seat-TIE_DRILL+.01,seat+.1))
            full(name+' thread stock',chassis,at(3.,seat-TIE_DRILL,seat)-at(TAP_PILOT_R+.01,seat-TIE_DRILL-.1,seat+.1))
            full(name+' blind bottom',chassis,at(TAP_PILOT_R-.01,seat-TIE_DRILL-.45,seat-TIE_DRILL-.01))
            reach=seat-(TOWER_SEAT-TAP_L)
            expected=pi*((TAP_D/2)**2-TAP_PILOT_R**2)*reach
            v=collision(bought['tower_screw'],chassis)
            check('tower thread forming only',abs(v-expected)<.001, intended_overlap_mm3=v)
            check('tower nominal entry incl lead',reach>=4. and TIE_DRILL-reach>.5,
                  entry_mm=round(reach,3),bottom_gap_mm=round(TIE_DRILL-reach,3))
        else:
            underside,seat,length=bottom_fixing(x,y)
            bolt=bought[f'pi_screw_{i}']
            clear(name+' through bore',chassis,at(CLEAR_R-.01,0,PI_SEAT+.1))
            clear(name+' head path from below',chassis,at(HEAD_R+.2,-45,seat))
            full(name+' flat head land',chassis,at(HEAD_R,seat,seat+.2)-at(CLEAR_R+.01,seat-.1,seat+.3))
            full(name+' continuous boss',chassis,at(2.49,seat,PI_SEAT)-at(CLEAR_R+.01,seat-.1,PI_SEAT+.1))
            clear(name+' bottom screw / print',bolt,chassis)
            clear(name+' bottom screw / caster',bolt,caster)
            for j,s in enumerate(caster_screws()):
                clear(f'{name} / caster bolt {j}',bolt,s)
            if underside>20:
                check('negative: installed caster blocks driver',collision(caster,at(2.4,0,underside))>1.)
            reach=seat+length-(PI_SEAT+PI_STEP_TOP-PI_STEP_BOTTOM)
            check(name+' female-female thread entry',reach>=3 and FEMALE_DEPTH-reach>.5,
                  length_mm=length,nominal_engagement_mm=round(reach,3),
                  bottom_gap_mm=round(FEMALE_DEPTH-reach,3))
            check(name+' recessed head',seat-HEAD_H-underside>.25,margin_mm=round(seat-HEAD_H-underside,3))
            full(name+' post roof',chassis,at(2.49,PI_SEAT-PI_LAND,PI_SEAT)
                 -at(CLEAR_R+.01,seat-.1,PI_SEAT+.1))
            full(name+' counterbore wall',chassis,at(HEAD_POCKET_R+1.,underside+.1,seat-.1)
                 -at(HEAD_POCKET_R+.01,underside,seat))
        bore=M3_CLEAR_R if tie else CLEAR_R
        clear(name+' bracket through gauge',bracket,at(bore-.01,BEARING-.2,TOP+.2))
        bearing=TOWER_SEAT if tie else HAT_SEAT
        if tie:
            h=TAP_HEAD_R-M3_CLEAR_R
            ring=at(TAP_HEAD_R+.9,BEARING,bearing)
            ring-=at(bore+.01,BEARING-.1,bearing+.1)
            ring-=cyl(bore+.01,h,at=(x,y,bearing-h),r2=TAP_HEAD_R+.01)
            full('tower continuous countersink support',bracket,ring)
            check('negative: tower head cannot sink another 0.1 mm',
                  collision(bracket,bought['tower_screw'].translate((0,0,-.1)))>1.)
        else:
            land=at(HEAD_R,BEARING,bearing)-at(CLEAR_R+.01,BEARING-.1,bearing+.1)
            full(name+' continuous head seat',bracket,land)
        # Screw heads and driver are inserted vertically BEFORE the Gemini.
        tool=at(3. if tie else 2.5,bearing+.01,TOP+90)
        clear(f'{name} driver / holder',tool,bracket)
        clear(name+' driver / tower',tool,chassis)
        clear(name+' driver / neighbouring fasteners',tool,
              bought['stack_screw_4' if tie else 'tower_screw'])
        if x==7 and y < -50:
            check('negative: camera first obstructs driver',collision(tool,camera_envelope())>1.)
        screw=bought['tower_screw' if tie else f'stack_screw_{i}']
        clear(name+' screw / camera',screw,camera_envelope())
        clear(name+' screw / retainer',screw,bracket)
        if not tie:
            clear(name+' screw / chassis',screw,chassis)
            full(name+' washer seat',bracket,at(2.5,BEARING,BEARING+.1)-at(CLEAR_R+.01,BEARING-.1,BEARING+.2))
    for label,reach,thread,bore in [
            ('upper stud / lower post',STUD_L-1.6,FEMALE_DEPTH,FEMALE_DEPTH),
            ('bracket screw / upper post',DDSM_FACE-(HAT_SEAT-SCREW_L),FEMALE_DEPTH,FEMALE_DEPTH)]:
        check(label,min(thread,reach)>=3 and bore-reach>.5,
              nominal_engagement_mm=round(min(thread,reach),3),bottom_gap_mm=round(bore-reach,3))
    return rows


def main():
    manifest, parts = exported_parts()
    checks=check_bracket(parts)
    failed=[r for r in checks if not r['passed']]
    print('Bracket:',len(checks),'checks;',failed,flush=True)
    from validate_ddsm_hat import main as check_stack
    stack_passes = check_stack() == 0
    report = dict(passed=False, physical_release=False, stack_status='NOT VERIFIED',
                  passed_nominal_geometry=not failed and stack_passes,stack_report='ddsm_hat.json',
                  passed_bracket_mounting=not failed,checks=checks,
                  missing=['Actual standoffs, self-tapper pilot fit and retention, PCB electrical isolation and connector seating.',
                           'Check actual stack and tower heights before clamping. No torque, creep, vibration or thermal qualification.'],
                  design_revision=manifest['design_revision'],
                  step_sha256={p['id']:p['sha256'] for p in manifest['parts'] if p['id'] in parts})
    (ROOT/'cad/generated/validation/pi5.json').write_text(json.dumps(report,indent=2)+'\n')
    return int(not report['passed_nominal_geometry'])


if __name__=='__main__': raise SystemExit(main())
