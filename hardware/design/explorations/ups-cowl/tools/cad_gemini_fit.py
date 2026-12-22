"""Gemini 335 V2 saddle and nested rounded sections, robot millimetres.

Analytic section model fitted to the 2024-11-07 STEP. The small arcs roll
into broader shoulders before reaching the straight part of the crown.
Radii increase with Y for the last-on trim. No imported faces are copied.
"""
from service_params import *

# Y, half-height above the optical datum, blend into rear cable clearance.
# The first 1.3 mm is the short protective rim in front of the lens bezel.
STATIONS=((POD_NOSE,10.46,0.),(CAM_FACE,10.46,0.),(-66.,11.04,0.),
          (SILL_END,11.68,0.),(-57.,12.05,0.),(-52.,12.30,0.),
          (-49.,12.40,0.),(-45.8,12.50,1.),(POST_BACK,12.50,1.))
FLAT=29.10
END=32.84
DROP_R=.45
ARC_D=((END-FLAT)**2-DROP_R**2)/(2*DROP_R)
JOIN=math.atan2(END-FLAT,ARC_D)


def section(y,height,blend,offset,kind):
    """Closed XZ profile. 'lip' is rounded below, 'open' cuts down through
    the skirt. 'outer' flares to the unchanged square shell landing line.
    """
    end=END+(36.-END)*blend
    flat=end-(END-FLAT)
    dz=3.05*blend
    r=height+offset-DROP_R-dz
    R=r+DROP_R+ARC_D
    def point(x,z):return (x,y,CAM_Z+z)
    def side(s,v):return point(s*(end+r*math.sin(v)),dz+r*math.cos(v))
    def brow(s,v):return point(s*(flat+R*math.sin(v)),dz-ARC_D+R*math.cos(v))
    line=b.Edge.make_line
    arc=b.Edge.make_three_point_arc
    edges=[line(brow(-1,0),brow(1,0))]
    for s in (-1,1):
        edges += [arc(brow(s,0),brow(s,JOIN/2),brow(s,JOIN)),
                  arc(side(s,JOIN),side(s,(math.pi/2+JOIN)/2),side(s,math.pi/2))]
    if kind=='lip':
        if blend: raise ValueError('Only use the rounded sill in front of the cable relief')
        edges += [e.mirror(b.Plane.XY.offset(CAM_Z)) for e in edges]
    else:
        floor=TRIM_BOTTOM if kind=='outer' else TRIM_BOTTOM-4.
        w=47.5 if kind=='outer' else end+r
        for s in (-1,1):edges.append(line(side(s,math.pi/2),(s*w,y,floor)))
        edges.append(line((-w,y,floor),(w,y,floor)))
    return b.Wire.combine(edges)[0]


def loft(rows,offset,kind):
    return b.Solid.make_loft([section(*row,offset,kind) for row in rows],ruled=True)


def opening(offset=CAM_PLAY):
    front=loft([(POD_NOSE-1.,STATIONS[0][1],0.),*STATIONS[:4]],offset,'lip')
    rear=loft([*STATIONS[3:-1],(POST_BACK+1,12.50,1.)],offset,'open')
    return front+rear


def back_panel(y0,y1):
    return loft([(y0,12.50,1.),(y1,12.50,1.)],CAM_PLAY-BACK_PLAY,'open')


def lower_cam():
    """Shared tooth and receiver. Sloped top locks the finger onto its shelf."""
    nose=LATCH_X-LATCH_THROW
    wire=b.Wire.make_polygon([(x,y,TRIM_BOTTOM) for x,y in
        [(LATCH_ROOT,-48.9),(nose,-47.65),(nose,-46.45),(LATCH_ROOT,-44.45)]])
    cam=b.Solid.extrude(b.Face(wire),(0,0,COWL_WALL))
    bevel=hull_points([(x,y,z) for y in (-50.,-43.) for x,z in
        [(nose,TRIM_BOTTOM),(LATCH_ROOT,TRIM_BOTTOM),
         (LATCH_ROOT,TRIM_BOTTOM+1.05+LATCH_ROOT-nose),(nose,TRIM_BOTTOM+1.05)]])
    return cam & bevel


def side_cam():
    """One concealed rear detent and its matching backplate impression."""
    x0=SIDE_SNAP_X-SIDE_SNAP_THROW
    # The two bevels locate vertically. A longer ramp faces the rear so the
    # trim slides on from the front and cams back off without a release hole.
    return hull_points([(x0+d,POST_BACK-y,SIDE_SNAP_Z+sign*(SIDE_SNAP_HEIGHT/2+d))
                        for d in (0.,.87) for y in (4.42+d,1.78-2*d)
                        for sign in (-1,1)])


def display_camera():
    # Public illustration / secondary fit gauge. The actual checks on the
    # camera solids are in validate_orbbec.py. Keep the underside clear of
    # the saddle by using chords slightly inside the measured curvature.
    rows=[(y,h-.075,0.) for y,h,_ in STATIONS[1:7]]+ [(-47.95,12.35,0.)]
    front=loft(rows,0.,'lip')
    rear=facade(0,CAM_Z,70.4,24.76,3.,-48.,BACK)
    return front+rear
