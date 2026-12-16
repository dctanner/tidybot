"""Independent round-trip and fit checks on the optional gauge set."""
from itertools import combinations
import json
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import build123d as b
import numpy as np
import trimesh
from make_plate import HERE, ROOT, CLIPS, LAYOUT, NOSE, OUT, PARTS, pose, sha, bounds, xf, box, cyl


def overlap(a,b_):
    s=a.intersect(b_)
    return sum(q.volume for q in s.solids()) if s else 0.


def check_files():
    manifest=json.loads((HERE/'manifest.json').read_text())
    assert sha(HERE/'make_plate.py')==manifest['script_sha256']
    for root,key in [(HERE,'outputs'),(ROOT,'inputs')]:
        for p,h in manifest[key].items():
            assert sha(root/p)==h,p
    reports=json.loads((HERE/'checks.json').read_text())
    assert {r['id'] for r in reports}==set(LAYOUT)
    for check in reports:
        r,=check['report']['results']
        assert check['returncode']==0 and len(r['rules_run'])==13
        assert check['sha256']==sha(OUT/(check['id']+'.step'))
        assert r['context']['bed']==[180,180,180] and r['context']['up']==[0,0,1]
    steps={}
    for name in LAYOUT:
        # Use the actual solid, not the STEP assembly wrapper, for Booleans.
        steps[name],=b.import_step(OUT/f'{name}.step').solids()
    for k in CLIPS:
        assert sha(OUT/f'{k}.step')==PARTS[k]['sha256']
    with ZipFile(HERE/'TidyBot-fit.3mf') as z:
        root=ET.fromstring(z.read('3D/3dmodel.model'))
    assert root.get('unit')=='millimeter'
    objs={q.get('id'):q for q in root.findall('.//{*}object')}
    meshes={}
    for node in root.findall('.//{*}item'):
        obj=objs[node.get('objectid')];name=obj.get('name')
        transform=np.fromstring(node.get('transform'),sep=' ').reshape(4,3)
        vertices=np.array([[float(v.get(c)) for c in 'xyz'] for v in obj.findall('.//{*}vertex')])
        faces=[[int(v.get(c)) for c in ('v1','v2','v3')] for v in obj.findall('.//{*}triangle')]
        m=trimesh.Trimesh(vertices@transform[:3]+transform[3],faces)
        s=steps[name]
        assert m.is_volume and len(m.split())==1 and np.isclose(m.volume,s.volume,rtol=.002),name
        assert abs(m.bounds[0,2])<.001 and np.allclose(m.bounds.mean(axis=0)[:2],LAYOUT[name],atol=.02)
        assert np.allclose(m.extents,np.diff(bounds(s),axis=0)[0],atol=.025)
        meshes[name]=m
    assert set(meshes)==set(steps) and len(objs)==18
    for a,c in combinations(meshes.values(),2):
        gap=np.maximum(a.bounds[0]-c.bounds[1],c.bounds[0]-a.bounds[1])
        assert max(gap[:2])>=3
    for stem,names in [('TidyBot-fit',set(steps)),('PCB-only',{'board_frame',*CLIPS}),
                       ('Nose-only',set(NOSE)),
                       ('Gemini-only',{'gemini_seat'}),
                       ('Retest', {*NOSE,'slide_key','slide_lock','shell_hook','floor_catch'}),
                       ('Hardware-only',set(steps)-{'board_frame',*CLIPS}),
                       ('Mounts-only',{'wheel_foot','wheel_floor','wrist_saddle'}),
                       ('Servo-spares',{'screw_card','caster_pilots','gemini_seat'})]:
        bodies=trimesh.load(HERE/f'{stem}.stl',force='mesh').split(only_watertight=False)
        assert len(bodies)==len(names) and all(m.is_volume for m in bodies),stem
        for name in names:
            assert any(np.allclose(m.bounds,meshes[name].bounds,atol=.001) and
                       np.isclose(m.volume,meshes[name].volume,rtol=.0001) for m in bodies),name
    print('18 STEP, 18 individually placed 3MF objects and eight STL selections match.')
    return steps


def check_fits(parts):
    # The fixture origin is the midpoint of the cropped rails; restoring
    # the nominal deck height lets us try the original clip transforms.
    frame=parts['board_frame'].translate((-112,-138,64))
    for name in CLIPS:
        clip=xf(parts[name],np.linalg.inv(pose(name)))
        assert overlap(frame,clip)<1e-5,name
        assert overlap(frame,clip.translate((0,-2 if 'rear' in name else 2,0)))>1,name
        x,y,_=bounds(clip).mean(axis=0)
        y=-72.9 if 'rear' in name else -23.9
        for lo in (91.276,112.876):
            bore=cyl(1.5,1.6,at=(x,y,lo))
            for z in (lo,lo+1.51):
                button=cyl(.74,.09,at=(x,y,z))
                assert abs(overlap(button,clip)-button.volume)<1e-5
            assert abs(overlap(clip,bore)-2*np.pi*.10*(1.2**2+1.2*.75+.75**2)/3)<1e-5
            assert overlap(clip,box(x-1.65,x+1.65,y-1.65,y+1.65,lo,lo+1.6)-bore)<1e-5
    # The four 2.2 mm register pins fit a 58 x 49 Pi pattern; a shifted
    # coupon has to fail. This is a bore gauge, not a populated board.
    pi=box(-54.5,30.5,-76.4,-20.4,70,71.276)
    for x in (-51,7):
        for y in (-72.9,-23.9):
            pi-=cyl(1.35,2,at=(x,y,69.9))
    assert overlap(frame,pi)<1e-5 and overlap(frame,pi.translate((.8,0,0)))>1
    # Check the three actual pilots and the two comparison diameters.
    for x,y,diam in [(0,-7,2.8),(7*np.sqrt(3)/2,3.5,2.8),(-7*np.sqrt(3)/2,3.5,2.8),
                     (-14,0,2.7),(14,0,2.9)]:
        for offset in (-.01,.01):
            gauge=cyl(diam/2+offset,4.8,at=(x+90,y+90,0))
            assert (overlap(parts['caster_pilots'],gauge)>1e-5)==(offset>0)
    for x,diam in [(83,2.3),(90,2.8),(97,3.4)]:
        assert overlap(cyl(diam/2-.01,2,at=(x,93,0)),parts['screw_card'])<1e-5
        assert overlap(cyl(diam/2+.01,2,at=(x,93,0)),parts['screw_card'])>.01
    # Reconstruct the mating samples by restoring their extracted centres.
    def place(name,original,centre):
        rotation=pose(original)[:3,:3]
        t=np.eye(4);t[:3,:3]=rotation.T
        t[:3,3]=np.asarray(centre)-rotation.T@bounds(parts[name]).mean(axis=0)
        return xf(parts[name],t)
    key=place('slide_key','chassis',(58.6,-36.8-2.85,63+2.675))
    lock=place('slide_lock','electronics_deck',((51.5+63.9)/2,(-52.8-27.7)/2,65.5))
    assert overlap(key,lock)<1e-5 and overlap(key,lock.translate((0,-5,0)))<1e-5
    assert overlap(key,lock.translate((0,-2,0)))>.5 and overlap(key,lock.translate((0,0,2)))>1
    floor=place('floor_catch','chassis',((67.7+81.1)/2,-52.5,21.5))
    shell_crop=b.import_step(ROOT/PARTS['body_shell']['file']) & box(9,18,52,66,97,108)
    shift=bounds(shell_crop)[0]-bounds(parts['shell_hook'])[0]
    hook=xf(parts['shell_hook'].translate(tuple(shift)),np.linalg.inv(pose('body_shell')))
    assert overlap(hook,floor)<1e-5 and overlap(hook.translate((0,0,1)),floor)>1
    # The seated parts have no modeled horizontal play. Any movement
    # requires elastic deflection, unlike the free loading openings.
    for first,second in ((key,lock),(hook,floor)):
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            assert overlap(first.translate((.02*dx,.02*dy,0)),second)>1e-5
    def restored(name,src,crop):
        offset=bounds(crop)[0]-bounds(parts[name])[0]
        return xf(parts[name].translate(tuple(offset)),np.linalg.inv(pose(src)))
    panel=restored('nose_panel','body_front_panel',
                   b.import_step(ROOT/PARTS['body_front_panel']['file']) & box(37,59,0,180,-1,40))
    slot=restored('nose_slot','body_shell',
                  b.import_step(ROOT/PARTS['body_shell']['file']) & box(47,59,158,174,0,26))
    pad=place('nose_floor','chassis',(40,53.00738146,21.5))
    assert overlap(panel,slot)<1e-5 and overlap(panel,pad)<1e-5
    assert overlap(panel.translate((0,.1,0)),slot)>.01
    assert overlap(panel.translate((0,.1,0)),pad)>.01
    assert overlap(panel.translate((0,0,.1)),pad)>.01
    # Measure normal to the inclined wing, from one flat face to the other.
    seat=parts['gemini_seat']
    plane=np.array([0.,np.sqrt(1-(30/168)**2),-30/168])
    planes=[f for f in seat.faces() if f.geom_type==b.GeomType.PLANE]
    front,= [f for f in planes if np.dot(plane,tuple(f.normal_at()))>.99999]
    back,=[f for f in planes if np.dot(plane,tuple(f.normal_at()))<-.99999]
    grip=np.dot(plane,tuple(front.center()-back.center()))
    assert abs(grip-3.)<1e-5
    for face in (front,back):
        hole,=face.inner_wires()
        assert face.outer_wire().distance_to(hole)>2.85-1.7
    bore,=[f for f in seat.faces() if f.geom_type==b.GeomType.CYLINDER
           and abs(np.dot(plane,tuple(f.axis_of_rotation.direction)))>.99999]
    assert abs(bore.radius-1.7)<1e-5
    assert abs(bore.area-2*np.pi*1.7*grip)<1e-5
    foot=place('wheel_foot','wheel_mount_right',(47,26,27.25))
    pad=place('wheel_floor','chassis',(46,26,21.5))
    assert overlap(foot,pad)<1e-5 and foot.distance_to(pad)<1e-5
    for piece in (foot,pad):
        assert overlap(piece,cyl(1.69,12,at=(46,26,20)))<1e-5
        assert overlap(piece,cyl(1.5,12,at=(46,26.6,20)))>.1
    # Check sliding clearance, anti-rotation and the 3 mm printed land.
    nut=b.extrude(b.RegularPolygon(2.75,6,major_radius=False),amount=4)
    for x in range(38,47):
        assert overlap(foot,nut.translate((x,26,26)))<1e-5
    assert overlap(foot,nut.rotate(b.Axis.Z,30).translate((46,26,26)))>.1
    assert overlap(foot,nut.translate((46,26,25.7)))>1
    assert (20+12)-(26+nut.bounding_box().size.Z)==2
    saddle=place('wrist_saddle','wrist_camera_mount',(3.5,-1.475,13.25))
    for z in (10,18.1):
        assert overlap(saddle,cyl(1.39,4,'x',(-4,-8.1,z)))<1e-5
        assert overlap(saddle,cyl(1.41,4,'x',(-4,-8.1,z)))>.01
        head=cyl(2.85,1.8,'x',(-4.8,-8.1,z))
        assert overlap(saddle,head)<1e-5
        assert overlap(saddle,head.translate((.1,0,0)))>1
        assert overlap(saddle,cyl(1.5,6,'x',(-3,-8.1,z)))>2
    assert overlap(saddle,box(8.4,10.9,4.8,5.7,11.5,15.5))>8
    print('Clip, Pi register, screw, key, snap, bolted foot and saddle geometry checks pass.')


if __name__=='__main__':
    check_fits(check_files())
