"""Cut an optional 1:1 rear or side fit pair from the analytic STEP solids.

From hardware/: .venv-cad/bin/python -B design/explorations/ups-cowl/tools/sample_pair.py /tmp/fit
The samples do not replace the full-size parts or test overall stiffness.
"""
import argparse
import json
import subprocess
from pathlib import Path
from validate_ups import OUT, bounds, load, overlap, sha
from service_params import ROOT, b, box, np, xf
from check_step import DEFAULT_CLI


def inspect(path):
    report=subprocess.run([DEFAULT_CLI,'check',str(path),'--printer','bambu_a1_mini',
        '--material','petg','--up','0','0','1','--format','json'],capture_output=True,text=True,timeout=600)
    if report.returncode not in (0,1):raise RuntimeError(report.stderr+report.stdout)
    data=json.loads(report.stdout)
    path.with_suffix(path.suffix+'.json').write_text(json.dumps(data,indent=2)+'\n')
    result=data['results'][0]
    print(path.name,result['status'],len(result['rules_run']),'rules')
    for f in result['findings']:print(f['severity'],f['rule'],f.get('where'),f['message'])
    if report.returncode or len(result['rules_run'])!=13:raise ValueError('Fit coupon check failed')


def export(dest,location):
    dest.mkdir(parents=True,exist_ok=True)
    parts=load()
    data=json.loads((OUT/'step-manifest.json').read_text())
    # Both crops include the whole receiver root and its original hook.
    side=location=='side'
    # Keep the front corner on the side sample for bed stability.
    crop=box(66,86,-87,-37.5,15,110) if side else box(28,86,71.95,90,15,110)
    sample={};receipt={}
    for row in data['parts']:
        name=row['id']
        if name not in ('body_shell','chassis'):continue
        filename=dest/(location+'-'+name+'.step')
        pose=np.array(row['bed_from_source'])
        piece=xf(parts[name] & crop,pose)
        if name=='body_shell':
            # Remove the roof at an integral number of 0.2 mm layers. The
            # tapered brace and its complete attachment remain intact.
            piece &= box(0,180,0,180,32 if side else 64,110)
        lo,hi=bounds(piece)
        offset=np.r_[90-(lo[:2]+hi[:2])/2,-lo[2]]
        pose[:3,3]+=offset
        piece=piece.translate(offset)
        if not piece.is_valid or len(piece.solids())!=1:raise ValueError(name)
        brep=filename.with_suffix('.brep')
        b.export_brep(piece,brep);inspect(brep)
        b.export_step(piece,filename);inspect(filename)
        test=b.import_step(filename)
        if not test.is_valid or len(test.solids())!=1 or abs(test.volume-piece.volume)>.001:raise ValueError(name)
        sample[name]=xf(test,np.linalg.inv(pose))
        print(name,'XYZ',(hi-lo).round(3),'bed area',sum(f.area for f in test.faces() if abs(f.center().Z)<1e-5 and f.normal_at().Z<-.99))
        receipt[name]=dict(input_sha256=sha(ROOT/row['file']),step_sha256=sha(filename),bed_from_robot=pose.tolist())
    for dz,contact in [(0,False),(.08,side),(.15,True),(2,True),(4,True),(5,False)]:
        v=overlap(sample['chassis'],sample['body_shell'].translate((0,0,dz)))
        print('lift',dz,'rigid contact mm³',round(v,5))
        if (v>1e-5)!=contact:raise ValueError('Unexpected fit')
    (dest/(location+'-fit-pair.json')).write_text(json.dumps(receipt,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--location',choices=['rear','side'],default='rear')
    args=parser.parse_args()
    export(args.output.resolve(),args.location)
