"""Cut a 1:1 shell clip or UPS tower screw fit pair from the analytic STEP solids.

From hardware/: .venv-cad/bin/python -B design/explorations/ups-cowl/tools/sample_pair.py /tmp/fit
The samples do not replace the full-size parts or test overall stiffness.
"""
import argparse
import json
import subprocess
from pathlib import Path
from validate_ups import OUT, bounds, load, overlap, sha
from service_params import ROOT, b, box, np, xf, ups_screw, UPS_APPROACH, UPS_GRIP, UPS_RECESS
from params import TAP_D, TAP_L, TAP_PILOT_R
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


def check_tower(sample):
    tray=sample['ups_adapter']
    wall=sample['chassis']
    travel=([(d,0) for d in np.linspace(0,UPS_APPROACH,17)]+
            [(UPS_APPROACH,h) for h in np.linspace(0,28,15)])
    for d,h in travel:
        if overlap(tray.translate((0,d,h)),wall)>1e-5:
            raise ValueError(f'Blocked at slide {d}, lift {h}')
    screw=ups_screw()
    expected=np.pi*((TAP_D/2)**2-TAP_PILOT_R**2)*(TAP_L-UPS_GRIP+UPS_RECESS)
    if abs(overlap(screw,wall)-expected)>1e-4 or overlap(screw,tray)>1e-5:
        raise ValueError('Unexpected pilot engagement or head interference')
    if overlap(screw.translate((0,-.1,0)),tray)<.5:
        raise ValueError('Missing countersink seat')


def export(dest,location):
    dest.mkdir(parents=True,exist_ok=True)
    parts=load()
    data=json.loads((OUT/'step-manifest.json').read_text())
    side=location=='side'
    if location=='tower':
        crops={'chassis':box(-6.9,6.9,11.5,25,50,77),'ups_adapter':box(-17,17,17,31,48,77)}
    else:
        # Include the whole receiver root and the hook. Retain the front
        # corner on the side sample for bed stability.
        crop=box(66,86,-87,-37.5,15,110) if side else box(28,86,71.95,90,15,110)
        crops={'chassis':crop,'body_shell':crop}
    sample={};receipt={}
    for row in data['parts']:
        name=row['id']
        if name not in crops:continue
        filename=dest/(location+'-'+name+'.step')
        pose=np.array(row['bed_from_source'])
        cropped=parts[name] & crops[name]
        if location=='tower' and name=='chassis':
            # A sample-only plinth below the interface replaces the missing
            # tower and floor. No material added in the pilot or seat.
            cropped+=box(-8,8,10,22,48.5,51.2)
        piece=xf(cropped,pose)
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
        sample[name]=xf(test.solids()[0],np.linalg.inv(pose))
        print(name,'XYZ',(hi-lo).round(3),'bed area',sum(f.area for f in test.faces() if abs(f.center().Z)<1e-5 and f.normal_at().Z<-.99))
        receipt[name]=dict(input_sha256=sha(ROOT/row['file']),step_sha256=sha(filename),bed_from_robot=pose.tolist())
    if location=='tower':
        check_tower(sample)
    else:
        for dz,contact in [(0,False),(.08,side),(.15,True),(2,True),(4,True),(5,False)]:
            v=overlap(sample['chassis'],sample['body_shell'].translate((0,0,dz)))
            print('lift',dz,'rigid contact mm³',round(v,5))
            if (v>1e-5)!=contact:raise ValueError('Unexpected fit')
    (dest/(location+'-fit-pair.json')).write_text(json.dumps(receipt,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--location',choices=['rear','side','tower'],default='rear')
    args=parser.parse_args()
    export(args.output.resolve(),args.location)
