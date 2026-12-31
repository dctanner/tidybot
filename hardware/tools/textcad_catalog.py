"""Printable inventory and part frames shared by the build guide and simulator.

Column vectors, rigid 4x4 transforms in millimetres: destination_from_source.
Only view_from_robot and metres_from_mm include unit changes. Part solids are
read from the exported STEP files; nothing is rebuilt here.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / 'cad/generated/current-model/catalogue.json'
FRAMES = ROOT / 'cad/generated/current-model/frames.json'
STOCK = {
    'Motor_holder_SO101_Wrist': ('lower_arm_link', 'motor_holder_so101_wrist_v1'),
    'Upper_arm_SO101': ('upper_arm_link', 'upper_arm_so101_v1'),
    'Under_arm_SO101': ('lower_arm_link', 'under_arm_so101_v1'),
    'Wrist_Roll_Pitch_SO101': ('wrist_link', 'wrist_roll_pitch_so101_v2'),
}
OPTIONAL = 'wrist_camera_mount'   # custom holder, still isolated until physical fit
# Upstream GLB is +X right, +Y up, -Z forward, metres. Not the controller frame.
VIEW_FROM_ROBOT = np.array([[.001, 0, 0, 0], [0, 0, .001, 0], [0, -.001, 0, 0], [0, 0, 0, 1]])
METRES_FROM_MM = np.diag([.001, .001, .001, 1.])


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def safe_path(relative, root=ROOT):
    p = Path(relative)
    if p.is_absolute() or '..' in p.parts or (root / p).resolve() != root.resolve() / p:
        raise ValueError(f'Unsafe input path: {relative}')
    return root / p


def verify_hashes(hashes, root=ROOT):
    for path, expected in hashes.items():
        if sha(safe_path(path, root)) != expected:
            raise ValueError(f'Stale input: {path}')


def read_catalogue(path=CATALOGUE, root=ROOT):
    result = json.loads(Path(path).read_text())
    verify_hashes(result['inputs_sha256'], root)
    ids = [p['id'] for p in result['parts']]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate selected print definition')
    expected = build_catalogue(root, root / FRAMES.relative_to(ROOT))
    if result != expected:
        raise ValueError('Catalogue is out of date; rebuild with textcad.py catalogue')
    return result


def rigid(matrix):
    t = np.asarray(matrix, dtype=float)
    if t.shape != (4, 4) or not np.isfinite(t).all() or not np.allclose(t[3], [0, 0, 0, 1], atol=1e-9):
        raise ValueError('Expected finite homogeneous 4x4')
    if not np.allclose(t[:3, :3].T @ t[:3, :3], np.eye(3), atol=1e-8) or not np.isclose(np.linalg.det(t[:3, :3]), 1):
        raise ValueError('Expected proper rigid transform (no scale/reflection)')
    return t


def axis_rotation(axis, angle):
    axis = np.asarray(axis, float)
    axis /= np.linalg.norm(axis)
    x, y, z = axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    t = np.eye(4)
    t[:3, :3] = np.eye(3) + np.sin(angle)*k + (1-np.cos(angle))*(k @ k)
    return t


def link_poses(catalogue, pose=None):
    """Robot_from_link, mm. Values in radians; shoulder pan remains locked at zero."""
    pose = pose or {}
    frames = catalogue['frames']
    joints = frames['joints']
    unknown = set(pose) - {n for n, j in joints.items() if j['type'] == 'revolute' and n != 'shoulder_pan'}
    if unknown:
        raise ValueError(f'Unknown/locked joints: {sorted(unknown)}')
    result = {'robot': np.eye(4), 'base_link': rigid(frames['robot_from_arm_base'])}
    pending = dict(joints)
    while pending:
        progress = False
        for name, j in list(pending.items()):
            if j['parent'] not in result:
                continue
            slide = j['type'] == 'prismatic'
            angle = (float(pose.get(j['driver'], 0)) * j['mm_per_rad'] if slide else float(pose.get(name, 0)))
            if not np.isfinite(angle):
                raise ValueError('Non-finite joint value')
            if j['limit'] and not j['limit'][0] <= angle <= j['limit'][1]:
                raise ValueError(f'Joint outside limits: {name}')
            motion = axis_rotation(j['axis'], angle) if j['type'] == 'revolute' else np.eye(4)
            if slide:
                motion[:3,3] = np.asarray(j['axis']) * angle
            result[j['child']] = result[j['parent']] @ rigid(j['origin']) @ motion
            del pending[name]
            progress = True
        if not progress:
            raise ValueError('Disconnected joint graph')
    return result


def require_placement(part, *, allow_unverified_reference=False):
    """Nominal design placement is not physical fit; unknown references need opt-in."""
    status = part.get('placement_status')
    if status == 'nominal_design':
        return
    if status == 'unverified_reference' and allow_unverified_reference:
        return
    raise ValueError('Unqualified placement: ' + part['id'] + ' (' + str(status) + ')')


def part_transform(part, frame='source', catalogue=None, pose=None, *, allow_unverified_reference=False):
    """Destination_from_reference; link/robot placement requires explicit qualification."""
    source_from_ref = rigid(part['source_from_reference'])
    if frame == 'bed':
        return rigid(part['bed_from_source']) @ source_from_ref
    if frame == 'source':
        return source_from_ref
    require_placement(part, allow_unverified_reference=allow_unverified_reference)
    link_from_source = rigid(part['link_from_source'])
    if frame == 'link':
        return link_from_source @ source_from_ref
    if frame == 'robot':
        return link_poses(catalogue, pose)[part['link']] @ link_from_source @ source_from_ref
    raise ValueError('Unknown frame: ' + frame)


def build_catalogue(root=ROOT, frames_path=FRAMES):
    manifest_path = 'cad/generated/step-manifest.json'
    m = json.loads((root / manifest_path).read_text())
    frames = json.loads(Path(frames_path).read_text())
    hashes = dict(m['generator_sources_sha256'])
    hashes.update(frames['inputs_sha256'])
    verify_hashes(hashes, root)
    def bind(path, expected=None):
        value = sha(safe_path(path, root))
        if expected is not None and value != expected:
            raise ValueError('Stale input: ' + path)
        hashes[path] = value
        return dict(file=path, sha256=value)
    bind(manifest_path)
    bind(str(Path(frames_path).relative_to(root)))
    bind('tools/textcad_catalog.py')
    selection = json.loads((root / 'cad/wrist-camera-selection.json').read_text())
    bind('cad/wrist-camera-selection.json')
    provenance = json.loads((root / 'cad/vendor/so101/step/provenance.json').read_text())
    bind('cad/vendor/so101/step/provenance.json')
    parts = []
    for p in m['parts']:
        name = p['id']
        stock = name in STOCK
        ref = bind(p['file'], p['sha256'])
        if stock:
            src = provenance['sources'][name]
            deliverable = bind('cad/print/so101/' + name + '.stl', src['source_stl_sha256'])
            bind('cad/vendor/so101/' + src['source_stl'], src['source_stl_sha256'])
            check = dict(status='unsupported_mesh_input', scope='Official STL; the checker cannot read meshes')
        else:
            deliverable = ref
            report_path = 'cad/generated/print-check/' + name + '.json'
            r = json.loads((root / report_path).read_text())
            if r['step_sha256'] != p['sha256'] or r['returncode'] not in (0, 1):
                raise ValueError('Unbound/incomplete print check: ' + name)
            result = r['report']['results'][0]
            if len(result['rules_run']) != 13:
                raise ValueError('Expected all 13 dispatched rules: ' + name)
            check = dict(bind(report_path), status=result['status'], exit=r['returncode'],
                         scope='print-check report for this STEP file; all 13 rules')
        f = frames['parts'][name]
        parts.append(dict(id=name, qty=p['qty'], kind='official' if stock else 'custom',
                          material='PLA+' if stock else p['material'].upper(), color='chalk' if stock or 'chalk' in p['material_label'] else 'graphite',
                          selected=deliverable, reference=ref, reference_frame='bed',
                          source_frame=p['source_frame'], source_from_reference=np.linalg.inv(rigid(p['bed_from_source'])).tolist(),
                          bed_from_source=p['bed_from_source'], **f,
                          volume_mm3=p['volume_mm3'], reference_bounds_mm=p['bounds_mm'],
                          provenance='cad/sources/so101/step/provenance.json' if stock else manifest_path,
                          print_check=check, placement_status='unverified_reference' if name == OPTIONAL else 'nominal_design',
                          release_approved=False))
    mount = selection['mount']
    if mount['id'] != OPTIONAL or not any(p['id'] == OPTIONAL and p['file'] == mount['file']
                                          and p['material'] == mount['material'] for p in m['parts']):
        raise ValueError('Wrist holder must match the selected custom STEP')
    expected_ids = {p['id'] for p in m['parts']}
    if ({p['id'] for p in parts} != expected_ids or len(parts) != len(expected_ids)
            or not set(STOCK) <= expected_ids or set(frames['parts']) != expected_ids):
        raise ValueError('Print inventory, frames and official arm selection must agree')
    return dict(schema_version=2, units='mm', robot_axes='-Y camera end, +Y battery end, +Z up',
                view_from_robot=VIEW_FROM_ROBOT.tolist(), metres_from_mm=METRES_FROM_MM.tolist(),
                inputs_sha256=hashes, frames=frames, parts=parts,
                unmodelled_hardware=[
                    dict(id='pi5_hat_stack', reason='Board and fastener models in guide hardware layer only; both GPIO headers unmated; separate USB links', geometry=None),
                    dict(id=selection['camera']['model'], reason='Nominal fit envelopes only; no calibrated extrinsics', geometry=None),
                    dict(id='harness_fasteners', reason='Partial leads and Pi/HAT fasteners in guide hardware layer only', geometry=None)],
                release_approved=False)
