"""1:1 pitched STS3215 fit sample from the released study chassis, not a robot part."""
import argparse
import json
from pathlib import Path
from sample_pair import inspect
from validate_ups import OUT, bounds, load, overlap, sha
from service_params import ROOT, TILT, ref, b, box, np, rrect_prism, xf


def export(dest):
    dest.mkdir(parents=True,exist_ok=True)
    chassis=load()['chassis']
    frame=TILT@ref.ROBOT_FROM_TOWER
    # A horizontal section below the lowest part of the seat keeps the
    # chassis layer direction. The central push-out hole is sample-only.
    block=chassis & box(-23.,23.,-16.,24.,78.,105.)
    push=xf(rrect_prism(-10.,10.,7.,21.,2.,82.,130.),frame)
    piece=block-push
    lo,hi=bounds(piece)
    offset=np.r_[90.-(lo[:2]+hi[:2])/2,-lo[2]]
    result=piece.translate(offset)
    if not result.is_valid or len(result.solids())!=1:raise ValueError('Disconnected tower sample')
    path=dest/'STS3215-seat.step'
    brep=path.with_suffix('.brep')
    b.export_brep(result,brep);inspect(brep)
    b.export_step(result,path);inspect(path)
    imported=b.import_step(path)
    if not imported.is_valid or len(imported.solids())!=1 or abs(imported.volume-piece.volume)>.001:
        raise ValueError('STEP round trip')
    check=imported.solids()[0].translate(-offset)
    gauge=box(-15.06,16.54,1.70,26.30,103.9,121.95)
    if overlap(check,xf(gauge,frame))>1e-5:raise ValueError('Undersize pocket')
    for delta in [(-.02,0,0),(.02,0,0),(0,-.02,0),(0,.02,0),(0,0,-.02)]:
        if overlap(check,xf(gauge.translate(delta),frame))<.1:raise ValueError('Missing wall or seat')
    info=dict(chassis_sha256=sha(ROOT/'cad/step/chassis.step'),sample_sha256=sha(path),
              manifest_sha256=sha(OUT/'step-manifest.json'),bed_offset_mm=offset.tolist(),
              dimensions_mm=(hi-lo).round(4).tolist(),clear_opening_mm=[31.6,24.6],
              note='Keep this orientation at 100%. Sample only; centre push-out hole not in chassis.')
    path.with_suffix('.json').write_text(json.dumps(info,indent=2)+'\n')
    print(path,info['dimensions_mm'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    export(parser.parse_args().output.resolve())
