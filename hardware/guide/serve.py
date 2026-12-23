#!/usr/bin/env python3
"""Local read-only guide server. Exact current selected/derived download allowlist.

Stdlib only. Startup fails closed on stale bound inputs; file requests reject
symlinks (including in-root links), traversal, unlisted and missing files.
"""
import argparse
import hashlib
import http.server
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'guide'
STUDY = 'design/explorations/ups-cowl'
ASSETS = 'guide/data/ups-cowl'


def checked_path(root, relative):
    p = Path(relative)
    if p.is_absolute() or '..' in p.parts or not relative or '\\' in relative:
        raise ValueError('Unsafe path')
    target = root / p
    if target.resolve() != root.resolve() / p or not target.is_file():
        raise ValueError('Missing file or symlink')
    return target


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download_allowlist(root=ROOT):
    doc = json.loads(checked_path(root, 'guide/data/guide.json').read_text())
    for path, expected in doc['generated']['sources'].items():
        if digest(checked_path(root, path)) != expected:
            raise ValueError('Stale guide input: ' + path + '; run textcad.py guide generate')
    catalogue = json.loads(checked_path(root, 'cad/generated/current-model/catalogue.json').read_text())
    by_id = {p['id']: p for p in catalogue['parts']}
    manifest = json.loads(checked_path(root,'cad/generated/step-manifest.json').read_text())
    if set(by_id)!={p['id'] for p in manifest['parts']} or len(by_id)!=len(manifest['parts']):
        raise ValueError('Incomplete source inventory')
    for old in ('body_front_panel','gemini_holder'):
        del by_id[old]
    changed={'chassis','body_shell','camera_base','camera_house','ups_adapter',
             'wheel_mount_left','wheel_mount_right'}
    source=STUDY+'/cad/generated/step-manifest.json'
    inventory=json.loads(checked_path(root,source).read_text())['parts']
    receipt=json.loads(checked_path(root,ASSETS+'/receipt.json').read_text())
    if (len(inventory)!=len(changed) or {p['id'] for p in inventory}!=changed
            or receipt['manifest_sha256']!=digest(checked_path(root,source))):
        raise ValueError('Incomplete or stale UPS-cowl inventory')
    for p in inventory:
        name=p['id']
        if p['file']!='cad/step/'+name+'.step':raise ValueError('Unexpected study download')
        by_id[name]=dict(kind='custom',selected=dict(file=STUDY+'/'+p['file'],sha256=p['sha256']),
                         provenance=source,print_check=dict(file=f'{STUDY}/cad/generated/print-check/{name}.json'))
    selected={k:p['selected'] for k,p in by_id.items()}

    def study_asset(path,basename,frame,step=None):
        record=receipt['outputs'].get(path,{})
        if (path!=ASSETS+'/'+basename or record.get('frame')!=frame or record.get('source')!=step
                or record.get('sha256')!=doc['generated']['sources'].get(path)):
            raise ValueError('Unbound UPS-cowl derivative: '+path)

    def derivative(path, basename, frame):
        candidate = Path(path)
        if candidate.name != basename or str(candidate.parent.parent) != 'cad/generated/current-model/exports':
            raise ValueError('Not a named current derivative snapshot')
        receipt_path = str(candidate.parent/'receipt.json')
        receipt = json.loads(checked_path(root, receipt_path).read_text())
        if receipt['frame'] != frame or receipt['outputs_sha256'].get(basename) != doc['generated']['sources'].get(path):
            raise ValueError('Derivative is not bound to the required native frame')
    if (not selected or len(doc['prints']) != len(selected)
            or {p['id'] for p in doc['prints']} != set(selected)):
        raise ValueError('Expected the complete current print inventory')
    allow = {}
    for p in doc['prints']:
        if selected.get(p['id']) != dict(file=p['file'], sha256=p['sha256']):
            raise ValueError('Download differs from catalogue')
        original = by_id[p['id']]
        if p['id'] in changed:
            study_asset(p['preview'],p['id']+'.stl','bed',p['sha256'])
        elif original['kind'] == 'custom':
            derivative(p['preview'], p['id']+'.stl', 'bed')
        elif p['preview'] != p['file']:
            raise ValueError('Official preview must use selected original bytes')
        allow[p['file']] = p['sha256']
        allow[p['preview']] = p['preview_sha256']
        for evidence in [original['provenance'], original['print_check'].get('file')]:
            if evidence: allow[evidence] = doc['generated']['sources'][evidence]
        for mat in ('petg', 'pla'):
            entry = (p.get('bambu') or {}).get(mat)
            if entry:
                for kind in ('process', 'filament'):
                    allow[entry[kind]['file']] = entry[kind]['sha256']
    bambu = doc.get('bambu') or {}
    for extra in [bambu.get('readme'), bambu.get('index')]:
        if extra: allow[extra] = doc['generated']['sources'][extra]
    asset = doc['generated']['assembly']
    study_asset(asset['file'], 'assembly.glb', 'robot')
    allow[asset['file']] = asset['sha256']
    hardware = doc['generated']['hardware']
    study_asset(hardware['file'],'hardware.glb','robot')
    allow[hardware['file']] = hardware['sha256']
    for name in ('01-One-piece-shell.jpg','Fit-surround.mp4','02-Layout.jpg','03-Adapter.jpg','04-Service.jpg','06-Camera-house.jpg','UPS-removal.mp4',
                 '07-Tower-anchor.jpg','08-Wheel-wall.jpg','09-UPS-panels.jpg','10-Wire-guards.jpg','11-Low-stack.jpg',
                 '12-Rear-clips.jpg','Rear-clip.mp4','13-Rear-controls.jpg','14-Inward-USB.jpg','15-Tower-opening.jpg',
                 '16-Socket-access.jpg','17-Servo-seat.jpg'):
        image=STUDY+'/'+name
        allow[image]=doc['generated']['sources'][image]
    fit=STUDY+'/cad/generated/orbbec-fit.json'
    allow[fit]=doc['generated']['sources'][fit]
    # Only source documents actually bound to this guide, not private markdown.
    allow.update({p: h for p, h in doc['generated']['sources'].items() if p.endswith('.md') and
                  (p.startswith('docs/') or p in {'BOM.md', 'POWER.md', 'PRINTING.md', 'cad/bambu/README.md',
                   'cad/vendor/so101/optional/wrist_cam_README.md'})})
    for path, expected in allow.items():
        if expected != doc['generated']['sources'].get(path) or digest(checked_path(root, path)) != expected:
            raise ValueError('Unbound/changed download: ' + path)
    return allow


mimetypes.add_type('model/gltf-binary', '.glb')
mimetypes.add_type('model/stl', '.stl')
mimetypes.add_type('model/3mf', '.3mf')
mimetypes.add_type('model/step', '.step')
mimetypes.add_type('application/json', '.json')
mimetypes.add_type('text/javascript', '.js')


class Handler(http.server.SimpleHTTPRequestHandler):
    downloads = {}
    static_files = {'index.html', 'app.js', 'app.css', 'wrist-mount.png', 'wheel-mount.png', 'data/guide.json'} | {
        str(p.relative_to(APP)) for p in (APP/'vendor').glob('*.js')}

    def translate_path(self, url):
        denied = str(APP/'__denied__')
        try:
            path = urllib.parse.unquote(urllib.parse.urlsplit(url).path, errors='strict')
            if not path.startswith('/') or path.startswith('//') or '%' in path or '\\' in path or '\x00' in path:
                return denied
            path = path[1:] or 'index.html'
            if any(p in ('', '.', '..') for p in path.split('/')): return denied
            if path in self.downloads:
                target = checked_path(ROOT, path)
                if digest(target) != self.downloads[path]: return denied
                return str(target)
            if path in self.static_files:
                return str(checked_path(APP, path))
        except (ValueError, OSError, UnicodeError):
            pass
        return denied

    def send_head(self):
        m = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', '').strip())
        path = self.translate_path(self.path)
        if not m or not (m[1] or m[2]) or not os.path.isfile(path): return super().send_head()
        size = os.path.getsize(path)
        if m[1]: start, end = int(m[1]), min(int(m[2]), size - 1) if m[2] else size - 1
        else: start, end = max(0, size - int(m[2])), size - 1
        if start > end or start >= size:
            self.send_response(416); self.send_header('Content-Range', f'bytes */{size}'); self.end_headers(); return None
        f = open(path, 'rb'); f.seek(start)
        self.send_response(206); self.send_header('Content-Type', self.guess_type(path))
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}'); self.send_header('Content-Length', str(end-start+1))
        self.end_headers(); self._remaining = end-start+1
        return f

    def copyfile(self, src, dst):
        n = getattr(self, '_remaining', None); self._remaining = None
        if n is None: return shutil.copyfileobj(src, dst)
        while n > 0:
            b = src.read(min(65536, n))
            if not b: break
            dst.write(b); n -= len(b)

    def end_headers(self):
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('X-Content-Type-Options', 'nosniff')
        super().end_headers()

    def list_directory(self, path):
        self.send_error(404); return None

    def log_message(self, fmt, *a):
        if os.environ.get('VIEWER_LOG'): super().log_message(fmt, *a)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8770)
    ap.add_argument('--host', default='127.0.0.1')
    args = ap.parse_args()
    Handler.downloads = download_allowlist()
    srv = http.server.ThreadingHTTPServer((args.host, args.port), Handler)
    print(f'TidyBot local guide on {args.host}:{args.port}; exact current downloads only')
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()
