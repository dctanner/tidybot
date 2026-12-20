"""Reload exported STEP and screen side-standing pack retention and service.

The vertical panel's seating and swing are checked in validate_front_panel.
Here it comes off first, leaving the shell and electronics installed.
"""
import json
import cad_hatch as bay
from cad_common import box, cyl
from cad_custom import caster_envelopes
from cad_front_panel import FRONT_ID
from cad_wheels import purchased_wheel, rotation_reservation
from datums import ANTITIP_HOLES
from params import FLOOR_TOP, AXLE_Y, WHEEL_R
from release_step import ROOT, bounds
from validate_liners import collision, exported_parts, EPS


def main():
    manifest, parts = exported_parts()
    chassis, shell = parts['chassis'], parts['body_shell']
    panel = parts.pop(FRONT_ID)
    pack, keeper = bay.pack(), bay.keeper()
    input_pair, balance, travel = bay.input_connector(), bay.balance_connector(), bay.pack_sweep()
    checks = []

    def check(label, condition, **measure):
        checks.append(dict(check=label, ok=bool(condition), **measure))

    def clear(label, a, b):
        v = collision(a, b)
        check(label, v <= EPS, overlap_mm3=v)

    def blocked(label, a, b):
        v = collision(a, b)
        check(label, v > EPS, overlap_mm3=v)

    # Tool access before loading. Even with zero flange grip the supplied
    # screws must end below the pouch and its loop during the whole slide.
    fixed = {**parts, **caster_envelopes()}
    for side in ('left', 'right'):
        fixed[side+' hub'] = purchased_wheel(side, 'stationary')
        fixed[side+' rotation'] = rotation_reservation(side)
    for (x,y), reserve in zip(ANTITIP_HOLES, bay.caster_fastener_allowance()):
        clear(f'#955 bolt and nut {x}/chassis', reserve, chassis)
        clear(f'#955 nut driver {x}/chassis', cyl(5, 70, at=(x,y,FLOOR_TOP)), chassis)
        fixed[f'#955 bolt and nut {x}'] = reserve

    # Lift the XT60 over the seated pack, then the capped balance plug.
    # The two clearance prisms share a lane; use one at a time.
    paths = {'wrapped pack withdrawal':travel, 'XT60 withdrawal':bay.input_connector(True),
             'balance withdrawal':bay.balance_connector(True)}
    for name, shape in fixed.items():
        for label, path in paths.items():
            clear(f'{label}/{name}', path, shape)
    for name, shape in {'pack':pack, 'keeper':keeper, 'input':input_pair,'balance':balance}.items():
        clear(f'closed panel/{name}', panel, shape)
    min_pt, max_pt = bounds(input_pair)
    lower_lane = box(min_pt[0],max_pt[0],min_pt[1],max_pt[1],0.,max_pt[2])
    clear('vertical shell descent/input', lower_lane, shell)
    clear('input clears pack against -X fence', input_pair, pack.translate((-.8,0,0)))
    clear('loop does not cut into pack', keeper, pack)
    clear('withdraw input first/pack', paths['XT60 withdrawal'], pack)
    clear('withdraw input first/loop', paths['XT60 withdrawal'], keeper)
    clear('withdraw input first/balance',paths['XT60 withdrawal'],balance)
    clear('withdraw balance/pack',paths['balance withdrawal'],pack)
    clear('withdraw balance/loop',paths['balance withdrawal'],keeper)
    check('connectors ahead of battery',max(bounds(s)[1,1] for s in (input_pair,balance)) < bay.PACK_Y)
    check('battery centre between tyres',AXLE_Y < pack.center().Y < AXLE_Y+WHEEL_R)
    for side in ('left','right'):
        for label in ('hub','rotation'):
            other=fixed[side+' '+label]
            gap=pack.distance_to(other)
            check('pack to '+side+' '+label,gap>.25,clearance_mm=gap)
    blocked('closed panel blocks pack withdrawal', travel, panel)
    blocked('closed panel blocks input withdrawal', paths['XT60 withdrawal'], panel)

    # The entire cell footprint must be backed by continuous floor.
    check('pack seated on chassis', pack.distance_to(chassis) < EPS)
    land = box(-50,50,bay.PACK_Y,bay.PACK_END,FLOOR_TOP-.3,FLOOR_TOP)
    check('continuous bare floor under entire pack',abs(collision(land,chassis)-land.volume)<EPS)
    for sign in (-1,1):
        blocked(f'end fence {sign}', pack.translate((sign,0,0)), chassis)
    blocked('floor stops descent', pack.translate((0,0,-.1)), chassis)
    blocked('backrests stop inward motion', pack.translate((0,-1,0)), chassis)
    blocked('panel pads stop outward motion', pack.translate((0,1.2,0)), panel)
    blocked('hatch lips stop lift', pack.translate((0,0,2.5)), panel)
    # The full assembly must still block lifting if the pack has slid up
    # against the inboard stops, away from the closing panel.
    blocked('hatch retains inboard pack', pack.translate((0,-.8,2.5)), panel)

    failures = [row for row in checks if not row['ok']]
    report = dict(check_count=len(checks), failures=failures, passed_geometry=not failures,
                  physical_release=False, units='mm', design_revision=manifest['design_revision'],
                  step_sha256={p['id']:p['sha256'] for p in manifest['parts']},
                  pack_bounds_mm=bounds(pack).tolist(), input_bounds_mm=bounds(input_pair).tolist(),
                  balance_bounds_mm=bounds(balance).tolist(),axle_y_mm=AXLE_Y,
                  pack_overlap_in_wheel_side_projection_mm=min(bay.PACK_END,AXLE_Y+WHEEL_R)-bay.PACK_Y,
                  service_cover=FRONT_ID, withdrawal='+Y',
                  panel_gap_mm=pack.distance_to(panel), shell_gap_mm=pack.distance_to(shell),
                  withdrawal_to_shell_mm=travel.distance_to(shell), checks=checks,
                  limitations=['Rigid, nominal envelopes. No pouch swelling, load, shock, vibration or hand model.',
                               'Verify #955 fasteners, wrap seam, lead bends, insulated balance plug and strain relief with an inert pack.',
                               'Plug bodies only. Verify pull tabs, hand access and slack; unplug and clear the harness before sliding out the pack.'])
    (ROOT/'cad/generated/validation/hatch.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Pack bay checks', len(checks), 'failures', len(failures), failures)
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
