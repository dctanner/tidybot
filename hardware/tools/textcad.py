#!/usr/bin/env python3
"""Catalogue and derived exports for the build guide and simulator.

Use .venv-cad for `frames`, `catalogue` and `guide`; use tools/text_to_cad_env.sh
with .venv-texttocad for `export`. Each export is written to a new named
snapshot directory and never overwritten. The STEP files themselves are
written only by release_step.py.
"""
from __future__ import annotations
import argparse
import json
from importlib.metadata import version
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import numpy as np
from textcad_catalog import ROOT, CATALOGUE, build_catalogue, read_catalogue, sha, verify_hashes

EXPORT_ROOT = ROOT / 'cad/generated/current-model/exports'


def dump(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def stl_check(path):
    """Binary STL topology screen only, not the 13 exact-solid print checks."""
    data = path.read_bytes()
    count = int.from_bytes(data[80:84], 'little')
    if len(data) != 84 + 50*count or not count:
        raise ValueError('Invalid/empty binary STL: ' + str(path))
    dtype = np.dtype([('normal', '<f4', (3,)), ('points', '<f4', (3, 3)), ('attribute', '<u2')])
    triangles = np.frombuffer(data, dtype=dtype, offset=84)['points'].astype(float)
    if not np.isfinite(triangles).all():
        raise ValueError('Non-finite mesh')
    vertices, indices = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    faces = indices.reshape(-1, 3)
    area2 = np.linalg.norm(np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]), axis=1)
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return dict(triangles=count, degenerate_triangles=int((area2 == 0).sum()),
                boundary_edges=int((counts == 1).sum()), nonmanifold_edges=int((counts > 2).sum()),
                watertight=bool(np.all(counts == 2) and np.all(area2 > 0)),
                bounds_mm=[vertices.min(axis=0).tolist(), vertices.max(axis=0).tolist()])


def verify_export(path):
    receipt = json.loads((Path(path) / 'receipt.json').read_text())
    verify_hashes(receipt['inputs_sha256'])
    for file, digest in receipt['outputs_sha256'].items():
        target = Path(path) / file
        if Path(file).is_absolute() or '..' in Path(file).parts or target.resolve() != Path(path).resolve()/file or sha(target) != digest:
            raise ValueError('Changed/unsafe output: ' + file)
    return receipt


def export(args):
    if sys.version_info[:2] != (3, 14):
        raise ValueError('Native export requires the isolated pinned Python 3.14 runtime')
    for line in (ROOT/'requirements-texttocad.lock').read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            package, expected = line.split('==')
            if version(package) != expected:
                raise ValueError('Native runtime package differs from lock: ' + package)
    catalogue = read_catalogue()
    by_id = {p['id']: p for p in catalogue['parts']}
    ids = args.parts or list(by_id)
    if len(ids) != len(set(ids)) or set(ids)-set(by_id):
        raise ValueError('Unknown/duplicate selected part IDs')
    target = (EXPORT_ROOT / args.name).resolve()
    if not target.is_relative_to(EXPORT_ROOT.resolve()) or target == EXPORT_ROOT.resolve() or target.exists():
        raise ValueError('Export must be a new named directory inside ' + str(EXPORT_ROOT))
    if args.frame == 'bed' and 'glb' in args.formats and any(by_id[n]['kind'] != 'custom' for n in ids):
        raise ValueError('Official bed GLB refused: reference STEP orientation is not the selected STL orientation')
    if args.assembly and args.frame != 'robot':
        raise ValueError('Assembly GLB requires robot-frame output')
    pose = json.loads(args.pose) if args.pose else {}
    # Validate the full pose even for a selection consisting of static parts.
    from textcad_catalog import link_poses, require_placement
    link_poses(catalogue, pose)
    if args.frame in ('link', 'robot'):
        for name in ids:
            require_placement(by_id[name], allow_unverified_reference=args.allow_unverified_reference)
    if pose and args.frame != 'robot':
        raise ValueError('Poses require robot-frame output')
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.pending-', dir=target.parent))
    inputs = dict(catalogue['inputs_sha256'])
    for p in [CATALOGUE, ROOT/'tools/textcad_native.py', ROOT/'tools/textcad.py', ROOT/'requirements-texttocad.lock']:
        inputs[str(p.relative_to(ROOT))] = sha(p)
    request = dict(parts=ids, frame=args.frame, formats=args.formats, pose=pose, assembly=args.assembly,
                   tolerance_mm=0.02, angle_degrees=5, inputs_sha256=inputs,
                   allow_unverified_reference=args.allow_unverified_reference,
                   placement_status={name: by_id[name]['placement_status'] for name in ids})
    dump(staging/'request.json', request)
    # A real zero-argument native model for every configuration, with file-backed
    # request inputs (not environment globals invisible to the upstream cache).
    script = '''from pathlib import Path
import json, sys
HERE = Path(__file__).resolve().parent
ROOT = next((p for p in HERE.parents
             if (p / 'tools/textcad_catalog.py').is_file()
             and (p / 'requirements-texttocad.lock').is_file()), None)
if ROOT is None:
    raise ValueError('Native model document must live inside its repository checkout')
sys.path.insert(0, str(ROOT / 'tools'))
from cad import model
from textcad_catalog import read_catalogue, verify_hashes
from textcad_native import part_shape, assembly_shape

def configured_part(name):
    request = json.loads((HERE / 'request.json').read_text())
    verify_hashes(request['inputs_sha256'])
    catalogue = read_catalogue()
    part = next(p for p in catalogue['parts'] if p['id'] == name)
    return part_shape(part, catalogue, request['frame'], request['pose'],
                      allow_unverified_reference=request['allow_unverified_reference'])

'''
    native = []
    for name in ids:
        # Part IDs come exclusively from the checked catalogue.
        if args.frame == 'bed' and by_id[name]['kind'] != 'custom':
            shutil.copyfile(ROOT/by_id[name]['selected']['file'], staging/(name+'.stl'))
            continue
        function = 'part_' + name.replace('-', '_')
        script += f'@model\ndef {function}():\n    return configured_part({name!r})\n\n'
        paths = ', '.join(f'HERE / {name+"."+f!r}' for f in args.formats)
        native.append(f'    model.export({function}(), {paths}, tolerance=0.02, angle=5)')
    if args.assembly:
        script += '''@model
def current_assembly():
    request = json.loads((HERE / 'request.json').read_text())
    verify_hashes(request['inputs_sha256'])
    return assembly_shape(read_catalogue(), request['parts'], request['pose'],
                          allow_unverified_reference=request['allow_unverified_reference'])

'''
        native.append("    model.export(current_assembly(), HERE / 'assembly.glb', tolerance=0.02, angle=5)")
    script += "if __name__ == '__main__':\n" + ('\n'.join(native) if native else '    pass') + '\n'
    (staging/'models.py').write_text(script)
    # Keep failed unpublished jobs in place for diagnosis; never publish partial success.
    completed = subprocess.run([sys.executable, str(staging/'models.py')], cwd=ROOT)
    if completed.returncode:
        raise RuntimeError(f'Native export exit {completed.returncode}; unpublished job: {staging}')
    verify_hashes(inputs)  # changes during generation cannot publish stale derivatives
    checks = {}
    for name in ids:
        p = by_id[name]
        path = staging/(name+'.stl')
        checks[name] = dict(print_check=p['print_check'], release_approved=False,
                            source=p['reference'], selected=p['selected'])
        if path.exists() and not (args.frame == 'bed' and p['kind'] != 'custom'):
            checks[name]['mesh'] = stl_check(path)
        else:
            checks[name]['mesh'] = None  # official bytes copied, not rechecked
    files = {p.name: sha(p) for p in staging.iterdir() if p.is_file()}
    receipt = dict(request, outputs_sha256=files, checks=checks,
                   runtime='cad/cad-server 0.11.8; build123d 0.13.0; OCCT 8.0.1',
                   status='derived_from_step_not_a_release')
    dump(staging/'receipt.json', receipt)
    os.rename(staging, target)
    print('Published', target.relative_to(ROOT), 'parts:', len(ids))
    if any(c['mesh'] and not c['mesh']['watertight'] for c in checks.values()):
        print('A derived STL is not a closed mesh; slice that part from its STEP file', file=sys.stderr)
        return 1
    if args.frame == 'bed' and any(c['print_check'].get('exit') == 1 for c in checks.values()):
        print('Some parts have fail-level print-check findings; see docs/PRINT_CHECK_FINDINGS.md', file=sys.stderr)
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('frames', help='Write kinematic frames from datums.py (.venv-cad)')
    sub.add_parser('catalogue', help='Build the inventory from the manifest, print-check records and frames')
    guide = sub.add_parser('guide', help='Generate or verify the build guide data')
    guide.add_argument('action', choices=['generate', 'verify'])
    verify = sub.add_parser('verify', help='Fail if the catalogue or an export is out of date')
    verify.add_argument('--export', type=Path)
    ex = sub.add_parser('export', help='Native model.export, immutable selective snapshot')
    ex.add_argument('--name', required=True)
    ex.add_argument('--parts', nargs='+')
    ex.add_argument('--frame', choices=['bed', 'source', 'link', 'robot'], default='bed')
    ex.add_argument('--formats', nargs='+', choices=['stl', 'glb'], default=['stl'])
    ex.add_argument('--allow-unverified-reference', action='store_true',
                    help='Explicitly include unverified link/robot reference placement; not fitted geometry')
    ex.add_argument('--pose', help='Joint-name -> radians JSON; robot frame only')
    ex.add_argument('--assembly', action='store_true', help='Also export a named-node assembly.glb in robot frame')
    args = parser.parse_args()
    if args.command == 'frames':
        from textcad_frames import main as frames
        frames()
    elif args.command == 'catalogue':
        c = build_catalogue()
        CATALOGUE.parent.mkdir(parents=True, exist_ok=True)
        tmp = CATALOGUE.with_suffix('.tmp')
        dump(tmp, c)
        os.replace(tmp, CATALOGUE)
        print(f"Catalogue: {len(c['parts'])} selected prints; no release approval")
    elif args.command == 'guide':
        if args.action == 'generate':
            from guide_export import build
            build()
        else:
            from guide_validate import validate
            validate()
    elif args.command == 'verify':
        read_catalogue()
        if args.export:
            verify_export(args.export)
        print('Catalogue and export hashes are current (integrity only, not an approval)')
    else:
        return export(args)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
