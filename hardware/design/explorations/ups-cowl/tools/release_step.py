"""Isolated study export. Reuse TidyBot's bed, identity and geometry gates.

The changed parts live in this branch's design folder; never overwrite
current-consumers or the installed guide while the study is under review.
"""
from pathlib import Path
import sys,json,subprocess,os,argparse
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import build123d as b
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]/'tools'))
import release_step as native
from check_step import DEFAULT_CLI
from service_params import PARTS,ROOT,HW
from cad_common import xf

OUT=ROOT/'cad/step'
MANIFEST=ROOT/'cad/generated/step-manifest.json'


def build(name):
    if name.startswith('wheel_mount_'):
        from cad_socket import wheel_mount
        return wheel_mount(name.split('_')[-1])
    from cad_cowl import shell,camera_house
    from cad_frame import chassis,ups_adapter,camera_base
    return {'body_shell':shell,'camera_house':camera_house,'camera_base':camera_base,
            'chassis':chassis,'ups_adapter':ups_adapter}[name]()


def orient(name,shape):
    from service_params import PITCH_ROT
    # Undo the roof pitch before inversion so the full top sits on Z0.
    rot={'body_shell':np.diag([1.,-1.,-1.])@PITCH_ROT[:3,:3].T,
         'camera_house':native.RX90,'wheel_mount_left':native.RY90,
         'wheel_mount_right':native.RYM90}.get(name,np.eye(3))
    t=np.eye(4);t[:3,:3]=rot
    lo,hi=native.bounds(xf(shape,t))
    t[:3,3]=[90-(lo[0]+hi[0])/2,90-(lo[1]+hi[1])/2,-lo[2]]
    return xf(shape,t),t


def sources():
    paths=[*HERE.glob('cad_*.py'),HERE/'service_params.py',HERE/'release_step.py',*HW.glob('tools/cad_*.py')]
    paths.extend(HW/'tools'/f for f in ('params.py','datums.py','release_step.py','check_step.py'))
    return {str(p.relative_to(HW)):native.sha(p) for p in sorted(set(paths))}


def preflight(name):
    # Exact, bed-oriented solids; no mesh approximations. Keep runtime
    # separate from the severity policy for the large lofted shell.
    cache=HW/'.tmp/ups-cowl/preflight';cache.mkdir(parents=True,exist_ok=True)
    part,_=orient(name,build(name))
    if not (part.is_valid and len(part.solids())==1 and native.placement_ok(part)):
        raise ValueError(f'{name}: invalid geometry or exceeds bed limits')
    pre=cache/(name+'.brep'); b.export_brep(part,pre)
    report=cache/(name+'.json'); digest=native.sha(pre)
    if report.exists() and json.loads(report.read_text()).get('input')==digest:
        result=json.loads(report.read_text())['report']['results'][0]
    else:
        r=subprocess.run([DEFAULT_CLI,'check',str(pre),'--printer','bambu_a1_mini','--material','petg','--up','0','0','1','--format','json'],capture_output=True,text=True,timeout=1800)
        if r.returncode not in (0,1):raise RuntimeError(r.stderr+r.stdout)
        data=json.loads(r.stdout);result=data['results'][0]
        report.write_text(json.dumps(dict(input=digest,report=data)))
    if len(result['rules_run'])!=13:raise RuntimeError('Incomplete print check: '+name)
    print('preflight',name,result['status'],len(result['rules_run']),len(result['findings']),flush=True)
    for f in result['findings']:print(f['severity'],f['rule'],f.get('where'),f['message'],flush=True)
    return pre


def main():
    # With no --parts, revalidate the existing exports and refresh only source hashes.
    p=argparse.ArgumentParser();p.add_argument('--parts',nargs='+',choices=PARTS,default=[])
    p.add_argument('--preflight',action='store_true');args=p.parse_args()
    cache=HW/'.tmp/ups-cowl';cache.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True);MANIFEST.parent.mkdir(exist_ok=True,parents=True)
    rows=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        checked=dict(zip(args.parts,pool.map(preflight,args.parts)))
    if args.preflight:return
    for name in PARTS:
        raw=build(name); part,t=orient(name,raw)
        print(name,part.is_valid,len(part.solids()),native.bounds(part),flush=True)
        if not (part.is_valid and len(part.solids())==1 and native.placement_ok(part)):
            raise ValueError(f'{name}: invalid geometry or exceeds bed limits')
        path=OUT/(name+'.step')
        if name in args.parts:
            if not native.same_geometry(part,b.import_brep(checked[name])):
                raise ValueError('CAD changed since preflight: '+name)
            work=cache/path.name;part.label=name;b.export_step(part,work)
        else: work=path
        actual=b.import_step(work)
        if not (actual.is_valid and len(actual.solids())==1 and native.placement_ok(actual) and native.same_geometry(part,actual)):
            raise ValueError(f'{name}: STEP round-trip or placement failed')
        lo,hi=native.bounds(actual)
        rows.append(dict(id=name,file=str(path.relative_to(ROOT)),sha256=native.sha(work),material='petg',qty=1,
                         bed_from_source=t.tolist(),bed_extents_xyz_mm=(hi-lo).tolist(),volume_mm3=actual.volume))
    if not args.preflight:
        for name in args.parts:os.replace(cache/(name+'.step'),OUT/(name+'.step'))
        record=dict(design_revision='tidybot-r1 / UPS and cowl study',units='mm',up=[0,0,1],printer='bambu_a1_mini',
                    scope='Changed parts only; unqualified branch study, not a release.',parts=rows,
                    generator_sources_sha256=sources())
        MANIFEST.write_text(json.dumps(record,indent=2)+'\n')

if __name__=='__main__':main()
