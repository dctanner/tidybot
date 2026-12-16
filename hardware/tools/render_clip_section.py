"""Render the guide's side elevation from the released left-hand clips."""
import json
import numpy as np
import build123d as b
from PIL import Image, ImageDraw, ImageFont
from cad_common import xf
from cad_pi5 import PI_XY, PI_SEAT, SERVO_TOP, DDSM_FACE, PI_STEP_TOP, PI_STEP_BOTTOM
from release_step import ROOT, MANIFEST, sha


def main():
    image=Image.new('RGB',(2400,1800),'#f5f5ef')
    draw=ImageDraw.Draw(image)
    ink='#182f36'
    teal='#006f65'
    gold='#ba581e'
    def text(x,y,msg,size=24,colour=ink,strong=False):
        font=ImageFont.truetype('DejaVuSans'+('-Bold' if strong else '')+'.ttf',size*2)
        draw.text((2*x,2*y),msg,font=font,fill=colour,anchor='lm')
    def point(y,z):
        return (round(1200+21*(y-sum(PI_XY[1])/2)),round(1500-21*(z-62)))
    def slab(y0,y1,z0,z1,colour):
        draw.rectangle([point(y0,z1),point(y1,z0)],fill=colour)
    text(56,60,'Pi 5  /  Printed board clips',39,strong=True)
    text(57,113,'LEFT SIDE     •     Front of robot to the right     •     Components omitted',22,teal)
    slab(-76.3,-20.5,64,67,ink)
    for y in (-72.9,-23.9):
        slab(y-2.5,y+2.5,67,70,ink)
    for y0,y1,z,t,name in [(*PI_XY[1],PI_SEAT,PI_STEP_TOP-PI_STEP_BOTTOM,'Pi 5'),
                            (PI_XY[1][0],PI_XY[1][1]+1,SERVO_TOP-1.6,1.6,'Bus Servo HAT  /  face up'),
                            (PI_XY[1][0]-1,PI_XY[1][1],DDSM_FACE,1.6,'DDSM HAT  /  face down')]:
        slab(y0,y1,z,z+t,teal)
        text(423,point(0,z+t)[1]/2-24,name,24,teal,True)
    for entry in json.loads(MANIFEST.read_text())['parts']:
        if not entry['id'].startswith('pcb_clip_') or not entry['id'].endswith('_left'):
            continue
        path=ROOT/entry['file']
        assert sha(path)==entry['sha256']
        clip=xf(b.import_step(path),np.linalg.inv(entry['bed_from_source']))
        verts,faces=clip.tessellate(.04,.1)
        for face in faces:
            draw.polygon([point(verts[i].Y,verts[i].Z) for i in face],fill=gold)
    for z in (PI_SEAT+PI_STEP_TOP-PI_STEP_BOTTOM,SERVO_TOP):
        x,y=point(-67,z)
        draw.line((x,y,x,y-420),ink,3)
        for yy in (y,y-420):draw.line((x-10,yy,x+10,yy),ink,4)
        text(x/2+17,y/2-105,'20 mm',21)
    text(42,260,'Rear',23,gold,True)
    text(1058,260,'Front',23,gold,True)
    text(42,298,'clip',23,gold)
    text(1058,298,'clip',23,gold)
    text(490,713,'Electronics deck',22,'white',True)
    text(57,807,'1   Support both HATs at their 20 mm gaps. Slide the four clips in from the edges.',24)
    text(57,852,'2   Align the round bumps with both boards’ holes. Check each foot latches below.',24)
    image.resize((1200,900),Image.Resampling.LANCZOS).save(ROOT/'guide/ddsm-mount.png')


if __name__=='__main__':
    main()
