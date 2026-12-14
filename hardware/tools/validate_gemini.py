"""Checks of the two Gemini arms, their screws and the camera USB plug.

Reads the exported STEP files. The camera and arms mount on the front panel
(its installation swing is checked in validate_front_panel.py); here they are
checked seated, and through the shell being lowered onto the chassis. Hardware
and camera are ideal envelopes. Not a strength or physical-fit approval.
"""
import itertools
import json
from pathlib import Path

import build123d as b
import numpy as np

from cad_common import box, cyl, xf, hull_points
from cad_custom import camera_envelope
from cad_wheels import purchased_wheel, rotation_reservation
from params import CAM
from cad_gemini import GEMINI_IDS, CAMERA_HOLE_X, CAMERA_GRIP, camera_frame, camera_head, camera_screw
from cad_shell import bracket_bosses
from cad_front_panel import FRONT_ID
from release_step import sha, bounds
from validate_liners import collision
from validate_step import overlap

ROOT = Path(__file__).resolve().parents[1]
EPS = 1e-5


def main():
    manifest = json.loads((ROOT / 'cad/generated/step-manifest.json').read_text())
    for p in manifest['parts']:
        assert sha(ROOT / p['file']) == p['sha256'], p['id']
    robot = {p['id']: xf(b.import_step(ROOT / p['file']), np.linalg.inv(p['bed_from_source']))
             for p in manifest['parts'] if p['source_frame'] == 'robot'}
    arms = {n: robot[n] for n in GEMINI_IDS}
    fixtures = {n: s for n, s in robot.items() if n not in (*GEMINI_IDS, 'body_shell', FRONT_ID)}
    t = camera_frame()
    hardware, checks, head_clearances = {}, [], []

    def empty(label, a, other):
        v = collision(a, other)
        checks.append(dict(check=label, overlap_mm3=v, passed=v <= EPS))

    for name, x in zip(GEMINI_IDS, CAMERA_HOLE_X):
        hardware[name+'_camera_screw'] = camera_screw(x)
        for radius in (2.7, 2.85):
            # Probe the flat annulus immediately below the bearing plane. The
            # arm's installation trim and the roof of its shank bore remove part.
            seat = xf(cyl(radius, .1, at=(x, 0, -CAMERA_GRIP)) -
                      cyl(1.7, .1, at=(x, 0, -CAMERA_GRIP)), t)
            fraction = overlap(seat, arms[name])/seat.volume
            checks.append(dict(check=f'{name} R{radius} flat bearing coverage', fraction=fraction,
                               passed=fraction >= .70))
        head = camera_head(x)
        def tower_gap(profile):
            return min((profile.translate((0, 0, h)).distance_to(robot['chassis']), h)
                       for h in range(66))
        distance, offset = tower_gap(head)
        # Fixed reference probe for the unchanged chassis/lowering datum; not installed hardware.
        reference, _ = tower_gap(xf(cyl(3, 1.5, at=(x, 0, -3.6), r2=1.5), t))
        head_clearances.append(dict(part=name, minimum_insert_clearance_mm=distance,
                                    at_offset_mm=offset, chassis_reference_probe_mm=reference))
        checks.append(dict(check=name+' nominal head clearance', clearance_mm=distance,
                           passed=distance >= .35))
        for radius, length in itertools.product((2.7, 2.85), (6.0, 6.2)):
            screw = camera_screw(x, radius, length)
            entry = float(bounds(xf(screw, np.linalg.inv(t)))[1, 2])
            tag = f'{name} head-R{radius} under-head length-{length}'
            # Measured grip acceptance 3.60 ±0.05; do not compare a shifted
            # screw with its own nominal seat as if the seat stayed fixed.
            checks.append(dict(check=tag+' thread entry', entry_mm=entry,
                               entry_range_mm=[entry-.05, entry+.05], passed=2.3 < entry-.05 and entry+.05 <= 3.0))
            for an, arm in arms.items():
                empty(tag+' seat '+an, screw, arm)
        # A bounding cylinder pair contains every screened head/shank at either
        # grip limit. Check it along the path against all independently fixed parts.
        worst = xf(cyl(2.85, 1.9, at=(x, 0, -CAMERA_GRIP-1.85)) +
                   cyl(1.5, 6.3, at=(x, 0, -CAMERA_GRIP-.05)), t)
        for n in ('body_shell', FRONT_ID):
            empty(name+' screw grip tolerance/'+n, worst, robot[n])
        lo, hi = bounds(worst)
        sweep = box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]+65)
        for n, other in fixtures.items():
            empty(name+' continuous screw lowering keepout/'+n, sweep, other)
        for h in range(66):
            moved = worst.translate((0, 0, h))
            for n, other in fixtures.items():
                empty(name+f' screw grip tolerance lowering z+{h}/'+n, moved, other)
        # Installed on the loose panel: clearance for a slim driver including
        # the approach to the bearing plane (head absent), not the handle.
        driver = xf(cyl(2.5, 100, at=(x, 0, -100-CAMERA_GRIP)), t)
        for an, arm in {**arms, FRONT_ID: robot[FRONT_ID]}.items():
            empty(name+' bench camera driver '+an, driver, arm)

    formed = {}
    for x, y in bracket_bosses()[2]:
        name = 'left' if x < 0 else 'right'
        hardware[name+'_base_screw'] = (cyl(2.85, 2, 'z', (x, y, 21.2)) +
                                        cyl(1.5, 8, 'z', (x, y, 23.2)))
        # Only the M3 thread-forming annulus may occupy unthreaded PETG.
        formed[name+'_base_screw'] = (cyl(1.5,5.2,at=(x,y,26.)) -
                                       cyl(1.25,5.2,at=(x,y,26.)))
        driver = cyl(2.5, 100, 'z', (x, y, -78.8))
        for n, shape in robot.items():
            empty(name+' underside base-driver shaft '+n, driver, shape)
    from datums import CAMT
    # Compact right-angle USB-C plug envelope (11 mm protrusion, 12 x 16 mm).
    compact = xf(box(-CAM['w']/2-11, -CAM['w']/2, -6, 6, -24, -8), CAMT)
    moving = {**arms, **hardware, 'camera_envelope': camera_envelope(), 'compact_usb_plug': compact}
    for name, shape in moving.items():
        for n, other in fixtures.items():
            empty('static '+name+'/'+n, shape, other)
        empty('shell fit '+name, shape, robot['body_shell'])
        if name in formed:
            stock = formed[name]
            error = abs(stock.volume-overlap(stock,robot[FRONT_ID]))
            checks.append(dict(check='thread stock '+name,missing_mm3=error,passed=error<=EPS))
            empty('front panel fit '+name, shape-stock, robot[FRONT_ID])
        else:
            empty('front panel fit '+name, shape, robot[FRONT_ID])
    for name, shape in hardware.items():
        for n, arm in arms.items():
            empty('hardware seating '+name+'/'+n, shape, arm)
    empty('arm separation', *arms.values())
    for h in range(66):
        for name, shape in moving.items():
            moved = shape.translate((0, 0, h))
            for n, other in fixtures.items():
                empty(f'lowering z+{h} '+name+'/'+n, moved, other)
    # Full-size right-angle USB-C plug (20.3 mm boot), both boot directions,
    # seated and through the shell lowering. The mating datum is provisional
    # and no cable is selected.
    full_fixtures = {**robot, **hardware}
    for side in ('left','right'):
        full_fixtures[side+'_hub_stationary'] = purchased_wheel(side,'stationary')
        full_fixtures[side+'_tyre_sweep'] = rotation_reservation(side)
    for direction in (-1,1):
        z0,z1 = sorted((-16-direction*6.2,-16+direction*21.75))
        full = xf(box(-65.3,-45,-3.25,3.25,z0,z1),CAMT)
        # Exact swept convex boot: an axis-aligned bounding box incorrectly
        # fills the gap under the tilted plug near the enclosed tyre.
        sweep = hull_points([np.array(tuple(v))+[0,0,h] for v in full.vertices() for h in (0.,65.)])
        for n,other in full_fixtures.items():
            empty(f'usb_plug direction{direction}/{n}',full,other)
            if n not in ('body_shell', FRONT_ID):   # these lower with the plug
                empty(f'usb_plug lowering direction{direction}/{n}',sweep,other)
    plug = [c for c in checks if c['check'].startswith('usb_plug')]
    rest = [c for c in checks if not c['check'].startswith('usb_plug')]
    result = dict(passed=all(c['passed'] for c in checks), checks=checks,
                  failed=sum(not c['passed'] for c in checks), head_clearances=head_clearances,
                  passed_arms_and_hardware=all(c['passed'] for c in rest),
                  usb_plug_checks=len(plug), usb_plug_failures=sum(not c['passed'] for c in plug),
                  design_revision=manifest['design_revision'],
                  step_sha256={p['id']: p['sha256'] for p in manifest['parts']},
                  camera_screw_model='M3x6 button, flat 3.6mm grip; entry 2.4mm nominal; no washers',
                  dimensional_screen='Head diameter 5.4-5.7mm, height <=1.8mm, under-head length 6.0-6.2mm, grip 3.55-3.65mm: entry 2.35-2.65mm',
                  limitations=['Ideal hardware/camera envelopes, not vendor CAD.',
                               'Shell lowering sampled at 66 offsets; additional continuous bounds for the camera screws.',
                               'Driver checks are 5x100mm shafts, not handle or finger clearance.',
                               'USB plug is a provisional full-size envelope; no cable is selected.',
                               'No strength, vibration, torque or print-tolerance validation.'])
    (ROOT / 'cad/generated/validation/gemini.json').write_text(json.dumps(result, indent=2)+'\n')
    print('Gemini checks:', len(checks), 'failures:', result['failed'], '| arms/hardware pass:', result['passed_arms_and_hardware'], '| usb plug failures:', result['usb_plug_failures'], 'of', len(plug), flush=True)
    for c in checks:
        if not c['passed']:
            print(c, flush=True)
    print('Head clearances:', head_clearances, flush=True)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
