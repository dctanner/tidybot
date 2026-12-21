"""One-piece roof-down shell, straight sloping front and an independent sleeve."""
from functools import lru_cache
from service_params import *
from cad_shell import _boss
from cad_locks import shell_hooks
from cad_shoulder import tower_to_robot
from cad_fixings import countersink
from params import HOUSING_X,HOUSING_Y,HOUSING_R

LEAD=math.radians(38.)


def inset(r,w,t):
    h=BEVEL+r*math.sin(LEAD)
    if w>=h:return t
    if w<=BEVEL+t*math.sin(LEAD):
        return r*(1-math.cos(LEAD))+(BEVEL-w)*math.tan(LEAD)+t/math.cos(LEAD)
    return r-math.sqrt(max(0.,(r-t)**2-(h-w)**2))


def nose_y(w,t=0.):
    # Constant roof-frame coordinate after the R16 blend: the entire
    # face below it is planar, not a spline or a second skirt.
    return C*(NOSE+inset(FRONT_R,w,t))+S*w


def ring(w,t):
    side,rear=[inset(r,w,t) for r in (SIDE_R,REAR_R)]
    a=NOSE+inset(FRONT_R,w,t)
    end=(TAIL-rear-S*w)/C
    return rrect_wire(-84+side,84-side,a,end,R_PLAN-max(side,rear),-w)


@lru_cache(None)
def skin(t):
    stations=sorted({t,BEVEL+t*math.sin(LEAD),142.,
                     *[BEVEL+r*math.sin(LEAD) for r in (FRONT_R,SIDE_R,REAR_R)]})
    sections=[]
    for a,c in zip(stations,stations[1:]):
        linear=a==stations[0] or c==stations[-1]
        heights=[a,c] if linear else np.linspace(a,c,8)
        sections.append(b.Solid.make_loft([ring(w,t) for w in heights],ruled=linear))
    return xf(union(sections),move(z=MID)@PITCH_ROT)


def shoulder_cut():
    x0,x1=HOUSING_X;y0,y1=HOUSING_Y
    hole=tower_to_robot(rrect_prism(x0-.55,x1+.55,y0-.55,y1+2.85,HOUSING_R+.55,82,155))
    notch=tower_to_robot(rrect_prism(x0-5.5,x0+4,-1,19,2.1,82,155))
    return xf(hole+notch,TILT)


def jacket(offset,start,end):
    return facade(0,CAM_Z,CAM_WIDTH+2*offset,CAM_HEIGHT+2*offset,CAM_RADIUS+offset,start,end)


def camera_house():
    # Square lower outside corners extend just below the roof. Keep both
    # upper rounds and the four internal radii of the camera fit unchanged.
    w=CAM_WIDTH/2+COWL_OFFSET
    bottom=CAM_Z-CAM_HEIGHT/2-COWL_OFFSET
    outer=jacket(COWL_OFFSET,POD_NOSE,BACK+CAM_GRIP)
    outer+=box(-w,w,POD_NOSE,BACK+CAM_GRIP,bottom,CAM_Z)
    body=outer
    for x,y in CAM_POSTS:
        body+=box(x-6,x+6,y-6,BACK+CAM_GRIP,FOOT_Z,bottom+.3)
    body-=jacket(CAM_PLAY,POD_NOSE-1,BACK)
    for x in CAM_SCREWS:
        body-=cyl(1.7,6,'y',(x,BACK-1,CAM_Z))
    for x,y in CAM_POSTS:
        # Fit through the empty sleeve with a right-angle ratchet. The
        # countersunk heads sit .15 below the floor, out of the camera path.
        body-=cyl(3.15,3.,at=(x,y,FOOT_Z+FOOT_H))
        body-=cyl(1.7,5,at=(x,y,FOOT_Z-1))
        body-=countersink(x,y,FOOT_Z+FOOT_H,up=False)
    # Feed the compact elbow edge-on through the rear before placing the
    # Gemini. Its recessed side socket leaves both outside cheeks intact.
    body-=facade(CORD_X,CAM_Z,6.8,18.6,3.2,BACK-2,BACK+4)
    lead=cyl(NOTCH_R,20.,at=(CORD_X,PORT_Y,84.))
    lead+=box(CORD_X-THROAT/2,CORD_X+THROAT/2,PORT_Y,BACK+4.,84.,104.)
    body-=lead
    return body


def shell():
    body=(skin(0.)-skin(WALL))&box(-90,90,-95,90,HEM,130)
    # The stack mount and its four screw heads stay below the roof.
    play=HOUSING_GAP
    w=CAM_WIDTH/2+COWL_OFFSET+play
    opening=rrect_prism(-w,w,POD_NOSE-play,BACK+CAM_GRIP+play,play,76.,128.)
    # Local relief only for the two rear M3 heads as the roof lifts.
    for x in CAM_SCREWS:
        opening+=rrect_prism(x-3.45,x+3.45,BACK,BACK+CAM_GRIP+2.4,.6,76.,128.)
    body-=opening
    body+=shell_hooks(union(_boss('x',-47.5,-s,23)[0] for s in (-1,1)))
    body-=shoulder_cut()
    x,z=SWITCH
    key=hull_points([(u,y,v) for u in (x-1.1,x+1.1) for y in (TAIL-5,TAIL+1)
                     for v in (z,z+11.+(y-TAIL+WALL)*.24)])
    body-=cyl(10.1,10,'y',(x,TAIL-6,z))+key
    for x in (-28.,-20.,-12.,-4.,4.,12.,20.,28.):
        body-=facade(x,99.,4.6,20.,2.29,TAIL-11,TAIL+4)
    return body
