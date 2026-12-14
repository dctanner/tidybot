"""Export a portable assembled robot GLB from the exact two guide layers (.venv-cad)."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]

def assemble(dest):
    guide = json.loads((ROOT/'guide/data/guide.json').read_text())
    parts = guide['parts']; result = trimesh.Scene(); seen = set()
    for key in ('assembly', 'hardware'):
        record = guide['generated'][key]; path = ROOT/record['file']
        if hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
            raise ValueError('Guide is stale: '+str(path))
        scene = trimesh.load(path, force='scene', process=False)
        for node in scene.graph.nodes_geometry:
            transform, geometry = scene.graph[node]; meta = parts[node]
            if meta['reference_only']: continue
            if node in seen: raise ValueError('Duplicate node: '+node)
            seen.add(node); mesh = scene.geometry[geometry].copy()
            mesh.apply_transform(np.asarray(meta['view_correction']) @ transform)
            if key == 'assembly':
                mesh.visual = trimesh.visual.ColorVisuals(mesh,face_colors=([78,88,96,255] if meta['color']=='graphite' else [229,225,215,255]))
            result.add_geometry(mesh, node_name=node, geom_name=node)
    expected = set(guide['steps'][-1]['scene']['nodes'])
    if seen != expected or not {'hw_pi5','hw_hat','hw_ddsm_hat','hw_pack','hw_button','battery_hatch','battery_deck'} <= seen:
        raise ValueError('Incomplete Pi/HAT robot')
    if {'hw_bms','hw_pad','hw_pack_foam'} & seen:raise ValueError('Unexpected battery hardware')
    dest.parent.mkdir(parents=True, exist_ok=True); result.export(dest)
    print(f'{dest}: {len(seen)} installed guide objects; Y-up metres; optional wrist reference excluded')

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('dest',type=Path);assemble(p.parse_args().dest)
