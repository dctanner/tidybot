"""Write docs/preview.html: a picture sheet of the exported custom STEP parts.

Tessellation here is for pictures only.
"""
import json
import numpy as np
import build123d as b
from cad_common import xf
from release_step import ROOT, sha


def image(shape, direction):
    depth=np.array(direction,dtype=float);depth/=np.linalg.norm(depth)
    right=np.cross([0,0,1],depth);right/=np.linalg.norm(right);up=np.cross(depth,right)
    v,t=shape.tessellate(.08,.3)
    v=np.array([list(x) for x in v]);xy=np.column_stack((v@right,-v@up));lo=xy.min(0);hi=xy.max(0)
    scale=270/max(hi-lo);xy=(xy-(lo+hi)/2)*scale+[160,160]
    faces=[]
    for tri in t:
        points=v[list(tri)];normal=np.cross(points[1]-points[0],points[2]-points[0]);length=np.linalg.norm(normal)
        if length<1e-10 or normal@depth<=0:continue
        shade=.55+.45*float(normal@depth/length)
        color='#'+''.join(f'{int(c*shade):02x}' for c in (183,196,200))
        coords=' '.join(f'{x:.1f},{y:.1f}' for x,y in xy[list(tri)])
        faces.append((float(points.mean(0)@depth),f'<polygon points="{coords}" fill="{color}"/>'))
    return '<svg viewBox="0 0 320 320">'+''.join(s for _,s in sorted(faces))+'</svg>'


def main():
    manifest=json.loads((ROOT/'cad/generated/step-manifest.json').read_text())
    out=ROOT/'docs/preview.html'
    cards=[];shell_parts={}
    for p in manifest['parts']:
        if p['file'].startswith('cad/step/so101/'):continue
        path=ROOT/p['file'];assert sha(path)==p['sha256']
        shape=b.import_step(path)
        if p['id'] in ('body_shell','body_front_panel'):
            shell_parts[p['id']]=xf(shape,np.linalg.inv(p['bed_from_source']))
        svg=image(shape,[1,-1,1.2])
        note='Exterior face down.' if p['id']=='body_front_panel' else 'Roof down.' if p['id']=='body_shell' else 'As oriented for printing.'
        cards.append(f'<section id="{p["id"]}"><h2>{p["id"]}</h2>{svg}<p>{note} {p["material_label"]}.</p></section>')
    from cad_front_panel import robot, local, swing, SWING_DEG
    panel=shell_parts['body_front_panel']
    front_images = ROOT / 'docs/img/front-panel'
    front_images.mkdir(parents=True, exist_ok=True)
    for name, shape, direction in [
        ('closed', b.Compound(children=[shell_parts['body_shell'], panel]), [1,1,.6]),
        ('swing', b.Compound(children=[shell_parts['body_shell'], robot(swing(local(panel),SWING_DEG))]), [1,1,.6]),
        ('panel_inside', local(panel), [1,-1,-2]),
    ]:
        svg = image(shape, direction).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
        (front_images / (name + '.svg')).write_text(svg + '\n')
    review=[]
    for label,shown,view in [('Screwless front slot, closed',panel,[1,1,.6]),
                             (f'Front panel swung {SWING_DEG:.0f} degrees open (bench only)',robot(swing(local(panel),SWING_DEG)),[1,1,.6]),
                             ('Rear wall: bottom-open battery hatch and round on/off rocker',None,[-1,-1,.5])]:
        scene=shell_parts['body_shell'] if shown is None else b.Compound(children=[shell_parts['body_shell'],shown])
        review.append(f'<section><h2>{label}</h2>{image(scene,view)}<p>Exported parts in the robot frame. Hardware, camera and chassis are not drawn.</p></section>')
    revision=manifest['design_revision']
    out.write_text('''<!doctype html><meta charset="utf-8"><title>TidyBot printed parts preview</title>
<style>body{font:15px system-ui;background:#f2f3f4;color:#26333d;margin:30px}main{display:grid;grid-template-columns:repeat(3,minmax(250px,1fr));gap:18px}section{background:white;padding:14px;border-radius:10px}h2{font-size:17px}code{font-size:10px;overflow-wrap:anywhere}svg{width:100%}</style>
<h1>Pi 5 V1: front panel and rear battery access</h1><p>Revision <code>'''+revision+'''</code>. Prototype: not printed, fit-tested or independently reviewed. See <a href="FRONT_PANEL.md">front panel</a>, <a href="REAR_CONTROLS.md">rear controls</a> and <a href="STATUS.md">status</a>.</p><main>'''+''.join(review)+'''</main><h1>All custom parts, as exported for printing</h1><p>'''+str(len(cards))+''' custom parts, each in its own bed orientation; not a combined print plate. Visual tessellation only; the STEP files are the manufacturing source. The six official SO-101 arm parts are unchanged STL files and are not drawn here.</p><main>'''+''.join(cards)+'</main>\n')
    print(out)

if __name__=='__main__':main()
