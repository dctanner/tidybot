"""Front-service review. Render the actual branch STEP prints in robot coordinates.

Run with hardware/.venv-cad. Purchased parts and wiring are illustrations,
not fit gauges. No vendor component meshes are added to the public bundle.
"""
import sys,base64,json,zlib,math
from pathlib import Path
import numpy as np
import trimesh as tr
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'tools'))
from validate_service import load
from service_params import *
from cad_enclosure import hinge_ear,leaf,socket

C=dict(chalk='eeeae2', carbon='303640', dark='161e28', metal='a8b1b9', brass='cc984d',
       tire='222730', cell='315c94', ribbon='ee872d', amber='f6ae29',green='217753',
       teal='147673', blue='1d486a', black='0e151d', glass='0c1622', wire='c64330',
       ink='c4d4d8', socket='475566', lens='1a405f', nickel='666f79')
parts=[]


def add(group,name,c,geom):
    if isinstance(geom,b.Shape):
        v,t=geom.tessellate(.045,.22)
        mesh=tr.Trimesh([tuple(x) for x in v],t,process=True)
        v,t=mesh.vertices,mesh.faces
    else:v,t=geom
    parts.append((group,name,c,np.array(v),np.array(t)))


def block(x,y,z,w,d,h):return box(x-w/2,x+w/2,y-d/2,y+d/2,z-h/2,z+h/2)


def pin(x,y,z,r,h,axis='z',n=40):
    center=np.array([x,y,z],dtype=float);center['xyz'.index(axis)]-=h/2
    return cyl(r,h,axis,tuple(center),seg=n)


def rounded(x,y,z,w,d,h,r):return rrect_prism(x-w/2,x+w/2,y-d/2,y+d/2,r,z-h/2,z+h/2)


def cable(g,title,color,points,r=1.2):
    mesh=tr.util.concatenate([tr.creation.cylinder(r,segment=[a,c],sections=12) for a,c in zip(points,points[1:])]+[tr.creation.icosphere(subdivisions=2,radius=r).apply_translation(p) for p in points[1:-1]])
    add(g,title,color,(mesh.vertices,mesh.faces))


def existing_review():
    # Reuse the released simplified purchased-part artwork and arm display LOD.
    html=(HW/'design/review/Level-chassis.html').read_text().split('const parts=')[1]
    defs,idx=json.JSONDecoder().raw_decode(html)
    data=zlib.decompress(base64.b64decode(html[idx:].split("'")[1]));k=0
    for name,group,c,n,f,metal in defs:
        vertices=np.frombuffer(data,'<i2',3*n,k).reshape(-1,3)/32;k+=6*n
        faces=np.frombuffer(data,'<u2',3*f,k).reshape(-1,3);k+=6*f
        yield name,group,c,vertices,faces,metal


def display_parts(study):
    for k,g,color in [('chassis','base','chalk'),('pack_slide','tray','carbon'),('camera_bridge','bridge','carbon'),('body_shell','shell','chalk'),('front_hatch','door','chalk')]:
        add(g,k,color,study[k])
    for s in (-1,1):
        stud=study['hinge_pin']
        add('axle','Printed split pin','chalk',stud if s>0 else stud.mirror(b.Plane.YZ))
        # Local detail views only. These features are integral with the two
        # enclosure prints; they never appear as extra parts in the assembly.
        add('socketDetail','Fixed internal cheek','socket',socket(s))
        add('leafDetail','Short underfloor tooth','ribbon',leaf(s))
    for x,y,z in SADDLES:
        add('carrier','Offset link','carbon',study['stack_saddle'].translate((x,y,z)))
        add('carrier','Lower spacer','brass',pin(x,y,39.1,2.35,11,'z',6))
        add('carrier','Upper spacer','brass',pin(x-7,y,65.8,2.4,20.4,'z',6))
        add('boards','Pi fixing','metal',pin(x-7,y,78.05,2.35,1.55)-pin(x-7,y,78.85,1,1.2,'z',6))


def battery():
    add('battery','Flat 3S pack','cell',rounded(0,-48,45.5,100,46,21,3))
    add('battery','Pack end wrap','blue',rounded(0,-68,45.6,99.8,6.7,21.2,1.6))
    yz=[(-34,34.7),(-34,35.2),(-72,35.2),(-78,39),(-79,48),(-76,54),(-70.5,56.2),(-34,56.2),(-34,56.9),(-71,56.9),(-76.7,54.6),(-79.8,48.3),(-78.8,38.5),(-72.3,34.7)]
    ribbon=b.Solid.extrude(b.Face(b.Wire.make_polygon([(-16,y,z) for y,z in yz])),(16,0,0))
    add('battery','Soft pull loop','ribbon',ribbon)
    for j,c in enumerate(('wire','black')):
        cable('plug','Pack pigtail',c,[(44,-70,43+j*4),(46,-75,43+j*4),(42,-76,43+j*4),(39,-76,43+j*4)],1.35)
    for x in (20,33.4):add('plug','Front XT60 allowance','amber',rounded(x,-76,45,13,8,15.5,1.1))
    add('plug','Plug joint','carbon',block(26.7,-76,45,.65,8,15.5))
    add('battery','Capped balance lead','black',rounded(-36,-74,43,18,6,9,1))
    cable('bridge','Gemini lead · illustrative','black',[(45,-60,75),(51,-60,75),(51,-52,76),(51,-30,81),(51,16,82),(50,36,82)],1.8)


def board_stack():
    for key,name,w,d,z,h,c in [('servo_hat','Servo HAT',65,57,32,1.6,'blue'),('ddsm_hat','DDSM HAT',85,57,54,1.6,'teal'),('pi5','Pi 5',85,56,76,1.276,'green')]:
        x=0 if w==65 else 3
        pcb=rounded(x,(24 if w==65 else 25)+d/2,z+h/2,w,d,h,2.8)
        for i in ((-29,29) if w==65 else (-36,22)):
            for j in ROWS:
                pcb-=pin(i,j,z,1.4,6)
                add('boards','Mounting land','brass',pin(i,j,z+h+.04,2.5,.08)-pin(i,j,z+h,1.45,1))
        add('boards',name,c,pcb)
    for x,y,z in [(0,28.5,29.4),(-7,77.5,51.4),(-7,77.5,78.8)]:
        add('boards','Isolated GPIO header','dark',block(x,y,z,51,5,4.8 if z<70 else 3))
    for i in range(2):
        for j in range(20):add('boards','Pi pin','brass',pin(-31+j*2.54,75.7+2.54*i,82.9,.35,5.8,'z',6))
    for z,x,y in [(33.6,-24,65.5),(55.6,37.5,35)]:
        add('boards','Power inlet · access open','amber',block(x,y,z+4,16,13,8))
        for k in range(4):
            add('boards','Driver ports','ink',block(-24+k*10,47,z+4.5,8,8,9))
            add('boards','Regulator','dark',block(-18+k*9,59,z+2.5,7,6,5))
    for i,y in enumerate((37,55,72)):
        add('boards','Pi ports','metal',block(38.5,y,84.5,16,15,14.4))
        add('boards','Pi opening','dark',block(46.5,y,84.4,.6,13,12))
        if i<2:
            add('boards','Pi USB-A','blue',block(46.95,y,84.4,.7,11,1.7))
            for j in (0,1):add('boards','Side-exit USB-A allowance','carbon',rounded(51.4,y,80.9+7.4*j,9.4,13,5.5,1.1))
    cable('boards','Side-exit pigtail','black',[(52,55,81),(52,66,81),(52,70,74),(52,74,58),(45,74,58)])
    add('boards','Pi Active Cooler','nickel',rounded(-6,52,80,53,31,5,2))
    for i in range(13):add('boards','Cooling fins','metal',block(-4+i*2,52,86,1,28,7.5))
    add('boards','Fan rim','dark',pin(-18.5,52,85.5,12,7.5))
    for j in range(9):
        fan=block(6.4,0,89.5,8.2,2.6,.55).rotate(b.Axis.Z,40*j).translate((-18.5,52,0))
        add('boards','Fan','socket',fan)
    add('boards','Fan hub','nickel',pin(-18.5,52,89.8,4.2,.8))


def design(source=False):
    parts.clear();display_parts(load(source));battery();board_stack()
    for name,g,c,v,f,metal in existing_review():
        if g in ('drive','mount','casterTap'):
            if name.startswith('Caster ') and v[:,1].mean()>0:continue
            color='tire' if c==0x192734 else 'metal' if metal else 'carbon' if g=='mount' else f'{c:06x}'
            add('base',name,color,(v,f))
        elif g=='motor':
            add(g,name,'brass' if name=='Lift horn' else 'carbon',(v@TILT[:3,:3].T+TILT[:3,3],f))
        elif g=='arm':
            # Offset lift by −PITCH for the display only. Keep the upper
            # link in its world orientation, translating it to the new shaft.
            add(g,name,'chalk' if c==0xe4e6e4 else 'carbon',(v+LIFT-ref.LIFT,f))
        elif g=='camera':add('camera',name,f'{c:06x}',(v+[0,0,CAM_Z-99.7],f))
        elif g=='shell' and name!='body_shell':
            add('switch',name,'metal' if name.startswith('blade') else 'dark',(v+[-82,2,-2],f))


def package():
    batches={}
    for group,name,c,v,f in parts:
        if name=='chassis' and len(f)>19000:
            # Viewer LOD only. All checks and downloads use the exact STEP.
            m=tr.Trimesh(v,f,process=True).simplify_quadric_decimation(face_count=19000)
            v,f=m.vertices,m.faces
        batches.setdefault((group,c),[]).append((v,f))
    meta=[];payload=bytearray()
    for (group,c),meshes in batches.items():
        verts=[];tri=[];offset=0
        for v,f in meshes:
            verts.append(v);tri.append(f.astype(int)+offset);offset+=len(v)
        v=np.vstack(verts);f=np.vstack(tri)
        payload.extend(np.rint(v*64).astype('<i2').tobytes())
        payload.extend(f.astype('<u2' if len(v)<65536 else '<u4').tobytes())
        meta.append([group,C.get(c,c),len(v),len(f)])
    three=(HW/'guide/vendor/three.module.min.js').read_text()
    src,exports=three.rsplit('export{',1)
    keys=','.join(':'.join(reversed(s.split(' as '))) for s in exports.split('}')[0].split(','))
    lib='/*'+(HW/'guide/vendor/LICENSE-three.txt').read_text()+'*/\n'+src+';return {'+keys+'};'
    page=(HERE/'viewer.in').read_text().replace('__THREE__',lib).replace('__META__',json.dumps(meta))
    page=page.replace('__PIVOT__',json.dumps((0,*HINGE))).replace('__ANGLE__',str(-OPEN))
    page=page.replace('__DATA__',base64.b64encode(zlib.compress(payload,9)).decode())
    (HERE/'Front-hatch.html').write_text(page)


if __name__=='__main__':
    design();package()
