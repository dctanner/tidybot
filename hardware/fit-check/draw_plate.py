"""Annotated orthographic view of the actual 3MF object positions."""
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path

HERE=Path(__file__).resolve().parent
W,H=1536,1170
S=2
ink='#162f39'; dim='#465e69';green='#007567';blue='#3059ac';orange='#aa4a18';purple='#764891'
img=Image.new('RGB',(W*S,H*S),'#f6f8f5')
d=ImageDraw.Draw(img)

def text(x,y,s,size,c=ink,bold=False,anchor='lm'):
    f=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size*S)
    d.text((x*S,y*S),s,fill=c,font=f,anchor=anchor)


def dot(x,y,label,color):
    d.ellipse(((x-15)*S,(y-15)*S,(x+15)*S,(y+15)*S),fill=color)
    text(x,y-1,label,18,'white',True,'mm')


def view(x,y,z=0):
    return np.array([48+5.6*(x-10),1051-5.6*(y-5)-z*1.13])


def parts():
    with ZipFile(HERE/'TidyBot-fit.3mf') as z:
        model=ET.fromstring(z.read('3D/3dmodel.model'))
    objects={o.attrib['id']:o for o in model.findall('.//{*}object')}
    for it in model.findall('.//{*}item'):
        obj=objects[it.get('objectid')]
        transform=np.fromstring(it.get('transform'),sep=' ').reshape(4,3)
        verts=np.array([[float(p.get(k)) for k in 'xyz'] for p in obj.findall('.//{*}vertex')])
        faces=np.array([[int(p.get(k)) for k in ('v1','v2','v3')] for p in obj.findall('.//{*}triangle')])
        yield obj.get('name'),(verts@transform[:3]+transform[3])[faces]


def draw():
    text(54,46,'TIDYBOT    /    BENCH GAUGES                                      PETG    ·    0.4 mm nozzle    ·    0.20 mm layers',20,green,True)
    text(52,107,'First print: fit checks',51,ink,True)
    text(1482,104,'100% scale   /   supports off',25,dim,False,'rm')
    d.rounded_rectangle((42*S,167*S,909*S,1064*S),24*S,fill='#e7edeb')
    for x in range(20,161,10):
        for y in range(10,161,10):
            a,b_=view(x,y)*S;d.ellipse((a-2,b_-2,a+2,b_+2),fill='#b7c6c8')
    for name,tris in parts():
        color=green if name.startswith(('board','pcb')) else orange if name in ('screw_card','caster_pilots','gemini_seat') else purple if name in ('slide_key','slide_lock','floor_catch','shell_hook') else ink if name.startswith('nose_') else blue
        rgb=np.array(list(bytes.fromhex(color[1:])))
        for tri in sorted(tris,key=lambda t:t[:,2].mean()-.2*t[:,1].mean()):
            n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n)
            if n[2]<.2*n[1]:continue
            k=.58+.52*max(0,n@[-.45,-.25,.85]); col=tuple((rgb*k).astype(int))
            points=[tuple(view(*pt)*S) for pt in tri]
            d.polygon(points,fill=col,outline=col)
    for x,y,c,label in [(45,109,green,'1'),(81,139,green,'2'),(81,89,green,'3'),
                        (16,60,orange,'4'),(14,35,orange,'5'),(54,44,orange,'6'),
                        (63.2,53,purple,'7'),(123,35,purple,'8'),(86,33,blue,'9'),(155,53,blue,'10'),
                        (155,67,ink,'11'),(102,54,ink,'11'),(92,66,ink,'11')]:
        dot(*view(x,y),label,c)
    text(*view(40,46),'6 mm',15,orange,True,'mm')
    for x,caption in [(15,'2.7'),(29,'2.8'),(43,'2.9')]:text(*view(x,11),caption,15,orange,True,'mm')
    text(971,196,'IDENTIFY THE PIECES',21,dim,True)
    notes=[(green,'Open PCB frame','Seat all four Pi holes on the pins.'),
           (green,'Clips   /   first pair','Two slots with round locating bumps.'),
           (green,'Clips   /   second pair','All four clips are interchangeable.'),
           (orange,'Screw card','Compare 6 mm under the head.'),
           (orange,'Rear caster pilot holes','Three centre holes: Ø2.8 mm.'),
           (orange,'Gemini wing','Check tip reach through the plate.'),
           (purple,'Deck slide lock','Drop over the key; slide 5 mm.'),
           (purple,'Shell hook and floor catch','Test snap-in and release.'),
           (blue,'Wheel foot and floor','Slide in the locknut. Bolt from below.'),
           (blue,'Wrist saddle','Measure both tips off the arm.'),
           (ink,'Front joint   /   three pieces','Panel strip, roof slot and floor catch.')]
    for i,(color,title,line) in enumerate(notes):
        y=245+i*76;dot(983,y,str(i+1),color);text(1014,y,title,25,ink,True);text(1014,y+32,line,21,dim)
    text(52,1116,'Plate as supplied  /  Front of bed below. Colours identify tests, not filament changes.',23,ink)
    img.resize((W,H),Image.Resampling.LANCZOS).save(HERE/'map.png')


if __name__=='__main__':
    draw()
