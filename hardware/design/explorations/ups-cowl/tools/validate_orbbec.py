"""Gemini 335 V2 only: compare the manufacturer's STEP to the released prints.

Input is the unmodified STEP or Orbbec's CAD ZIP. The report contains
measurements and input digests only. No vendor geometry is published.
"""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, is_zipfile

from OCP.TopAbs import TopAbs_SHELL, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from validate_ups import OUT, bounds, load, overlap, sha
from service_params import (BACK, CAM_FACE, CAM_Z, CAM_SCREWS, PORT_X, PORT_Y,
                            ROOT, b, box, camera_button, cyl, elbow, move, np, xf)
from cad_gemini_fit import opening,STATIONS,side_cam
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.gp import gp_Pnt,gp_Lin,gp_Dir

URL='https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip'
STEP_SHA='961a73e2a50331cdc291be19b2b395589f501903e730805591b2d34c1d1e0f81'
MEMBER='[3D][STP]Gemini 2 Gemini 335 Asm with FOV_V2.0_20241107.stp'
REPORT=OUT/'orbbec-fit.json'
# Orbbec X is robot X, vendor Y is up, +Z looks out through the nose.
# The front datum is +11.35; the rear mounting surface is -18.65.
POSE=move(0,CAM_FACE+11.35,CAM_Z) @ np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1.]])


def vendor(path):
    if is_zipfile(path):
        with ZipFile(path) as archive:
            entries=[f for f in archive.infolist() if Path(f.filename).name==MEMBER]
            if len(entries)!=1 or entries[0].file_size!=13658740:
                raise ValueError('Use the Orbbec Gemini 335 V2.0 CAD archive')
            data=archive.read(entries[0])
    else:
        data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=STEP_SHA:
        raise ValueError('Not the pinned Orbbec Gemini 335 V2.0 STEP; no substitution allowed')
    with TemporaryDirectory() as tmp:
        source=Path(tmp)/'335.stp'
        source.write_bytes(data)
        return xf(b.import_step(source),POSE)


def report(path):
    parts=load()
    base,trim=parts['camera_base'],parts['camera_house']
    camera=vendor(path)
    solids=camera.solids()
    if len(solids)!=12 or not all(s.is_valid for s in solids):
        raise ValueError('Expected 12 valid Gemini 335 V2 solids')
    # The open shells in the STEP are not bulk material. Keep them for
    # separate checks instead of treating optical cones as solid lenses.
    ex=TopExp_Explorer(camera.wrapped,TopAbs_SHELL,TopAbs_SOLID)
    surfaces=[]
    while ex.More():
        surfaces.append(b.Shell(b.downcast(ex.Current())))
        ex.Next()
    case=max(solids,key=lambda s:len(s.faces()))
    checks=[]
    def add(label,ok,**data):
        checks.append(dict(check=label,ok=bool(ok),**data))
        if not ok:print('FAIL',checks[-1],flush=True)
    def clear(label,s,t):
        v=overlap(s,t)
        add(label,v<1e-5,overlap_mm3=round(v,7))
    lo,hi=bounds(case)
    add('unscaled housing datums',np.allclose([lo[1],hi[1]],[CAM_FACE,BACK],atol=.0001,rtol=0),
        bounds_mm=[lo.round(5).tolist(),hi.round(5).tolist()])
    plug=elbow()
    for i,s in enumerate(solids):
        for k,part in [('camera_base',base),('camera_house',trim),('USB elbow gauge',plug)]:
            clear(f'solid {i} / {k}',s,part)
    print('All 12 solids checked in installed pose',flush=True)
    # The tapered opening widens towards the back. Over each ruled
    # interval the upper arcs move out and up; their radius may drop by
    # at most the smaller centre shift. This nests the sections, so a
    # forward translation of the sleeve only increases aperture clearance.
    # Below the open sill the clip fingers are checked independently.
    for (y,h,t),(y1,h1,t1) in zip(STATIONS,STATIONS[1:]):
        travel=t1-t
        add(f'nested opening Y{y} to {y1}',y1>y and h1>=h and travel>=0 and
            h1-h+3.16*travel-3.05*travel>=0)
    detent=side_cam()
    open_above=opening() & box(-60,60,-80,-30,89.06,130)
    clear('only rear detents inside V2 trim opening',
          open_above-detent-detent.mirror(b.Plane.YZ),trim)
    # Bound the actual detents through the full slide. Their motion is
    # parallel to Y; outward flex only increases housing clearance.
    for sign in (-1,1):
        tip=trim & open_above & box(*sorted((sign*44.,sign*46.)),-40.,-33.,92.,99.)
        low,high=bounds(tip)
        sweep=box(low[0],high[0],low[1]-60.,high[1],low[2],high[2])
        for label,obj,limit in [('camera',b.Compound(children=solids),.4),('elbow',plug,1.)]:
            gap=sweep.distance_to(obj)
            add(f'rear detent {sign} continuous slide / {label}',gap>=limit,gap_mm=round(gap,5))
    add('fingers below camera',lo[2]-89.06>.4,gap_mm=round(lo[2]-89.06,5))
    inset=opening(.05)
    for i,s in enumerate(solids):
        excess=s-inset
        vol=sum(abs(q.volume) for q in excess.solids()) if excess else 0.
        add(f'solid {i} / continuous surround slide',vol<1e-5,excess_mm3=round(vol,7))
    distance=case.distance_to(trim)
    add('housing to surround',distance>=.40,gap_mm=round(distance,5))
    # Independent V2 section samples: a non-colliding box would fail the
    # maximum gap here. Measure the STEP surfaces, not source parameters.
    def scanner(part):
        probe=IntCurvesFace_ShapeIntersector()
        probe.Load(part.wrapped,1e-6)
        return probe
    sensor,rim=scanner(case),scanner(trim)
    def trace(probe,point,direction):
        probe.Perform(gp_Lin(gp_Pnt(*point),gp_Dir(*direction)),0,24)
        return [probe.WParameter(i) for i in range(1,probe.NbPnt()+1)]
    for y in (-68.7,-67.,-65.,-63.,-62.,-60.,-58.,-55.,-52.,-50.):
        gaps=[]
        for sign in (-1,1):
            for theta in np.linspace(-1.5 if y<-61.5 else 0.,1.5,17):
                axis=(sign*np.cos(theta),0.,np.sin(theta))
                start=(32.3*sign,y,CAM_Z)
                gaps.append(min(trace(rim,start,axis))-max(trace(sensor,start,axis)))
        for x in (-25.,0.,25.):
            start=(x,y,CAM_Z)
            gaps.append(min(trace(rim,start,(0,0,1)))-max(trace(sensor,start,(0,0,1))))
        add(f'contour Y{y}',min(gaps)>.4 and max(gaps)<.65,
            rays=len(gaps),min_mm=round(min(gaps),4),max_mm=round(max(gaps),4))
    # Interior surfaces of the USB receptacle and the supplied field-of-view
    # sheets are checked as surfaces, not as closed or threaded solids.
    optical=0
    for i,s in enumerate(surfaces):
        ext=bounds(s)
        if ext[0,1]<CAM_FACE:
            optical+=1
            d=s.distance_to(trim)
            add(f'optical reference {i} / trim',d>.4,gap_mm=round(d,4))
        else:
            proxy=box(*ext.T.flatten())
            for k,part in [('base',base),('surround',trim),('elbow',plug)]:
                clear(f'internal surface bounds {i} / {k}',proxy,part)
    add('all open shells classified',len(surfaces)==30 and optical==6,open_shells=len(surfaces),optical=optical)
    print('Surround and optical references checked',flush=True)
    # Identify the real rear mounting flats, blind bore axes and the pair of
    # M2 accessory holes straddling the recessed USB socket from STEP faces.
    faces=case.faces()
    flat=[f for f in faces if f.geom_type==b.GeomType.PLANE and f.area>60 and abs(f.center().Y-BACK)<1e-4]
    bores=[f for f in faces if f.geom_type==b.GeomType.CYLINDER]
    for x in CAM_SCREWS:
        mount,=[f for f in flat if abs(f.center().X-x)<3 and f.normal_at().Y>.999]
        contact=mount & base
        area=contact.area if contact else 0.
        add(f'back plane X{x}',area>70.,contact_mm2=round(area,4))
        centre=np.sign(x)*26.5
        seat,=[f for f in base.faces() if f.geom_type!=b.GeomType.PLANE and
               abs(f.center().X-centre)<.01 and abs(f.center().Y+53.375)<.1 and f.normal_at().Z>.99]
        gap,a,_=seat.distance_to_with_closest_points(case)
        add(f'rigid seat X{centre}',gap<.001 and -61.25<a.Y<-45.5,gap_mm=round(gap,6),at_mm=list(a))
        cradle=scanner(seat)
        gaps=[]
        # The shaped pocket is below the saddle, leaving its full width.
        for u in (24.6,25.5,26.5,27.5,28.4):
            for y in np.linspace(-61.23,-45.52,41):
                start=(np.sign(x)*u,y,85.)
                gaps.append(min(trace(sensor,start,(0,0,1)))-min(trace(cradle,start,(0,0,1))))
        add(f'saddle sweep X{centre}',min(gaps)>=-1.e-5 and max(gaps)<.01,
            rays=len(gaps),min_mm=round(min(gaps),6),max_mm=round(max(gaps),6))
        hits=[f for f in bores if abs(f.radius-1.325)<1e-4 and abs(f.axis_of_rotation.direction.Y)>.999 and
              abs(f.axis_of_rotation.position.X-x)<1e-4 and abs(f.axis_of_rotation.position.Z-CAM_Z)<1e-4]
        add(f'actual M3 axis X{x}',len(hits)>=2,x_mm=x,z_mm=CAM_Z)
        bolt=camera_button(x)
        entry=BACK-bounds(bolt)[0,1]
        add(f'M3 projection X{x}',2.79<entry<=3.,projection_mm=round(entry,4),maximum_mm=3.)
        clear(f'button / base X{x}',bolt,base)
        # The nominal 3 mm thread intersects the tapped bore by design.
        # Check the actual unobstructed core and a through-gauge on the print.
        clear(f'free M3 core X{x}',cyl(1.3,entry,'y',(x,BACK-entry,CAM_Z)),case)
        clear(f'printed M3 clearance X{x}',cyl(1.69,5.,'y',(x,BACK,CAM_Z)),base)
        z=CAM_Z+np.sign(x)*7.5
        port=[f for f in bores if abs(f.radius-.825)<1e-4 and abs(f.axis_of_rotation.direction.X)>.999
              and abs(f.axis_of_rotation.position.Y-PORT_Y)<1e-4 and abs(f.axis_of_rotation.position.Z-z)<1e-4]
        add(f'USB flank datum Z{z}',len(port)>=2,y_mm=PORT_Y)
    print('Seats and mounting axes checked',flush=True)
    # With shell and trim off, approach from above then lower vertically.
    # Do not drag the curved bottom over the toes from the front.
    physical=b.Compound(children=list(solids))
    for z in (.1,.5,1.,2.,4.,8.,16.,25.,35.):
        clear(f'lower Gemini +{z}',physical.translate((0,0,z)),base)
    for offset in (.1,.5,1.,3.,6.,12.,20.):
        clear(f'side boot approach {offset}',plug.translate((-offset,0,0)),physical)
    add('boot seats on recessed side',abs(bounds(plug)[1,0]-PORT_X)<1e-4 and plug.distance_to(case)<1e-4)
    # Project the actual body limits through the entire shell descent.
    clear('shell clears full camera sweep',box(lo[0],hi[0],lo[1],hi[1],15.,hi[2]),parts['body_shell'])
    add('negative: misaligned back stop',overlap(case.translate((0,.1,0)),base)>5.)
    add('negative: displaced roof',overlap(case.translate((0,0,.6)),trim)>1e-5)
    failures=[row for row in checks if not row['ok']]
    data=dict(model='Orbbec Gemini 335 V2.0',source=URL,member=MEMBER,step_sha256=STEP_SHA,
              manifest_sha256=sha(OUT/'step-manifest.json'),validator_sha256=sha(Path(__file__)),
              pose_mm=POSE.tolist(),solid_count=len(solids),physical_release=False,
              limitations=['V2.0 nominal CAD only. No tolerance, fastener preload, clip force or thermal qualification.',
                 'Unthreaded core and screw projection only. Check actual screws: maximum 3 mm into the camera.',
                 'USB boot is an allowance, not the plug tongue, mating depth or a checked cable.',
                 'Optical reference surfaces do not prove image quality or full operating field of view.'],
              checks=checks,failures=failures)
    REPORT.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(len(checks),'checks',len(failures),'failures')
    return 1 if failures else 0


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path,help='Orbbec V2 CAD archive or original STEP')
    raise SystemExit(report(parser.parse_args().model))
