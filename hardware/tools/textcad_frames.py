"""Write the kinematic frames used by the guide and simulator.

Run with .venv-cad. Reads datums.py and the manifest; writes
cad/generated/current-model/frames.json. No geometry is built or exported.
"""
import json
import numpy as np
import datums as ref
from cad_elrobot import COMPONENTS
from textcad_catalog import ROOT, FRAMES, STOCK, OPTIONAL, sha, rigid
from cad_wheels import WHEEL_CENTER_X, WHEEL_RADIUS, GROUND_Z


def main():
    manifest = json.loads((ROOT / 'cad/generated/step-manifest.json').read_text())
    inputs = dict(manifest['generator_sources_sha256'])
    for p in ['tools/textcad_frames.py', 'cad/vendor/so101/so101_new_calib.urdf',
              'cad/vendor/so101/assets/motor_holder_so101_base_v1.stl']:
        inputs[p] = sha(ROOT / p)
    parts = {}
    for p in manifest['parts']:
        name = p['id']
        if name in STOCK:
            link, stem = STOCK[name]
            origin = next(o for o, f in ref.U.links[link] if f.endswith(stem + '.stl'))
        elif name in COMPONENTS:
            link, origin = COMPONENTS[name][1], np.eye(4)
        elif name == OPTIONAL:
            link, origin = 'gripper_link', ref.WRIST_MOUNT_JOINT
        elif name.startswith(('wheel_adapter_', 'wheel_hubcap_')):
            side = name.rsplit('_', 1)[1]
            link = 'wheel_' + side
            origin = np.eye(4)
            origin[:3, 3] = [-WHEEL_CENTER_X if side == 'right' else WHEEL_CENTER_X, -ref.AXLE_Y, -ref.AXLE_Z]
        else:
            link, origin = 'robot', np.eye(4)
        parts[name] = dict(link=link, link_from_source=rigid(origin).tolist())
    joints = {name: dict(parent=j['parent'], child=j['child'], origin=rigid(j['origin']).tolist(),
                         type=j['type'], axis=j['axis'].tolist(), limit=j['limit']) for name, j in ref.U.joints.items()}
    wheels = {}
    for name, j in ref.U.joints.items():
        if j['type'] == 'prismatic':
            joints[name].update(driver=j['driver'], mm_per_rad=j['mm_per_rad'])
    for side, sign in [('left', -1), ('right', 1)]:
        t = np.eye(4)
        t[:3, 3] = [sign*WHEEL_CENTER_X, ref.AXLE_Y, ref.AXLE_Z]
        wheels[side] = t.tolist()
        joints['wheel_'+side] = dict(parent='robot', child='wheel_'+side, origin=t.tolist(), type='revolute', axis=[-1, 0, 0], limit=None)
    result = dict(units='mm', inputs_sha256=inputs, parts=parts,
                  robot_from_arm_base=rigid(ref.BASE).tolist(), robot_from_wheel=wheels,
                  gripper_from_wrist_camera=rigid(ref.GRIPPER_FROM_WRIST_CAMERA).tolist(),
                  joints=joints, shoulder_pan='Locked at zero: not an actuated TidyBot joint',
                  limits_scope='SO-101 with forward-only lift, nominal roll stops and ElRobot pinion in radians; driven slides in mm. Not calibrated.',
                  wheel_radius_mm=WHEEL_RADIUS, wheel_track_mm=2*WHEEL_CENTER_X, ground_z_mm=GROUND_Z)
    FRAMES.parent.mkdir(parents=True, exist_ok=True)
    FRAMES.write_text(json.dumps(result, indent=2)+'\n')
    print(f'Wrote {FRAMES.relative_to(ROOT)}: {len(parts)} part frames')


if __name__ == '__main__':
    main()
