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
from datums import UPPER_POSTS
from cad_locks import rail_key
from params import DECK_Z, DECK_T
from release_step import sha
from validate_liners import collision
from validate_step import overlap

ROOT = Path(__file__).resolve().parents[1]
EPS = 1e-5


def pin_fits(shape, x, y):
    core = cyl(.94,1,at=(x,y,PI_SEAT))
    forbidden = cyl(2.5,1.3,at=(x,y,PI_SEAT))-cyl(1.15,1.3,at=(x,y,PI_SEAT))
    return abs(overlap(shape,core)-core.volume)<EPS and collision(shape,forbidden)<=EPS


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
        checks.append(dict(check=f'Pi register {x},{y}', passed=bool(pin_fits(deck, x, y))))
        fraction = seating_fraction(deck, x, y)
        checks.append(dict(check=f'Pi spacer bearing {x},{y}', fraction=fraction, passed=fraction >= .99))
    for x, y in UPPER_POSTS:
        key = rail_key(x,y,DECK_Z)
        checks.append(dict(check=f'deck captured {x},{y}', passed=bool(
            collision(deck,key)<=EPS and collision(deck.translate((0,0,2)),key)>1)))
    from validate_ddsm_hat import main as check_stack
    stack_passes = check_stack() == 0
    deck_passes = all(c['passed'] for c in checks)
    report = dict(passed=False, physical_release=False, stack_status='NOT VERIFIED',
                  passed_nominal_geometry=deck_passes and stack_passes, stack_report='ddsm_hat.json',
                  passed_deck_mounting=deck_passes, checks=checks,
                  missing=['received lower 2x20 coupler at target PCB gap', 'clip retention, pad isolation and hot creep',
                           'seated cooler and both wire looms', 'installation/service and thermal tests'],
                  design_revision=manifest['design_revision'], step_sha256=p['sha256'])
    (ROOT/'cad/generated/validation/pi5.json').write_text(json.dumps(report, indent=2)+'\n')
    print('Pi deck mounting checks', len(checks), 'failures', sum(not c['passed'] for c in checks))
    print('Physical Pi/HAT stack: NOT VERIFIED (stacking-header seated height unknown)')
    return int(not report['passed_nominal_geometry'])


if __name__ == '__main__':
    raise SystemExit(main())
