"""Text-to-CAD mechanism model of TidyBot, independent of the MuJoCo settings.

The installed printed parts and two purchased wheels. The wrist camera mount,
electronics and cameras are not included. Joint-local frames here are not the
controller frames; build_model.py handles that boundary.
"""
from pathlib import Path
import sys
import math
import json
import build123d as b
import numpy as np
from cad import model, step
from cad.build123d import mechanism_state, free

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from textcad_native import part_shape
from textcad_catalog import read_catalogue, link_poses, sha, verify_hashes, OPTIONAL

from cad_common import cyl
from params import AXLE_Y, AXLE_Z, WHEEL_R
BODY_NAMES = {'robot': 'base', 'shoulder_link': 'base', 'upper_arm_link': 'upper_arm',
              'lower_arm_link': 'lower_arm', 'wrist_link': 'wrist', 'gripper_link': 'gripper',
              'moving_jaw_so101_v1_link': 'moving_jaw', 'wheel_left': 'wheel_left', 'wheel_right': 'wheel_right'}
POSES = {'zero': {}, 'review': {'shoulder_lift': .2, 'elbow_flex': .7, 'wrist_flex': -.8, 'wrist_roll': .3, 'gripper': .4},
         'folded': {'shoulder_lift': -.4, 'elbow_flex': 1.3, 'wrist_flex': -1.2, 'wrist_roll': -.5, 'gripper': 1.0}}


def local_rotor(side):
    # Public visual only. Keep the vendor geometry in the engineering checks.
    rotor = cyl(WHEEL_R,20,'x',(-10,0,0)) + cyl(22,21,'x',(-10.5,0,0))
    rotor.label = 'ddsm210_' + side
    return rotor


@model
def wheel_left():
    return local_rotor('left')


@model
def wheel_right():
    return local_rotor('right')


@model
def tidybot_mechanism():
    c = read_catalogue()
    poses = link_poses(c)
    groups = {}
    for p in c['parts']:
        if p['id'] == OPTIONAL:
            continue
        name = BODY_NAMES[p['link']]
        groups.setdefault(name, []).append(part_shape(p, c, 'robot'))
    for side, sign in [('left',-1), ('right',1)]:
        centre = np.asarray(c['frames']['robot_from_wheel'][side])[:3,3]
        groups['wheel_' + side] = [local_rotor(side).translate(tuple(centre))]
        groups['base'].append(cyl(12.5,14.5,'x',(sign*54.25-7.25,AXLE_Y,AXLE_Z)))
    bodies = {name: b.Compound(children=shapes, label=name) for name, shapes in groups.items()}
    for name, j in c['frames']['joints'].items():
        if j['type'] != 'revolute' or name == 'shoulder_pan':
            continue
        parent, child = bodies[BODY_NAMES[j['parent']]], bodies[BODY_NAMES[j['child']]]
        t = poses[j['parent']] @ np.asarray(j['origin'])
        axis = t[:3, :3] @ np.asarray(j['axis'])
        axis[np.abs(axis) < 1e-9] = 0
        kwargs = {'angular_range': tuple(math.degrees(v) for v in j['limit'])} if j['limit'] else {'angular_range': (-math.inf, math.inf)}
        hinge = b.RevoluteJoint(name, parent, axis=b.Axis(tuple(t[:3, 3]), tuple(axis)), **kwargs)
        b.RigidJoint(name, child, hinge.location)
        hinge.connect_to(child.joints[name], angle=0)
    free(bodies['base'])
    assembly = b.Compound(children=list(bodies.values()), label='tidybot_mechanism')
    for name, values in POSES.items():
        mechanism_state(assembly, name, **{k: math.degrees(v) for k, v in values.items()})
    return assembly


def export_mechanism(out):
    """Bind the evaluated inputs, refusing a receipt if they change mid-export."""
    c = read_catalogue()
    paths = ['sim/native_model.py', 'tools/textcad_native.py', 'tools/textcad_catalog.py',
             'cad/generated/current-model/catalogue.json', 'requirements-texttocad.lock']
    inputs = dict(c['inputs_sha256'])
    inputs.update({p: sha(ROOT / p) for p in paths})
    verify_hashes(inputs)
    out.mkdir(parents=True, exist_ok=False)
    # Upstream refuses mesh-tolerance options on robot descriptions. Its MJCF
    # is a mechanism comparison artifact, not the authoritative visual meshes.
    model.export(tidybot_mechanism(), out / 'mechanism.xml')
    for side, fn in [('left', wheel_left), ('right', wheel_right)]:
        model.export(fn(), out / ('ddsm210_' + side + '.stl'), tolerance=.02, angle=5)
    verify_hashes(inputs)
    result = dict(inputs_sha256=inputs, outputs_sha256={str(p.relative_to(out)): sha(p) for p in out.rglob('*') if p.is_file()},
                  purpose='Native seven-joint mechanism with illustrative wheels; not dynamics or print qualification',
                  wheel_limits='Continuous wheel joints in native mechanism and policy adapter', poses=POSES)
    (out / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n')


def main():
    import argparse
    from importlib.metadata import version
    if sys.version_info[:2] != (3, 14):
        raise ValueError('Use the isolated pinned Text-to-CAD interpreter')
    for line in (ROOT / 'requirements-texttocad.lock').read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            package, expected = line.split('==')
            if version(package) != expected:
                raise ValueError('Native runtime differs from lock: ' + package)
    ap = argparse.ArgumentParser()
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    out = args.output.resolve()
    export_mechanism(out)
    print('Native TidyBot mechanism and illustrative wheel visuals:', out.relative_to(ROOT))


if __name__ == '__main__':
    main()
