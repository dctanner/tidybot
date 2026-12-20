"""Screen the keyed rear rocker, service clearance and housing reserves."""
import json
from cad_common import box, cyl
from panel_envelopes import side as wall, volumes, opening
from release_step import ROOT
from validate_liners import collision, exported_parts, EPS
from cad_wheels import purchased_wheel, rotation_reservation
from cad_custom import camera_envelope
from cad_hatch import pack, pack_sweep, input_connector, balance_connector


def main():
    manifest, parts = exported_parts()
    shell = parts['body_shell']
    rows = []

    def gauge(label, a, b, minimum=None):
        v = collision(a,b)
        rows.append(dict(check=label, overlap_mm3=v, passed=bool(v <= EPS if minimum is None else v > minimum)))

    gauge('20.2 mm round rocker and key through shell', opening(), shell)
    gauge('negative: oversize 20.3 mm', opening(20.3), shell, 1.)
    gauge('negative: offset rocker', opening().translate((1,0,0)), shell, 1.)
    gauge('negative: inverted key', wall(box(-1.1,1.1,-11,-9.5,-5,3)), shell, .25)
    gauge('negative: square corners', wall(box(8,9.5,8,9.5,-5,3)), shell, 2.)
    gauge('bezel seats flat on wall', wall(cyl(11.75,2)), shell)
    obstacles = {**parts,'pack':pack(),'pack service':pack_sweep(),'camera':camera_envelope()}
    obstacles.update(power_path=input_connector(True),balance_path=balance_connector(True))
    for side in ('left','right'):
        obstacles[side+' rotor'] = rotation_reservation(side)
        obstacles[side+' hub and lead'] = purchased_wheel(side,'stationary')
    for label, reserve in volumes().items():
        for name, shape in obstacles.items():
            gauge(label+' / '+name, reserve, shape)
    failures = [r for r in rows if not r['passed']]
    record = dict(checks=rows, failures=failures, passed=not failures,
                  step_sha256={p['id']:p['sha256'] for p in manifest['parts']},
                  limitations=['Nominal allowances only. Check retention, insulated terminals, service loop and arm sweep physically.'])
    (ROOT/'cad/generated/validation/rear_controls.json').write_text(json.dumps(record,indent=2)+'\n')
    print('S1:', len(rows), 'checks;', failures)
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
