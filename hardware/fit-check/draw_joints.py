"""Section illustration from the fit STEP files. No product geometry output."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from make_plate import HERE, OUT, b, bounds, xf, pose

ink='#173542'; dark='#244a58'; muted='#48616b'; green='#007667'; gold='#dc6825'; pale='#c6d6d8'
S=2
im=Image.new('RGB',(1480*S,908*S),'#f2f6f5');draw=ImageDraw.Draw(im)


def label(x,y,line,px=23,color=ink,bold=False,anchor='lm'):
    face=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',px*S)
    draw.text((x*S,y*S),line,fill=color,font=face,anchor=anchor)


def poly(project,points,color):
    draw.polygon([tuple(S*np.array(project(x,y))) for x,y in points],color)


def section(name,source,center,axis,cut,view,color):
    s=b.import_step(OUT/(name+'.step'))
    t=np.eye(4);t[:3,:3]=pose(source)[:3,:3].T
    t[:3,3]=np.asarray(center)-t[:3,:3]@bounds(s).mean(axis=0)
    normal=np.eye(3)[axis]
    sketch=b.section(xf(s,t),b.Plane(origin=tuple(normal*cut),z_dir=tuple(normal)))
    for face in sketch.faces():
        for w in [face.outer_wire(),*face.inner_wires()]:
            line=np.array([list(w.position_at(v)) for v in np.linspace(0,1,600)])
            poly(view,np.delete(line,axis,axis=1),color if w==face.outer_wire() else 'white')


def dimension(x0,x1,y,caption):
    draw.line((x0*S,y*S,x1*S,y*S),ink,2*S)
    for x in [x0,x1]:draw.line((x*S,(y-8)*S,x*S,(y+8)*S),ink,2*S)
    label((x0+x1)/2,y+23,caption,17,ink,True,'mm')


def main():
    label(46,49,'TIDYBOT    /    FIT CHECKS   09 + 10',22,green,True)
    label(44,112,'Wheel and wrist fasteners',48,ink,True)
    label(1437,111,'M3 × 0.5    /    Length under head',24,muted,True,'rm')
    for x,title,note in [(36,'09    Wheel foot   /   M3 × 12','One through-bolt and DIN 985 locknut per foot'),(752,'10    Wrist saddle   /   M3 × 6','Fixed follower edge, viewed from above')]:
        draw.rounded_rectangle((x*S,168*S,(x+692)*S,807*S),24*S,fill='white')
        label(x+30,219,title,31,ink,True);label(x+30,265,note,22,muted)
    def wheel(y,z):return 265+(y-26)*28,662-(z-20)*28
    def wrist(x,y):return 1010+x*21,478-y*21
    # View through the fastener axis. Draw the nylon end schematically.
    section('wheel_floor','chassis',[46,26,21.5],0,46,wheel,dark)
    section('wheel_foot','wheel_mount_right',[47,26,27.25],0,46,wheel,green)
    poly(wheel,[(23.25,26),(28.75,26),(28.75,29),(23.25,29)],'#c7942d')
    poly(wheel,[(23.25,29),(28.75,29),(28.45,30),(23.55,30)],'#7992b2')
    poly(wheel,[(24.5,32),(27.5,32),(27.5,20),(28.85,20),(28.85,19.4),
                (27.5,18.2),(24.5,18.2),(23.15,19.4),(23.15,20),(24.5,20)],gold)
    for z,caption in [(31.65,'2 mm past nut'),(29.5,'Nylon up'),(27.4,'Metal face down'),(24.5,'3 mm foot land'),(21.5,'3 mm floor')]:
        x,y=wheel(27.4 if z>31 else 28.45,z)
        draw.line((x*S,y*S,450*S,y*S),ink,2*S)
        label(462,y,caption,20,ink,True)
    label(110,753,'Insert the bolt from underneath.',22,ink,True)
    # Show the toe at its full height and project the screw one level below.
    section('wrist_saddle','wrist_camera_mount',[3.5,-1.475,13.25],2,11.55,wrist,green)
    poly(wrist,[(.04,-11.6),(.04,-3.3),(.8,0),(2,4),(4,5.55),(8,5.55),(8,-11.6)],pale)
    poly(wrist,[(.03,-9.7),(3.5,-9.7),(3.5,-11.6),(6.7,-11.6),(6.7,-4.8),(3.5,-4.8),(3.5,-6.5),(.03,-6.5)],'white')
    poly(wrist,[(-3,-6.6),(3,-6.6),(3,-9.6),(-3,-9.6),(-3,-10.95),(-3.6,-10.95),(-4.8,-9.6),(-4.8,-6.6),(-3.6,-5.25),(-3,-5.25)],gold)
    label(1115,475,'Fixed lip',21,ink,True,'mm');label(1115,516,'SO-101',20,muted,False,'mm')
    label(1260,332,'Hook',21,green,True);label(1200,631,'Tip locates',20,ink,True);label(1200,663,'in the bore',20,muted)
    dimension(947,1010,745,'3 mm');dimension(1010,1073,745,'3 mm')
    label(48,860,'BENCH ONLY   /   Orange: screw envelopes. Follower simplified. Wrist tip clearance not qualified.',22,muted)
    im.resize((1480,908),Image.Resampling.LANCZOS).save(HERE/'joints.png')


if __name__=='__main__':main()
