"""One-piece roof-down shell, straight sloping front and an independent sleeve."""
from functools import lru_cache
from service_params import *
from cad_shell import _boss
from cad_locks import shell_hooks
from cad_shoulder import tower_to_robot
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


def snap_finger():
    # Long insertion ramp, short pull-off ramp. The free end spreads
    # outwards under the camera and seats in the concealed cheek recess.
    a=LATCH_ROOT
    nose=LATCH_X-LATCH_THROW
    path=[(a,SILL_END-.4),(a,-48.9),(nose,-47.65),(nose,-47.05),
          (a,-44.45),(a+LATCH_WIDTH,-44.45),(a+LATCH_WIDTH,SILL_END-.4)]
    wire=b.Wire.make_polygon([(x,y,TRIM_BOTTOM) for x,y in path])
    return b.Solid.extrude(b.Face(wire),(0,0,COWL_WALL))


def camera_house():
    # A short front sill and open underside clear the preconnected USB
    # lead. Neither the top nor the sides need clip or cable openings.
    w=CAM_WIDTH/2+COWL_OFFSET
    body=jacket(COWL_OFFSET,POD_NOSE,POST_BACK)
    body+=box(-w,w,POD_NOSE,POST_BACK,TRIM_BOTTOM,CAM_Z)
    body-=jacket(CAM_PLAY,POD_NOSE-1,POST_BACK+1)
    inner=w-COWL_WALL
    body-=box(-inner,inner,SILL_END,POST_BACK+1,TRIM_BOTTOM-1,CAM_Z)
    finger=snap_finger()
    body+=finger+finger.mirror(b.Plane.YZ)
    roots=[e for e in body.edges().filter_by(b.Axis.Z)
           if abs(e.center().Y-SILL_END)<1e-5 and 28.<abs(e.center().X)<31.]
    if len(roots)!=4:raise ValueError('Missing trim clip root')
    return body.solids()[0].fillet(.6,roots)


def front_hook():
    """Rigid nose hook on a roof-down tapered rib. The floor beam flexes out."""
    y=CLIP_Y
    # Overlap the inside of the inclined nose without breaking its outer skin.
    def root(z):
        return (NOSE+WALL+S*(MID-z))/C-1.
    # Narrow to a single apex in the rounded corner, directly above the
    # loaded edge of the hook. The rib grows from the wall in print order.
    pad=[(x,v,z) for x in (CLIP_X-2.8,CLIP_X+2.8) for v,z in
         [(root(23.),23.),(y+3.,23.),(y+3.,25.),(root(29.),29.)]]
    rib=hull_points(pad+[(BEAM_X,root(40.),40.)])
    edge=BEAM_X-CAM_PLAY_X
    ledge=HEM-CAM_PLAY_Z
    tooth=BEAM_X+CAM_THROW
    profile=[(CLIP_X-2.,24.),(edge,24.),(edge,ledge),(tooth,ledge),
             (tooth,HEM-.95),(edge-.25,HEM-2.05),(CLIP_X-2.,HEM-2.05)]
    wire=b.Wire.make_polygon([(x,y-CLIP_HALF,z) for x,z in profile])
    return rib+b.Solid.extrude(b.Face(wire),(0,2*CLIP_HALF,0))


def shell():
    body=(skin(0.)-skin(WALL))&box(-90,90,-95,90,HEM,130)
    # The stack mount and its four screw heads stay below the roof.
    play=HOUSING_GAP
    w=CAM_WIDTH/2+COWL_OFFSET+play
    opening=rrect_prism(-w,w,POD_NOSE-play,POST_BACK+play,play,76.,128.)
    body-=opening
    body+=shell_hooks(union(_boss('x',-47.5,-s,23)[0] for s in (-1,1)))
    hook=front_hook()
    body+=hook+hook.mirror(b.Plane.YZ)
    body-=shoulder_cut()
    x,z=SWITCH
    key=hull_points([(u,y,v) for u in (x-1.1,x+1.1) for y in (TAIL-5,TAIL+1)
                     for v in (z,z+11.+(y-TAIL+WALL)*.24)])
    body-=cyl(10.1,10,'y',(x,TAIL-6,z))+key
    for x in (-28.,-20.,-12.,-4.,4.,12.,20.,28.):
        body-=facade(x,99.-DROP,4.6,20.,2.29,TAIL-11,TAIL+4)
    return body
