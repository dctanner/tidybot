"""Sloped enclosure and front hatch. Analytic solids, never derived from display meshes."""
from functools import lru_cache
import math
import numpy as np
import build123d as b
from cad_common import (box,cyl,rrect_prism,rrect_wire,union,hull_points,xf,trim_above,as_shape)
from cad_shoulder import tower_to_robot
from params import HOUSING_X,HOUSING_Y,HOUSING_R,TOWER_RIM_Z
from service_params import *


def inset(r,w,t):
    """Normal-offset bevel and tangent quarter profile from the sloped case."""
    h=BEVEL+r/math.sqrt(2.)
    if w>=h:return t
    if w<=BEVEL+t/math.sqrt(2.):return BEVEL+r*(1-1/math.sqrt(2.))+t*math.sqrt(2.)-w
    return r-math.sqrt((r-t)**2-(h-w)**2)


def ring(w,t):
    side,nose,tail=[inset(r,w,t) for r in RADII]
    # Coordinates on a plane parallel to the lid, depth w below it. Each
    # end drifts by the same amount so the lower walls stay vertical.
    y0=(NOSE+nose-S*w)/C;y1=(TAIL-tail-S*w)/C
    return rrect_wire(-84+side,84-side,y0,y1,R_PLAN-max(side,nose,tail),-w)


@lru_cache(None)
def skin(t):
    stations=sorted({t,BEVEL+t/math.sqrt(2.),*[BEVEL+r/math.sqrt(2.) for r in RADII],136.})
    layers=[]
    for lo,hi in zip(stations,stations[1:]):
        linear=lo==stations[0] or hi==stations[-1]
        heights=[lo,hi] if linear else np.linspace(lo,hi,9)
        layers.append(b.Solid.make_loft([ring(w,t) for w in heights],ruled=linear))
    return xf(union(layers),move(z=MID)@PITCH_ROT)


def facade(x,z,w,h,r,y0,y1):
    return rrect_prism(x-w/2,x+w/2,z-h/2,z+h/2,r,-y1,-y0).rotate(b.Axis.X,90)


def door_blank(gap=0):
    # The lower radii finish below the hem: only the top pair is rounded.
    return facade(0,(HATCH_TOP+5)/2,HATCH_W+2*gap,HATCH_TOP-5+2*gap,HATCH_R+gap,-95,-66)


def socket(s):
    # Closed journals on the inner cheeks, beyond the panel margins.
    x=s*61.95;y,z=HINGE
    ear=cyl(4,4,'x',(x-2,y,z))+box(x-2,x+2,-82.4,-77.7,z-2.6,z+3.4)
    hole=cyl(1.96,6,'x',(x-3,y,z))
    return (ear-hole)&skin(0.)


def shoulder_cut():
    # A vertical installation gauge around the inclined surround. Extend
    # the lead relief through the full skin without an exterior collar.
    x0,x1=HOUSING_X;y0,y1=HOUSING_Y
    body=tower_to_robot(rrect_prism(x0-.55,x1+.55,y0-.55,y1+2.85,HOUSING_R+.55,90,155))
    slot=tower_to_robot(rrect_prism(x0-5.5,x0+4,-1,19,2.1,90,155))
    return xf(body+slot,TILT)


def shell():
    outer=skin(0.);inner=skin(WALL)
    main=trim_above(outer-inner,HEM)
    # The body's existing side locks mate to the two chassis tongues.
    from cad_shell import _boss
    from cad_locks import shell_hooks
    main+=shell_hooks(union(_boss('x',-47.5,-s,23)[0] for s in (-1,1)))
    main-=shoulder_cut()
    main-=door_blank(SEAM)
    # Swept top edge pocket under the curved front brow; its centre is
    # exactly the printed pivot axis. The exterior remains uninterrupted.
    main-=cyl(6.34,119,'x',(-59.5,*HINGE))
    for s in (-1,1):
        main+=socket(s)
        # Small hidden relief for the expanded snap tip by the curved corner.
        main-=cyl(2.42,2,'x',(64. if s>0 else -66.,*HINGE))
    # Flat spot under the rocker flange on the generous R30 tail blend.
    x,z=SWITCH
    # Carry the whole terminal envelope through the curved region, not
    # just the bezel circle. Flat registration face for the retaining key.
    boss=facade(x,z,30,30,6.,TAIL-9,TAIL)
    # Add just the outward material so there is no block inside the shell.
    main+=boss-inner
    main-=facade(x,z,25.2,25.2,3.6,TAIL-12,TAIL-WALL)
    main-=cyl(10.1,12,'y',(x,TAIL-10,z))+box(x-1.1,x+1.1,TAIL-10,TAIL+1,z,z+11)
    # Only the upper bank. Rounded ends and a clear web around the switch.
    for i in range(8):
        main-=facade(-9.+i*8,102,4.6,23,2.29,TAIL-11,TAIL+4)
    return main


def leaf(s):
    # Short, flush underside return. The 0.5 mm tooth catches the floor;
    # the tail has three small ribs to find by touch. No external button.
    x=s*CLIP_X
    section=[(-82.9,22.5),(-81.4,20.1),(-80.9,19.85),(-75.7,19.85),
             (-75.7,20.5),(-74.8,20.5),(-73.65,19.85),(-71.3,19.85),
             (-71.3,18.6),(-82.9,18.6)]
    wire=b.Wire.make_polygon([(x-2.75,y,z) for y,z in section])
    beam=b.Solid.extrude(b.Face(wire),(5.5,0,0))
    for y in (-72.,-73.,-74.):beam+=cyl(.35,4,'x',(x-2,y,18.61))
    return beam


def hinge_ear(s):
    y,z=HINGE
    knuckle=cyl(3.15,5.5,'x',(50.8,y,z))
    gusset=hull_points([(a,u,v) for a in (50.8,56.3) for u,v in
                         [(-81.95,79.8),(-81.95,88.8),(y,88.8),(y+2.4,84.1)]])
    ear=(knuckle+gusset)-cyl(1.96,11,'x',(50,y,z))
    return ear if s>0 else ear.mirror(b.Plane.YZ)


def hinge_pin():
    """Print two head-down; insert outboard through the assembled journals."""
    y,z=HINGE
    pin=cyl(2.52,1.6,'x',(48.95,y,z))+cyl(1.65,13.55,'x',(50.55,y,z))
    pin+=cyl(1.65,.50,'x',(64.1,y,z),r2=2.08)
    pin+=cyl(2.08,.85,'x',(64.6,y,z),r2=1.48)
    return pin-box(58.,67.,y-3,y+3,z-.45,z+.45)


def hatch():
    plate=trim_above(door_blank() & box(-62,62,-83.25,-81.1,0,100),HEM)
    plate-=facade(0,CAM_Z,99.,28.,13.98,-92,-70)
    for s in (-1,1):
        plate+=hinge_ear(s)
        plate-=cyl(2.8,2.5,'x',(48.25 if s>0 else -50.75,*HINGE))
        plate-=cyl(1.96,11,'x',(50.7 if s>0 else -61.7,*HINGE))
        plate+=leaf(s)
    # Soft-pack keeper stops straddle the retrieval loop and avoid the plug.
    for x in (-22.,9.):
        plate+=box(x-2.5,x+2.5,-82.2,-71.6,49.,54.5)
    return plate
