"""Check released deck and complete nominal two-HAT stack; hardware remains untested.

Exit 0 for nominal geometry only. The physical stack and power path are not
verified by checking a vendor model or a plug allocation.
"""
import json
from pathlib import Path

import build123d as b
import numpy as np
from cad_common import cyl, xf
from cad_pi5 import PI_HOLES, PI_SEAT
from datums import DECK_POSTS
from params import DECK_Z, DECK_T
from release_step import sha
from validate_liners import collision
from validate_step import overlap

ROOT = Path(__file__).resolve().parents[1]
EPS = 1e-5


def bore_clear(shape, x, y, radius=1.39):
    return collision(shape, cyl(radius, PI_SEAT-DECK_Z+2, 'z', (x, y, DECK_Z-1))) <= EPS


def seating_fraction(deck, x, y):
    ring = cyl(2.5, .1, 'z', (x, y, PI_SEAT-.1)) - cyl(1.4, .1, 'z', (x, y, PI_SEAT-.1))
    return overlap(ring, deck)/ring.volume


def main():
    manifest = json.loads((ROOT/'cad/generated/step-manifest.json').read_text())
    p = next(p for p in manifest['parts'] if p['id'] == 'electronics_deck')
    assert sha(ROOT/p['file']) == p['sha256']
    deck = xf(b.import_step(ROOT/p['file']), np.linalg.inv(p['bed_from_source']))
    checks = []
    for x, y in PI_HOLES:
        checks.append(dict(check=f'Pi hole {x},{y}', passed=bool(bore_clear(deck, x, y))))
        fraction = seating_fraction(deck, x, y)
        checks.append(dict(check=f'Pi spacer bearing {x},{y}', fraction=fraction, passed=fraction >= .99))
    for x, y in DECK_POSTS:
        checks.append(dict(check=f'deck mounting hole {x},{y}', passed=bool(bore_clear(deck, x, y, 1.69))))
    from validate_ddsm_hat import main as check_stack
    stack_passes = check_stack() == 0
    deck_passes = all(c['passed'] for c in checks)
    report = dict(passed=False, physical_release=False, stack_status='NOT VERIFIED',
                  passed_nominal_geometry=deck_passes and stack_passes, stack_report='ddsm_hat.json',
                  passed_deck_mounting=deck_passes, checks=checks,
                  missing=['received lower 2x20 coupler at target PCB gap', 'real posts, pad isolation and screw engagement',
                           'seated cooler and both wire looms', 'installation/service and thermal tests'],
                  design_revision=manifest['design_revision'], step_sha256=p['sha256'])
    (ROOT/'cad/generated/validation/pi5.json').write_text(json.dumps(report, indent=2)+'\n')
    print('Pi deck mounting checks', len(checks), 'failures', sum(not c['passed'] for c in checks))
    print('Physical Pi/HAT stack: NOT VERIFIED (stacking-header seated height unknown)')
    return int(not report['passed_nominal_geometry'])


if __name__ == '__main__':
    raise SystemExit(main())
