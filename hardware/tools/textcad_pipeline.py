#!/usr/bin/env python3
"""Regenerate or verify the build guide and CAD exports from the catalogue.

`generate --refresh TAG` first writes four new export snapshots (print STLs,
link meshes, assembly GLB, mechanism). Exit 1 means an export has a finding
(an open mesh or a fail-level print-check); outputs are still complete.
Plain `generate` reuses the selected snapshots. `verify` only checks hashes.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from textcad_catalog import ROOT, read_catalogue
from textcad import verify_export
from textcad_paths import selected, SELECTION


def run(args, allowed=(0,)):
    p = subprocess.run([str(x) for x in args], cwd=ROOT)
    if p.returncode not in allowed:
        raise RuntimeError(f'Command failed ({p.returncode}): {args}')
    return p.returncode


def refresh(tag):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', tag):
        raise ValueError('Refresh tag must be a fresh simple name')
    paths = {k: f'cad/generated/current-model/exports/{tag}-{k}' for k in ('links', 'prints', 'assembly', 'mechanism')}
    if any((ROOT / p).exists() for p in paths.values()):
        raise ValueError('Refresh paths already exist; choose a fresh tag')
    py = ROOT / '.venv-texttocad/bin/python'
    wrapper = ['sh', 'tools/text_to_cad_env.sh', py]
    recorder = [sys.executable, 'tools/textcad_record.py']
    status = 0
    try:
        for kind, frame in [('links', 'link'), ('prints', 'bed'), ('assembly', 'robot')]:
            args = ['tools/textcad.py', 'export', '--name', Path(paths[kind]).name, '--frame', frame,
                    '--formats', 'glb' if kind == 'assembly' else 'stl']
            if kind in ('links', 'assembly'):
                # Include the wrist camera mount at its nominal, unverified joint.
                args += ['--allow-unverified-reference']
            if kind == 'assembly':
                # Match the open-arm chassis review view. Display only, not a control target.
                args += ['--assembly', '--pose', '{"shoulder_lift":0.08,"elbow_flex":0.45,"wrist_flex":0.455,"wrist_roll":0,"gripper":0.34}']
            code = run(recorder + [tag+'-'+kind] + wrapper + args, (0, 1))
            verify_export(ROOT / paths[kind])  # exit 1 requires complete verifiable output
            status |= code
        run(recorder + [tag+'-mechanism'] + wrapper + ['sim/native_model.py', paths['mechanism']])
        verify_export(ROOT / paths['mechanism'])
    finally:
        run(['sh', 'tools/text_to_cad_env.sh', ROOT / '.venv-texttocad/bin/cad', 'stop'])
    # Publish selection only after all four verified native exports exist.
    SELECTION.write_text(json.dumps(paths, indent=2)+'\n')
    return status


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=['generate', 'verify'])
    ap.add_argument('--refresh', metavar='TAG', help='Fresh native export tag; generate only')
    args = ap.parse_args()
    if args.refresh and args.command != 'generate':
        ap.error('--refresh requires generate')
    read_catalogue()
    status = refresh(args.refresh) if args.refresh else 0
    for path in selected().values():
        verify_export(path)
    if args.command == 'generate':
        run([ROOT / '.venv-cad/bin/python', 'tools/guide_hardware.py'])
        run([ROOT / '.venv-cad/bin/python', 'tools/textcad.py', 'guide', 'generate'])
    run([ROOT / '.venv-cad/bin/python', 'tools/textcad.py', 'guide', 'verify'])
    print('Catalogue, export snapshots and guide agree (integrity only, not a release).')
    if status:
        print('An export reported findings (exit 1); see its receipt.json.')
    return status


if __name__ == '__main__':
    raise SystemExit(main())
