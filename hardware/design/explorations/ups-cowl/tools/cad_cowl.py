"""Continuous PETG body with a raked nose and integral camera brow."""
from functools import lru_cache
from service_params import *
from cad_common import trim_above
from cad_shell import _boss
from cad_locks import shell_hooks
from cad_shoulder import tower_to_robot
from params import HOUSING_X,HOUSING_Y,HOUSING_R


def inset(r,w,t):
    h=BEVEL+r/math.sqrt(2)
    if w>=h:return t
    if w<=BEVEL+t/math.sqrt(2):return BEVEL+r*(1-1/math.sqrt(2))+t*math.sqrt(2)-w
    return r-math.sqrt(max(0.,(r-t)**2-(h-w)**2))


def nose_y(w,t=0.):
    # Original front normal is perpendicular to the roof. Roll smoothly
    # into a vertical foot rather than cutting through the caster socket.
    f=NOSE+C*inset(RADII[1],w,t)+w*S
    stop=LOW_NOSE+t
    d=f-stop;blend=1.6
    if abs(d)>=blend:return min(f,stop)
    return stop-(blend-d)**2/(4*blend)


def ring(w,t):
    side,front,rear=[inset(r,w,t) for r in RADII]
    a=(nose_y(w,t)-S*w)/C
    end=(TAIL-rear-S*w)/C
    return rrect_wire(-84+side,84-side,a,end,R_PLAN-max(side,front,rear),-w)


@lru_cache(None)
def skin(t):
    middle=(LOW_NOSE+t-NOSE-C*t)/S
    stations=sorted({t,BEVEL+t/math.sqrt(2.),*[BEVEL+r/math.sqrt(2.) for r in RADII],middle-1.6/S,middle+1.6/S,142.})
    sections=[]
    for a,c in zip(stations,stations[1:]):
        linear=a==stations[0] or c==stations[-1] or (a>22 and c<=middle-1.6/S)
        heights=[a,c] if linear else np.linspace(a,c,8)
        sections.append(b.Solid.make_loft([ring(w,t) for w in heights],ruled=linear))
    return xf(union(sections),move(z=MID)@PITCH_ROT)


def bonnet_ring(y,w,top,r,t):
    # Transverse sections. The low portion is swallowed by the shell cavity.
    return rrect_wire(-w+t,w-t,68.,top-t,r-t,-y).rotate(b.Axis.X,90)


def bonnet(t):
    # A soft leading lip, then a large roll down behind the level sensor.
    # Keep a full-height straight zone around its side USB connection.
    stations=[(POD_NOSE+t,55.8+t*.6,119.1+t*.35,11.),(-84.65,58.,120.2,12.),
              (-80.,59.6,120.65,13.),(-69.,60.4,120.7,12.5),(-55.,60.2,120.55,12.5),
              (-48.,58.6,119.9,13.),(-42.,57.5,118.,12.),(-36.,55.,113.7,11.),
              (-31.,51.,106.,10.),(-27.5,46.,96.,9.),(-25.5,40.,86.,8.)]
    # Terminate inside the curved nose: below this junction an extended
    # loft would emerge again as a small ledge on the inward-raked face.
    return trim_above(b.Solid.make_loft([bonnet_ring(*station,t) for station in stations]),77.5)


def shoulder_cut():
    x0,x1=HOUSING_X;y0,y1=HOUSING_Y
    hole=tower_to_robot(rrect_prism(x0-.55,x1+.55,y0-.55,y1+2.85,HOUSING_R+.55,82,155))
    notch=tower_to_robot(rrect_prism(x0-5.5,x0+4,-1,19,2.1,82,155))
    return xf(hole+notch,TILT)


def camera_ears():
    for x in CAM_SCREWS:
        ear=facade(x,109,13,21,3.,BACK,BACK+3.)
        ear-=cyl(1.7,6,'y',(x,BACK-1,CAM_Z))
        yield ear


def shell():
    outside=skin(0.)+bonnet(0.)
    inside=skin(WALL)+bonnet(WALL)
    body=trim_above(outside-inside,HEM)
    body+=shell_hooks(union(_boss('x',-47.5,-s,23)[0] for s in (-1,1)))
    body-=shoulder_cut()
    # A single open window; no glazing, separate front panel or pod cover.
    body-=facade(0,CAM_Z,94.,27.,6.9,-96.,-80.)
    for ear in camera_ears():body+=ear & outside
    x,z=SWITCH
    body-=cyl(10.1,10,'y',(x,TAIL-6,z))+box(x-1.1,x+1.1,TAIL-6,TAIL+4,z,z+11)
    for x in (-28.,-20.,-12.,-4.,4.,12.,20.,28.):
        body-=facade(x,99.,4.6,20.,2.29,TAIL-11,TAIL+4)
    return body
