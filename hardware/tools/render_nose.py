"""Illustrate the cradle and latch load path from the released STEP solids."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import build123d as b
from cad_common import box
from cad_custom import camera_envelope
from cad_gemini import camera_screw
from validate_liners import exported_parts
from release_step import ROOT

INK='#173744';GREY='#496572';TEAL='#00786b';BLUE='#375b92';ORANGE='#b15116'
S=2
canvas=Image.new('RGB',(1550*S,1080*S),'#f1f5f4')
d=ImageDraw.Draw(canvas)


def text(x,y,label,sz=22,bold=False,color=INK):
    font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',S*sz)
    d.text((x*S,y*S),label,font=font,fill=color,anchor='lm')


def perspective(shape,view=(.63,1.,.56),rect=(54,240,824,606),tint=None):
    # Front three-quarter view. A depth buffer preserves the real undercuts.
    v,f=shape.tessellate(.06,.18);v=np.array([tuple(p) for p in v]);f=np.array(f)
    axis=np.array(view,dtype=float);axis/=np.linalg.norm(axis)
    right=np.cross([0,0,1],axis);right/=np.linalg.norm(right)
    xyz=v @ np.stack([right,np.cross(right,axis),axis],axis=1)
    _,_,width,height=rect
    light=.55*axis-.55*right+np.array([0,0,.56])
    light/=np.linalg.norm(light)
    w,h=width*S,height*S
    xyz[:,:2]-=(xyz[:,:2].max(0)+xyz[:,:2].min(0))/2
    xyz[:,:2]*=min((w-36)/np.ptp(xyz[:,0]),(h-36)/np.ptp(xyz[:,1]))
    xyz[:,:2]+=[w/2,h/2]
    rgb=np.full((h,w,3),255,dtype=np.uint8);zbuf=np.full((h,w),-np.inf)
    for ids in f:
        a,c,e=v[ids];normal=np.cross(c-a,e-a);size=np.linalg.norm(normal)
        if size<1e-10 or normal@axis<=0:continue
        x,y,z=(a+c+e)/3
        colour=[174,194,198]
        if z>23 and y>32.5 and abs(x)<31:colour=[13,151,133]
        if axis[1]<0 and y<35.55:colour=[139,168,178]
        if axis[1]<0 and y>35.61 and abs(abs(x)-22.5)<3.3 and 66<z<74:colour=[56,90,102]
        if 60<=abs(x)<=69 and 50<=y<=56 and z>23:colour=[231,119,47]
        if 35<=abs(x)<=45 and 44<=y<=50:colour=[60,95,157]
        if tint is not None:colour=tint
        shade=.49+.51*max(0,normal@light/size)
        tri=xyz[ids];p=tri[0];u=tri[1]-p;r=tri[2]-p;det=u[0]*r[1]-u[1]*r[0]
        if abs(det)<1e-9:continue
        x0,y0=tri[:,:2].min(0).astype(int);x1,y1=tri[:,:2].max(0).astype(int)+1
        yy,xx=np.ogrid[y0:y1,x0:x1];xx=xx-p[0];yy=yy-p[1]
        i=(xx*r[1]-yy*r[0])/det;j=(yy*u[0]-xx*u[1])/det
        depth=p[2]+i*u[2]+j*r[2];buf=zbuf[y0:y1,x0:x1]
        mask=(i>=-1e-7)&(j>=-1e-7)&(i+j<=1.0000001)&(depth>buf)
        buf[mask]=depth[mask];rgb[y0:y1,x0:x1][mask]=np.array(colour)*shade
    # Recesses and internal corners darken with nearby occluding surfaces.
    occ=np.zeros_like(zbuf)
    mask=np.isfinite(zbuf)
    depth=np.where(mask,zbuf,-1e4)
    for radius in (5,16,38):
        for dx,dy in ((0,1),(1,0),(1,1),(1,-1)):
            a=np.roll(depth,(radius*dx,radius*dy),axis=(0,1))
            b_=np.roll(depth,(-radius*dx,-radius*dy),axis=(0,1))
            occ+=np.clip(np.clip(a-depth,-3,3)+np.clip(b_-depth,-3,3),0,3)
    rgb[mask]=(rgb[mask]*(1.-occ[mask,None]/64)).astype(np.uint8)
    canvas.paste(Image.fromarray(rgb),(rect[0]*S,rect[1]*S))


def cut(parts,x,y,z,scale,cy):
    for name,color in [('chassis',INK),('body_shell',ORANGE),('body_front_panel',TEAL)]:
        shape=parts[name]&box(x-.3,x+.3,y-258/scale,y+258/scale,z-70/scale,z+70/scale)
        if not shape:continue
        profile=b.section(shape,b.Plane(origin=(x,0,0),z_dir=(1,0,0)))
        for face in profile.faces():
            for index,wire in enumerate([face.outer_wire(),*face.inner_wires()]):
                points=[wire.position_at(q) for q in np.linspace(0,1,600)]
                d.polygon([((1216+(p.Y-y)*scale)*S,(cy-(p.Z-z)*scale)*S) for p in points],fill=color if not index else 'white')


def cradle(parts):
    d.rectangle((0,0,1550*S,1080*S),fill='#f1f5f4')
    text(48,48,'TIDYBOT    /    R1      •      CAMERA CRADLE',21,True,TEAL)
    text(45,111,'Gemini 335   /   Straight rear access',46,True)
    for x,y,w,h in [(36,170,700,393),(36,583,700,399),(758,170,756,812)]:
        d.rounded_rectangle((S*x,S*y,S*(x+w),S*(y+h)),22*S,fill='white')
    s=parts['chassis']
    text(70,215,'01   Locate on the 4 mm centre lip',26,True)
    perspective(s & box(-34,34,14,55,40,85),(.52,1.,.42),(60,245,650,300),[58,170,153])
    text(70,628,'02   Flat rear seats, no recesses',26,True)
    perspective(s & box(-31,31,35,54,52,79),(.15,-1.,.16),(60,654,650,308),[58,170,153])
    text(794,215,'03   Section through the right screw',26,True)
    text(794,264,'Rear to left   /   Camera looks 10.3° down',21,False,GREY)
    def project(y,z):
        return ((824+(y-30)*13.8)*S,(325+(83-z)*13.8)*S)
    # The lip sits between the screw centres, not directly underneath a bore.
    for obj,col,x in [(s,'#94cabe',0),(s,TEAL,22.5),(camera_envelope(),'#d1dfe2',22.5),
                      (camera_screw(22.5),'#d76318',22.5)]:
        cutaway=obj & box(x-.1,x+.1,30,76,48,84)
        for f in b.section(cutaway,b.Plane(origin=(x,0,0),z_dir=(1,0,0))).faces():
            for i,wire in enumerate([f.outer_wire(),*f.inner_wires()]):
                points=[wire.position_at(t) for t in np.linspace(0,1,500)]
                d.polygon([project(p.Y,p.Z) for p in points],fill='white' if i else col)
    text(1130,571,'Gemini',28,True)
    text(982,788,'Pale green: tower and lip in background.',20,False,GREY)
    text(797,849,'3 mm plate  +  3 mm nominal entry',26,True,ORANGE)
    text(797,901,'Measure each seated tip before fitting the camera.',22)
    text(797,938,'Reject any projection greater than 3 mm.',22)
    text(48,1031,'45 mm hole spacing     •     Ø3.4 mm through     •     Two M3 × 6 buttons     •     4 mm locating lip',24,True)
    canvas.resize((1550,1080),Image.Resampling.LANCZOS).save(ROOT/'fit-check/cradle.png')


def main():
    _,parts=exported_parts()
    text(48,48,'TIDYBOT    /    R1      •      BENCH REVIEW',21,True,TEAL)
    text(45,111,'Camera on the tower, panel off first',47,True)
    for x,w in [(36,860),(920,594)]:d.rounded_rectangle((S*x,S*168,S*(x+w),S*1000),24*S,fill='white')
    text(70,210,'Chassis  /  looking into the nose',29,True)
    perspective(parts['chassis'])
    text(74,868,'01    Check both screw tips project no more than 3 mm.',24,True,TEAL)
    text(74,910,'02    Hold the Gemini against both ears on the short lip.',23)
    text(74,952,'03    Insert both screws from behind before the decks go in.',23)
    for cy,title,note in [(320,'A   Top slot','Hook the tongue, then swing shut.'),(584,'B   Corner seat','The shell bears on a rigid floor stop.'),(848,'C   Underside tab','Depress the tip to release the panel.')]:
        text(958,cy-105,title,26,True);text(958,cy+103,note,21,False,GREY)
    cut(parts,36,76,85,10,320)
    cut(parts,64,58,26,15,584)
    cut(parts,40,55,21,17,848)
    text(50,1041,'Sections  /  front to right',21,True)
    text(423,1041,'■  Chassis',21,True,INK);text(594,1041,'■  Shell',21,True,ORANGE);text(739,1041,'■  Panel',21,True,TEAL)
    text(945,1041,'Nominal STEP sections · untested fit',21,False,GREY)
    canvas.resize((1550,1080),Image.Resampling.LANCZOS).save(ROOT/'fit-check/nose.png')
    cradle(parts)


if __name__=='__main__':main()
