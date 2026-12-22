"""Optional 1:1 button and jack fit strip cut from the exported rear wall."""
import argparse
import json
from pathlib import Path
from sample_pair import inspect
from service_params import ROOT, PANEL_PORTS, TAIL, WALL, b, box, cyl, hull_points, np, xf
from validate_ups import OUT, bounds, overlap, sha, load


def export(dest):
    dest.mkdir(parents=True,exist_ok=True)
    shell=load()['body_shell']
    row=next(q for q in json.loads((OUT/'step-manifest.json').read_text())['parts'] if q['id']=='body_shell')
    pose=np.array(row['bed_from_source'])
    # Keep the bores at the original print angle and layer phase. Only the
    # two end tabs are added to stabilise the isolated wall on the bed.
    x,z,_=PANEL_PORTS['button']
    x1=PANEL_PORTS['barrel'][0]
    centre=pose@np.array([(x+x1)/2,TAIL-WALL/2,z,1.])
    pose[:3,3]+=np.array([90-centre[0],90-centre[1],-round(centre[2]/.2)*.2+13])
    strip=xf(shell & box(x-14,x1+14,TAIL-5,TAIL+1,z-17,z+17),pose)
    strip &= box(0,180,0,180,0,26)
    lo,hi=bounds(strip)
    for start in (lo[0]+1.,hi[0]-3.):
        strip+=hull_points([(u,y,h) for u in (start,start+2.) for y,h in
                           [(82.,0.),(98.,0.),(98.,1.),(91.5,6.),(86.,6.),(82.,1.)]])
    if not strip.is_valid or len(strip.solids())!=1:raise ValueError('Invalid test strip')
    path=dest/'UPS-panel-test.step';brep=path.with_suffix('.brep')
    b.export_brep(strip,brep);inspect(brep)
    b.export_step(strip,path);inspect(path)
    test=b.import_step(path)
    if not test.is_valid or len(test.solids())!=1 or abs(test.volume-strip.volume)>.001:raise ValueError('Round trip')
    check=xf(test.solids()[0],np.linalg.inv(pose))
    for name,(x,z,d) in PANEL_PORTS.items():
        def plug(r):return cyl(r,WALL,'y',(x,TAIL-WALL,z))
        if overlap(plug(d/2),check)>1e-5 or (plug(d/2+2)-plug(d/2))-check:
            raise ValueError(name+' sample bore')
    path.with_suffix('.json').write_text(json.dumps(dict(source_sha256=sha(ROOT/row['file']),
        sample_sha256=sha(path),bed_from_robot=pose.tolist(),centres_xz_diameter_mm=PANEL_PORTS),indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest',type=Path)
    export(parser.parse_args().dest)
