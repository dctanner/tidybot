"""Wheel enclosure: flat V1 shell rim with no arch or dropped skirt.

Test STEP side coverage and clearance while the shell lowers over the wheels.
The moving tyre/cover reservation is continuous; side-coverage probes are samples.
"""
import json
import math
import numpy as np
import build123d as b
from cad_common import box, cyl, xf
from cad_wheels import AXLE_Y, AXLE_Z, WHEEL_RADIUS, WHEEL_CENTER_X, rotation_reservation, handed
from release_step import bounds, sha, MANIFEST, ROOT
from params import SHELL_ZB
from validate_step import overlap

EPS = 1e-5


def collision(a, b_):
    ab, bb = bounds(a), bounds(b_)
    return 0.0 if np.any(ab[1] < bb[0]) or np.any(bb[1] < ab[0]) else overlap(a, b_)


def exported_parts():
    manifest = json.loads(MANIFEST.read_text())
    shapes = {}
    for p in manifest['parts']:
        if p['source_frame'] == 'robot':
            path = ROOT/p['file']
            if sha(path) != p['sha256']: raise ValueError(f'STEP hash mismatch: {path}')
            shapes[p['id']] = xf(b.import_step(path),np.linalg.inv(p['bed_from_source']))
    return manifest, shapes


def enclosure_checks(parts):
    rows = []
    for side in ('left','right'):
        rotor = rotation_reservation(side)
        lo, hi = bounds(rotor)
        # These cylinders translate only along Z relative to the descending
        # shell. Bound their complete traversed volume by each disc plus its
        # downward extension. Use the largest radial AND axial dimensions.
        x = min(abs(lo[0]),abs(hi[0])); width = hi[0]-lo[0]; r=WHEEL_RADIUS+.5
        disc = cyl(r,width,'x',(x,AXLE_Y,AXLE_Z))
        sweep = handed(disc + box(x,x+width,AXLE_Y-r,AXLE_Y+r,AXLE_Z-65,AXLE_Z)
                       + disc.translate((0,0,-65)),side)
        for name in ('body_shell','body_front_panel'):
            v=collision(sweep,parts[name])
            rows.append(dict(check=f'continuous descent: {name}/{side}',overlap_mm3=v,passed=v<=EPS))
        # Intersect an outboard band spanning the entire wheel in Y. Its exact
        # minimum Z catches a dropped skirt; a single connected slice at the
        # rim reaching both ends catches a wheel arch or a stepped-up lip.
        y0, y1 = AXLE_Y - WHEEL_RADIUS, AXLE_Y + WHEEL_RADIUS
        band = handed(box(WHEEL_CENTER_X,100,y0,y1,-10,90),side)
        wall = parts['body_shell'] & band
        zmin = float(bounds(wall)[0,2])
        rows.append(dict(check=f'no drop below rim/{side}', min_z_mm=zmin, passed=abs(zmin-SHELL_ZB)<.001))
        sliver = wall & box(-100,100,y0,y1,SHELL_ZB,SHELL_ZB+.05)
        continuous = any(abs(bounds(s)[0,1]-y0)<.001 and abs(bounds(s)[1,1]-y1)<.001
                         for s in sliver.solids())
        rows.append(dict(check=f'one continuous lower edge across wheel/{side}', passed=continuous))
        # Sample coverage on the projected disc above the rim, not exposed tread.
        for z in (SHELL_ZB+.25,28.,AXLE_Z,55.,70.):
            half=math.sqrt(WHEEL_RADIUS**2-(z-AXLE_Z)**2)
            for fraction in (-.98,-.5,0.,.5,.98):
                y=AXLE_Y+fraction*half
                probe=handed(cyl(.1,35,'x',(WHEEL_CENTER_X,y,z)),side)
                thickness=collision(probe,parts['body_shell'])/(math.pi*.1**2)
                rows.append(dict(check=f'shell covers {side}: y{y:.2f} z{z}',
                                 side_wall_chord_mm=thickness,passed=thickness>2.3))
    return rows


def main():
    manifest,parts = exported_parts()
    rows=enclosure_checks(parts)
    failed=sum(not r['passed'] for r in rows)
    result=dict(design_revision=manifest['design_revision'],checks=rows,failed=failed,passed=not failed,
                step_sha256={p['id']:p['sha256'] for p in manifest['parts'] if p['id'] in parts},
                limitations=['Side coverage sampled above the horizontal V1 rim; the tyre below the rim is exposed.',
                             'Not a seal, ingress rating, pinch-guard qualification or physical assembly test.'])
    (ROOT/'cad/generated/validation/liners.json').write_text(json.dumps(result,indent=2)+'\n')
    print('enclosure checks:',len(rows),'failed:',failed,[r for r in rows if not r['passed']]);return int(bool(failed))


if __name__=='__main__': raise SystemExit(main())
