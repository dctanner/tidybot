"""Generate the ups-cowl review. Only project meshes and authored envelopes are shown."""
import sys, json, math, base64, zlib, argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'tools'))
from validate_ups import load, stack_fasteners
from service_params import *
from cad_fixings import self_tapper
from cad_leads import placed_plug, BEND_R, robot_from_vendor
from cad_socket import joints
from cad_custom import caster_envelopes
from cad_common import xf
from cad_controls import visual
from cad_tier import cable_gauges
from textcad_catalog import STOCK
import trimesh as tr

C=dict(chalk='eeeae2', carbon='303640', dark='161e28', metal='a8b1b9', brass='cc984d',
       tire='222730',cell='70889b',guard='4a6776',teal='137d7e', blue='1c4975',amber='e2ab3e',
       ink='ccd5dc',socket='475566',black='101418',nickel='687880',ribbon='e48234')
parts=[]


def add(group,name,c,geom):
    if isinstance(geom,b.Shape):
        v,t=geom.tessellate(.035,.16)
        mesh=tr.Trimesh([tuple(x) for x in v],t,process=True)
        v,t=mesh.vertices,mesh.faces
    else:v,t=geom
    parts.append((group,name,c,np.array(v),np.array(t)))


def block(x,y,z,w,d,h):return box(x-w/2,x+w/2,y-d/2,y+d/2,z-h/2,z+h/2)


def pin(x,y,z,r,h,axis='z',n=40):
    center=np.array([x,y,z],dtype=float);center['xyz'.index(axis)]-=h/2
    return cyl(r,h,axis,tuple(center),seg=n)


def existing_review():
    html=(HW/'design/review/Level-chassis.html').read_text().split('const parts=')[1]
    defs,idx=json.JSONDecoder().raw_decode(html)
    data=zlib.decompress(base64.b64decode(html[idx:].split("'")[1]));k=0
    for name,group,c,n,f,metal in defs:
        vertices=np.frombuffer(data,'<i2',3*n,k).reshape(-1,3)/32;k+=6*n
        faces=np.frombuffer(data,'<u2',3*f,k).reshape(-1,3);k+=6*f
        yield name,group,c,vertices,faces,metal


def module():
    # The base, panels and four lower screws travel with the adapter.
    for i,panel in enumerate(lower_panels()):
        add('shield' if not i else f'frame{i}','Kit acrylic layer '+str(i+1),
            'carbon' if i!=1 else 'nickel',panel)
    add('ups','UPS Module 3S board','dark',ups_plate(UPS_Z,UPS_Z+1.6))
    y=UPS_Y;seat=UPS_Z+1.6
    add('ups','Cell holder','black',block(0,y,seat+1,77.8,59.8,2))
    for x in (-37.6,37.6):
        add('ups','Cell stops','carbon',block(x,y,seat+10,2.5,59.8,20))
    for i in (-1,0,1):
        v=y+i*19.65
        add('cells','18650 envelope','cell',pin(0,v,seat+11.65,9.22,65,'x'))
        for s in (-1,1):
            add('cells','Contact','nickel',pin(s*34.15,v,seat+11.65,6.25,3.35,'x'))
        # No measured empty-bay separator geometry is available.
        add('cells','Cell end','ink',pin(-28 if i==0 else 28,v,seat+11.65,9.25,2,'x'))
    for x,a in UPS_HOLES:
        add('ups','Mounting pad','brass',pin(x,a,seat+.025,2.95,.05)-pin(x,a,seat,1.55,.8))
        add('fix','Kit M2.5 countersunk gauge','metal',
            kit_screw(x,a)-block(x,a,SEAT_Z,.7,3.,1.4)-block(x,a,SEAT_Z,3.,.7,1.4))
        add('upper','Top pillar · allowance','carbon',pin(x,a,seat+12.5,2.72,25,'z',6))
        add('guard','Top screw','metal',pin(x,a,LID_Z+2.7,2.75,1.4)-pin(x,a,LID_Z+3.3,1.15,1,'z',6))
    for a in (-14,-4.67,4.67,14):
        add('ups','Power connections','ink',block(42.7,y+a,seat+3.25,5.6,8,6.5)-block(42.7,y+a,seat+5,4.2,6.3,6))
        for j in (-1,1):add('ups','JST pins','brass',pin(42.7,y+a+j*1.27,seat+3.2,.3,5))
    add('ups','Expansion header','carbon',block(-42.7,y,seat+1.2,5,11,2.4))
    for i in (-1,1):
        for j in (-3,-1,1,3):add('ups','Header pins','brass',pin(-42.7+i*1.27,y+j*1.27,seat+4,.35,8,'z',6))
    add('guard','Top cover envelope','guard',ups_plate(LID_Z,LID_Z+ACRYLIC))
    # Indicative interior devices only, not a measurement of solder clearance.
    for x,y0,l,w,h in [(-19,-10,10,11,3.2),(26,14,14,10,4.4),(0,13,10,9,3.8),(-26,11,9,8,3.1),(16,-10,13,9,4.1)]:
        h=min(h,3.9)
        add('ups','Underside devices · indicative','carbon',block(x,y+y0,UPS_Z-h/2,l,w,h))


def anchor_display():
    x,z=GEM_AXIS
    y=GEM_FACE-GEM_GRIP
    recess=block(x,y,z,3.5,1.35,.78)+block(x,y,z,.78,1.35,3.5)
    return tower_screw()-recess


def ups_anchor_display():
    y=UPS_FACE-UPS_RECESS
    return ups_screw()-(block(0,y,UPS_AXIS_Z,3.5,1.35,.78)+block(0,y,UPS_AXIS_Z,.78,1.35,3.5))


def guard_screw(x,y):
    recess=block(x,y,PLATE_TOP,3.5,.78,1.35)+block(x,y,PLATE_TOP,.78,3.5,1.35)
    return self_tapper(x,y,PLATE_TOP,up=False)-recess


def wheel_lead_visual(side):
    """Display a round jacket along the CAD centreline, not vendor faces."""
    sign=1 if side=='right' else -1
    p=(robot_from_vendor(side)@[4.775,23.25,8.27,1])[:3]
    axis=np.array([0.,math.sin(math.radians(LEAD_RAKE)),math.cos(math.radians(LEAD_RAKE))])
    inward=np.array([-sign,0.,0.])
    start=p+LEAD_RUN*inward
    path=[p]+[start+BEND_R*(math.sin(a)*inward+(1-math.cos(a))*axis)
              for a in np.linspace(0,math.pi/2,17)]
    path.append(path[-1]+axis*(35.-LEAD_RUN-math.pi*BEND_R/2))
    tube=tr.util.concatenate([tr.creation.cylinder(1.5,segment=[a,b],sections=20)
                              for a,b in zip(path,path[1:])])
    plug=placed_plug(side,block(sign*33.1,34.,56.16,4.52,9.8,6.9))
    return tube,plug


def camera_visuals():
    """Authored V2 display. Do not reuse the rectangular baseline glass."""
    yield 'Gemini 335','253343',camera()
    yield 'Face glass','101b2c',facade(0,CAM_Z,83.4,18.7,9.34,CAM_FACE-.04,CAM_FACE+.04)
    for x,r in ((-25.,7.),(0.,3.5),(11.,4.5),(25.,7.)):
        for j,(scale,color) in enumerate(((1.,'4b5f79'),(.88,'081222'),(.62,'1b405d'),(.42,'0c1728'))):
            yield 'Optics (illustrative)',color,cyl(scale*r,.06,'y',(x,CAM_FACE-.10-.05*j,CAM_Z))


def power_socket():
    """Pi USB-C can and opening, oriented by the manufacturer's face."""
    x,y,z=PI_POWER
    return facade(x,z,8.94,3.16,1.58,y-7.78,y)-facade(x,z,8.42,2.56,1.28,y-6.,y+1)


def design(source=False):
    parts.clear();shapes=load(source)
    fast=stack_fasteners()
    add('shell','body_shell','chalk',shapes['body_shell'])
    add('sleeve','camera_house','chalk',shapes['camera_house'])
    add('cradle','camera_base','teal',shapes['camera_base'])
    add('towerFix','Front K30 anchor','brass',anchor_display())
    for x in CAM_SCREWS:
        add('cameraFix','Recessed M3 x 6','brass',camera_button(x))
    add('usb','Slim right angle USB-C and lead','carbon',elbow())
    add('base','chassis','chalk',shapes['chassis'])
    add('plate','ups_adapter','teal',shapes['ups_adapter'])
    add('upsFix','Horizontal UPS tower screw','brass',ups_anchor_display())
    for x,y in REAR_POINTS:
        add('guardFix','Rear guard post screw','brass',guard_screw(x,y))
    for side in ('left','right'):
        add('drive','wheel_mount_'+side,'carbon',shapes['wheel_mount_'+side])
        tube,plug=wheel_lead_visual(side)
        add('wire','Wheel cable '+side,'ribbon',(tube.vertices,tube.faces))
        add('wire','Wheel plug '+side,'ribbon',plug)
    for i,(bolt,nut) in enumerate(joints().values(),1):
        add('drive',f'Foot bolt {i}','metal',bolt)
        add('drive',f'Locknut {i}','brass',nut)
    module()
    for name,color,part in camera_visuals():add('camera',name,color,part)
    add('boards','Pi USB-C socket','metal',power_socket())
    for i,gauge in enumerate(cable_gauges()['Pi USB-C power']):
        add('boards','Pi USB-C gauge '+str(i),'ribbon',gauge)
    for port in PANEL_PORTS:
        for name,color,part in visual(port):add('switch',name,color,part)
    for name,g,c,v,f,metal in existing_review():
        if g in ('drive','mount','casterTap'):
            if name.startswith('wheel_mount_') or name=='Wheel fixing':continue
            if name.startswith('Caster ') and v[:,1].mean()>0:continue
            if name.startswith('Caster ') or g=='casterTap':v=v+CASTER_SHIFT
            color='tire' if c==0x192734 else 'metal' if metal else 'carbon' if g=='mount' else f'{c:06x}'
            add('drive',name,color,(v,f))
        elif g in ('boards','brass','washer','screw','bottom'):
            dz=-DROP if g=='boards' and v[:,2].min()>69 else 0.
            shape=fast[name] if name in fast else (v@STACK_POSE[:3,:3].T+STACK_POSE[:3,3]+[0,0,dz],f)
            add('boards',name,'brass' if g=='brass' else 'metal' if g in ('screw','bottom') else f'{c:06x}',shape)
        elif g=='motor':
            add(g,name,'brass' if name=='Lift horn' else 'carbon',(v@TILT[:3,:3].T+TILT[:3,3],f))
        elif g=='arm':
            add(g,name,'chalk' if c==0xe4e6e4 else 'carbon',(v+LIFT-ref.LIFT,f))


def package():
    batches={}
    for group,name,c,v,f in parts:
        if name in ('chassis','body_shell') and len(f)>18000:
            mesh=tr.Trimesh(v,f,process=True).simplify_quadric_decimation(face_count=18000)
            v,f=mesh.vertices,mesh.faces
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
    manifest=json.loads((ROOT/'cad/generated/step-manifest.json').read_text())
    pose=next(p['bed_from_source'] for p in manifest['parts'] if p['id']=='body_shell')
    # The scene uses mm with the origin at the centre of the print plate.
    bed=move(-90,-90)@np.array(pose)
    page=page.replace('__BED__',json.dumps(bed.flatten().tolist()))
    page=page.replace('__DATA__',base64.b64encode(zlib.compress(payload,9)).decode())
    (HERE/'Cowl-and-UPS.html').write_text(page)


if __name__=='__main__':
    design();package()
