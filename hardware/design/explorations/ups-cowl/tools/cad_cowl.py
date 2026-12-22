"""One-piece roof-down shell, straight sloping front and an independent sleeve."""
from functools import lru_cache
from service_params import *
from cad_gemini_fit import STATIONS,loft,opening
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
    body=loft(STATIONS,COWL_OFFSET,'outer')-opening()
    finger=snap_finger()
    body+=finger+finger.mirror(b.Plane.YZ)
    roots=[e for e in body.edges().filter_by(b.Axis.Z)
           if abs(e.center().Y-SILL_END)<1e-5 and 28.<abs(e.center().X)<31.]
    if len(roots)!=4:raise ValueError('Missing trim clip root')
    return body.solids()[0].fillet(.6,roots)


def rear_hook():
    """Rear hard stop bears on the fixed rim; the cam catches the spring."""
    def prism(half,profile):
        wire=b.Wire.make_polygon([(CLIP_X-half,y,z) for y,z in profile])
        return b.Solid.extrude(b.Face(wire),(2*half,0,0))
    # The tapered rib grows from the rear wall when printed roof-down.
    # Relieve the seat over the moving tongue so it can slide freely.
    wall=TAIL-WALL+1.
    foot=BEAM_Y+BEAM_W+BEAM_GAP+.15
    rib=prism(3.1,[(73.,23.35),(wall,23.35),(wall,46.),(73.,25.5)])
    rib+=prism(3.1,[(foot,23.),(wall,23.),(wall,24.),(foot,24.)])
    edge=BEAM_Y-REAR_PLAY
    tooth=BEAM_Y+CAM_THROW
    ledge=HEM-CAM_PLAY_Z
    return rib+prism(CLIP_HALF,[(CLIP_FRONT,24.),(edge,24.),(edge,ledge),
        (tooth,ledge),(tooth,HEM-.95),(edge-.3,HEM-2.15),(CLIP_FRONT,HEM-2.15)])


def shell():
    body=(skin(0.)-skin(WALL))&box(-90,90,-95,90,HEM,130)
    # The stack mount and its four screw heads stay below the roof.
    play=HOUSING_GAP
    w=CAM_WIDTH/2+COWL_OFFSET+play
    opening=rrect_prism(-w,w,POD_NOSE-play,POST_BACK+play,play,76.,128.)
    body-=opening
    body+=shell_hooks(union(_boss('x',-47.5,-s,23)[0] for s in (-1,1)))
    hook=rear_hook()
    body+=hook+hook.mirror(b.Plane.YZ)
    body-=shoulder_cut()
    # Plain round through holes, normal to the flat rear wall. No rocker
    # keyway or extra diameter allowance on the specified finished sizes.
    for x,z,d in PANEL_PORTS.values():
        body-=cyl(d/2,WALL+2.,'y',(x,TAIL-WALL-1.,z))
    for x in (-28.,-20.,-12.,-4.,4.,12.,20.,28.):
        body-=facade(x,99.-DROP,4.6,20.,2.29,TAIL-11,TAIL+4)
    return body
